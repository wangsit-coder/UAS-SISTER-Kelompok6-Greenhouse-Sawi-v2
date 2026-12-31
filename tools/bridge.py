import json, time
from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS
from common import client
from config import BASE, INFLUX

db = InfluxDBClient(url=INFLUX["url"], token=INFLUX["token"], org=INFLUX["org"])
w = db.write_api(write_options=SYNCHRONOUS)
seen, low = set(), 0

def on_message(c, u, m):
    global low
    text = m.payload.decode()
    print(time.strftime("%H:%M:%S"), m.topic, text, flush=True)
    if m.topic.endswith("online") and text == "0":
        print("ALERT: node OFFLINE")
    if m.topic.endswith("online"):
        w.write(bucket=INFLUX["bucket"], record=Point("status").tag("node", "node1").field("online", int(text)))
    if not m.topic.endswith("telemetry"):
        return
    d = json.loads(text)
    key = (d["boot"], d["seq"])
    if key in seen:
        print("DITOLAK duplikat telemetry", key, flush=True)
    if key not in seen:
        p = Point("greenhouse").tag("node", "node1").time(d["ts"], WritePrecision.S)
        for f in ("soil", "temp", "hum"):
            p.field(f, float(d[f]))
        p.field("pump", int(d["pump"])).field("seq", int(d["seq"]))
        w.write(bucket=INFLUX["bucket"], record=p)
        seen.add(key)
        low = low + 1 if d["soil"] < 70 else 0
        if low == 2:
            print("ALERT: kelembapan < 70% dua kali berturut-turut (debounce)")
    c.publish(BASE + "ack", json.dumps({"boot": d["boot"], "seq": d["seq"]}), qos=1)

client("bridge", on_message, [BASE + "telemetry", BASE + "status", BASE + "online"])
while True:
    time.sleep(1)