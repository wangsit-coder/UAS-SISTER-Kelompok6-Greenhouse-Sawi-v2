// E1: profil sintetis 2 jam dibuat dan diuji di Wokwi (proyek ESP32 terpisah)
#include <math.h>
uint32_t s = 42;
uint32_t acak() { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return s; }
const int TOTAL = 3600, N = 10;
const char* NAMA[4] = {"tunggal", "tunggal+filter", "hysteresis", "hysteresis+filter"};

struct Stat {
  double n = 0, m = 0, k = 0;
  void add(double x) { n++; double d = x - m; m += d / n; k += d * (x - m); }
  double sb() { return sqrt(k / n); }
};

void setup() {
  Serial.begin(115200);
  double win[N];
  bool pompa[4] = {false, false, false, false};
  int sw[4] = {0, 0, 0, 0};
  Stat mentah, saring, galatMentah, galatSaring;
  for (int i = 0; i < TOTAL; i++) {
    double asli = 82.5 + 12 * sin(2 * M_PI * i * 2 / 1800.0);
    double u = (acak() % 9999 + 1) / 10000.0, v = (acak() % 10000) / 10000.0;
    double raw = asli + 2 * sqrt(-2 * log(u)) * cos(2 * M_PI * v);
    if (acak() % 100 < 2) raw += (acak() % 2) ? 25 : -25;
    raw = raw < 0 ? 0 : raw > 100 ? 100 : raw;
    win[i % N] = raw;
    int n = i + 1 < N ? i + 1 : N;
    double f = 0;
    for (int j = 0; j < n; j++) f += win[j] / n;
    mentah.add(raw); saring.add(f); galatMentah.add(raw - asli); galatSaring.add(f - asli);
    for (int c = 0; c < 4; c++) {
      double x = (c % 2) ? f : raw, lo = c < 2 ? 82.5 : 75, hi = c < 2 ? 82.5 : 90;
      bool baru = x < lo ? true : x >= hi ? false : pompa[c];
      if (baru != pompa[c]) { sw[c]++; pompa[c] = baru; }
    }
  }
  Serial.println("varian,switching_per_jam");
  for (int c = 0; c < 4; c++) Serial.printf("%s,%.1f\n", NAMA[c], sw[c] / 2.0);
  Serial.printf("SB pembacaan: mentah=%.3f filter=%.3f\n", mentah.sb(), saring.sb());
  Serial.printf("SB galat: mentah=%.3f filter=%.3f\n", galatMentah.sb(), galatSaring.sb());
}
void loop() { delay(1000); }