#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <DHTesp.h>
#include <Preferences.h>
#include <time.h>
#include "secrets.h"

#define BASE "greenhouse/sawi/node1/"
const int SOIL = 34, DHTPIN = 15, RELAY = 26, LED = 2, N = 10, QMAX = 200;
const unsigned long MAX_ON = 60000, LOCKOUT = 30000;

WiFiClientSecure net;
PubSubClient mqtt(net);
DHTesp dht;
Preferences prefs;

float winT[N], winH[N], filtT = 0, filtH = 0;
float win[N], onTh = 75, offTh = 90, filt = 0, sumM = 0;
int nWin = 0, iWin = 0, cnt = 0, qHead = 0, qLen = 0;
bool pump = false, autoMode = true, manualPump = false, badNet = false, dropNow = false;
unsigned long pumpStart = 0, lockUntil = 0, offUntil = 0, tSample = 0, tAvg = 0, tTry = 0, tSend = 0, tBad = 0;
uint64_t lastCtr = 0;
uint32_t boot, seq = 0;
String q[QMAX];

void status(const char* ev, uint64_t ctr) {
  JsonDocument d;
  d["event"] = ev; d["ctr"] = ctr; d["pump"] = pump; d["auto"] = autoMode;
  d["on"] = onTh; d["off"] = offTh;
  char b[256]; serializeJson(d, b);
  Serial.println(b);
  if (mqtt.connected()) mqtt.publish(BASE "status", b);
}

void setPump(bool s) {
  if (s && millis() < lockUntil) s = false;
  if (s != pump) {
    pump = s;
    if (s) pumpStart = millis();
    digitalWrite(RELAY, s); digitalWrite(LED, s);
  }
}

void onMsg(char* topic, byte* p, unsigned int len) {
  JsonDocument d;
  if (deserializeJson(d, p, len)) return;
  if (String(topic).endsWith("ack")) {
    if (qLen) {
      JsonDocument h; deserializeJson(h, q[qHead]);
      if (h["boot"] == d["boot"] && h["seq"] == d["seq"]) {
        qHead = (qHead + 1) % QMAX; qLen--; tSend = 0;
      }
    }
    return;
  }
  uint64_t ctr = d["ctr"] | (uint64_t)0;
  if (ctr <= lastCtr) { status("REJECT_replay", ctr); return; }
  lastCtr = ctr; prefs.putULong64("ctr", ctr);
  if (d["mode"].is<const char*>()) autoMode = String((const char*)d["mode"]) == "auto";
  if (d["pump"].is<int>()) manualPump = d["pump"].as<int>();
  float a = d["on"] | onTh, b = d["off"] | offTh;
  if (a > 0 && b <= 100 && a < b) { onTh = a; offTh = b; }
  if (d["net"].is<const char*>()) { badNet = String((const char*)d["net"]) == "bad"; tBad = millis(); }
  if (!autoMode) setPump(manualPump);
  status("OK", ctr);
  int off = d["offline"] | 0;
  if (off > 0) { offUntil = millis() + off * 1000UL; dropNow = true; }
}

float gauss(float s) {
  float u = (random(1, 10000)) / 10000.0, v = random(0, 10000) / 10000.0;
  return s * sqrt(-2 * log(u)) * cos(2 * PI * v);
}

void connectNet() {
  if (millis() - tTry < 3000) return;
  tTry = millis();
  if (WiFi.status() != WL_CONNECTED) { WiFi.begin("Wokwi-GUEST", "", 6); return; }
  if (time(nullptr) < 1700000000) return;
  if (mqtt.connect("node1", MQTT_USER, MQTT_PASS, BASE "online", 1, true, "0", false)) {
    mqtt.publish(BASE "online", "1", true);
    mqtt.subscribe(BASE "cmd", 1);
    mqtt.subscribe(BASE "ack", 1);
  } else Serial.printf("MQTT gagal rc=%d\n", mqtt.state());
}

void setup() {
  Serial.begin(115200);
  pinMode(RELAY, OUTPUT); pinMode(LED, OUTPUT);
  dht.setup(DHTPIN, DHTesp::DHT22);
  prefs.begin("gh");
  lastCtr = prefs.getULong64("ctr", 0);
  boot = esp_random();
  WiFi.begin("Wokwi-GUEST", "", 6);
  configTime(0, 0, "pool.ntp.org");
  net.setCACert(CA_CERT);
  mqtt.setServer(MQTT_HOST, 8883);
  mqtt.setBufferSize(512);
  mqtt.setKeepAlive(60);
  mqtt.setCallback(onMsg);
}

void loop() {
  unsigned long now = millis();
  if (badNet && now - tBad > 20000) { tBad = now; offUntil = now + 3000; net.stop(); WiFi.disconnect(); }
  if (dropNow) { dropNow = false; net.stop(); WiFi.disconnect(); }
  if (millis() >= offUntil) { if (mqtt.connected()) mqtt.loop(); else connectNet(); }

  if (now - tSample >= 2000) {
    tSample = now;
    float raw = analogRead(SOIL) * 100.0 / 4095 + gauss(2);
    if (random(100) < 2) raw += random(2) ? 25 : -25;
    raw = constrain(raw, 0, 100);
    win[iWin] = raw; iWin = (iWin + 1) % N; if (nWin < N) nWin++;
    filt = 0; for (int i = 0; i < nWin; i++) filt += win[i]; filt /= nWin;
    TempAndHumidity th = dht.getTempAndHumidity();
    float t = th.temperature + gauss(0.3), h = th.humidity + gauss(2);
    if (random(100) < 2) { t += random(2) ? 8 : -8; h += random(2) ? 20 : -20; }
    winT[(iWin + N - 1) % N] = t; winH[(iWin + N - 1) % N] = constrain(h, 0, 100);
    filtT = 0; filtH = 0;
    for (int i = 0; i < nWin; i++) { filtT += winT[i] / nWin; filtH += winH[i] / nWin; }
    Serial.printf("suhu=%.1f/%.1f rh=%.1f/%.1f\n", t, filtT, h, filtH);
    sumM += filt; cnt++;
    if (autoMode) { if (filt < onTh) setPump(true); else if (filt >= offTh) setPump(false); }
    else setPump(manualPump);
    Serial.printf("raw=%.1f filt=%.1f pompa=%d antrean=%d\n", raw, filt, pump, qLen);
  }

  if (pump && millis() - pumpStart > MAX_ON) {
    lockUntil = millis() + LOCKOUT; manualPump = false; setPump(false); status("FAILSAFE", 0);
  }

  if (now - tAvg >= 60000 && cnt && time(nullptr) > 1700000000) {
    tAvg = now;
    JsonDocument d;
    d["boot"] = boot; d["seq"] = ++seq; d["ts"] = (uint32_t)time(nullptr);
    d["soil"] = sumM / cnt; d["temp"] = filtT; d["hum"] = filtH; d["pump"] = (int)pump;
    String s; serializeJson(d, s);
    if (qLen == QMAX) { qHead = (qHead + 1) % QMAX; qLen--; }
    q[(qHead + qLen) % QMAX] = s; qLen++;
    sumM = 0; cnt = 0;
  }

  if (qLen && mqtt.connected() && (tSend == 0 || millis() - tSend > 5000)) {
    tSend = millis();
    mqtt.publish(BASE "telemetry", q[qHead].c_str());
  }
}