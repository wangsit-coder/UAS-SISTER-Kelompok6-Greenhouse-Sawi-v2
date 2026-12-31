import json, time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs
from influxdb_client import InfluxDBClient
from common import client
from config import BASE, INFLUX

db = InfluxDBClient(url=INFLUX["url"], token=INFLUX["token"], org=INFLUX["org"])
QUERY = f'''from(bucket: "{INFLUX["bucket"]}") |> range(start: -24h)
 |> filter(fn: (r) => r._measurement == "greenhouse")
 |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
 |> sort(columns: ["_time"], desc: true) |> limit(n: 30)'''

def data():
    rows = [r.values for t in db.query_api().query(QUERY) for r in t.records]
    rows.sort(key=lambda r: r["_time"])
    return [{"jam": r["_time"].astimezone().strftime("%H:%M"), "soil": r["soil"],
             "temp": r["temp"], "hum": r["hum"], "pump": r["pump"]} for r in rows]

PAGE = """<!doctype html><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Greenhouse Sawi</title>
<style>
*{box-sizing:border-box}
body{margin:0;min-height:100vh;padding:20px;font-family:Segoe UI,sans-serif;color:#14332a;
background:radial-gradient(circle at 10% 10%,#b9f6ca,transparent 40%),radial-gradient(circle at 90% 20%,#80deea,transparent 40%),radial-gradient(circle at 60% 95%,#fff59d,transparent 40%),#e3f2e8;background-attachment:fixed}
.wrap{max-width:1180px;margin:auto}
.glass,section{background:#ffffff66;backdrop-filter:blur(16px);-webkit-backdrop-filter:blur(16px);border:1px solid #ffffffb0;border-radius:22px;box-shadow:0 8px 32px #1b5e2022;padding:18px}
header{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px}
header b{font-size:20px;color:#1b7a46}
nav a{color:#14332a;text-decoration:none;padding:8px 14px;border-radius:20px;display:inline-block}
nav a:hover{background:#1b7a46;color:#fff}
h1{font-weight:400;margin:22px 4px 14px}
.kpi{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:14px}
.kpi strong{display:block;font-size:32px;margin-top:6px}
.kpi section:first-child{background:linear-gradient(135deg,#1b7a46dd,#43a047aa);color:#fff}
.main{display:grid;grid-template-columns:2fr 1fr;gap:14px;margin:14px 0}
@media(max-width:800px){.main{grid-template-columns:1fr}}
h2{font-size:15px;margin:0 0 12px}
small{opacity:.7}
svg{width:100%;height:230px;overflow:visible}
button{border:0;border-radius:20px;padding:11px 16px;margin:0 4px 8px 0;font-weight:600;cursor:pointer;color:#fff;background:#1b7a46}
input{width:100%;padding:9px;margin:4px 0 10px;border:1px solid #fff;border-radius:12px;background:#ffffffaa}
table{width:100%;border-collapse:collapse;font-size:14px;text-align:left}
td,th{padding:9px;border-bottom:1px solid #ffffffaa}
.badge{padding:3px 10px;border-radius:12px;background:#c8e6c9;font-size:12px}
.warn{background:#ffcdd2}
</style>
<div class="wrap">
<header class="glass"><b>&#127793; Greenhouse Sawi</b>
<nav><a href="/">Dashboard</a><a href="#riwayat">Riwayat</a><a href="#kontrol">Kontrol</a>
<a href="http://localhost:3000/dashboards" target="_blank">Grafana</a>
<a href="http://localhost:3000/alerting/list" target="_blank">Peringatan</a></nav></header>
<h1>Pemantauan <b>Caisim</b> <small id="jam">Menunggu data</small></h1>
<div class="kpi">
<section>Kelembapan tanah<strong id="soil">-</strong><span id="kondisi">-</span></section>
<section>Suhu udara<strong id="temp">-</strong><small>Acuan 22&ndash;33 &deg;C</small></section>
<section>Kelembapan udara<strong id="hum">-</strong><small>DHT22</small></section>
<section>Pompa<strong id="pump">-</strong><small>Telemetri terakhir</small></section>
</div>
<div class="main">
<section><h2>Tren kelembapan tanah (%) <small>garis merah: batas 70</small></h2>
<svg viewBox="0 0 600 200" preserveAspectRatio="none">
<line x1="0" x2="600" y1="60" y2="60" stroke="#e53935" stroke-dasharray="6 5"/>
<polygon id="area" fill="#43a04733"/><polyline id="line" fill="none" stroke="#1b7a46" stroke-width="3"/></svg>
<small id="rentang"></small></section>
<section id="kontrol"><h2>Kontrol pompa</h2>
<form method="post"><button name="a" value="on" style="background:#1976d2">ON</button>
<button name="a" value="off" style="background:#c62828">OFF</button>
<button name="a" value="auto">Otomatis</button></form>
<h2>Ambang hysteresis (% KL)</h2>
<form method="post">ON di bawah<input name="lo" type="number" value="75" min="1" max="99">
OFF mulai<input name="hi" type="number" value="90" min="2" max="100">
<button name="a" value="ambang">Simpan ambang</button></form></section>
</div>
<section id="riwayat"><h2>Riwayat telemetri</h2>
<table><thead><tr><th>Jam</th><th>Tanah</th><th>Suhu</th><th>Udara</th><th>Pompa</th><th>Status</th></tr></thead><tbody id="rows"></tbody></table></section>
</div>
<script>
const $ = id => document.getElementById(id);
async function muat() {
  try {
    const d = await (await fetch("/data")).json();
    if (!d.length) return;
    const n = d[d.length - 1];
    $("soil").textContent = n.soil.toFixed(1) + "%";
    $("kondisi").textContent = n.soil < 70 ? "Di bawah batas aman" : "Di atas batas aman";
    $("temp").innerHTML = n.temp.toFixed(1) + " &deg;C";
    $("hum").textContent = n.hum.toFixed(0) + "%";
    $("pump").textContent = n.pump ? "ON" : "OFF";
    $("jam").textContent = "data terakhir " + n.jam;
    const p = d.map((x, i) => `${d.length > 1 ? i * 600 / (d.length - 1) : 300},${200 - x.soil * 2}`).join(" ");
    $("line").setAttribute("points", p);
    $("area").setAttribute("points", d.length > 1 ? `0,200 ${p} 600,200` : "");
    $("rentang").textContent = d[0].jam + " sampai " + n.jam;
    $("rows").innerHTML = d.slice(-8).reverse().map(x => `<tr><td>${x.jam}</td><td>${x.soil.toFixed(1)}%</td><td>${x.temp.toFixed(1)} &deg;C</td><td>${x.hum.toFixed(0)}%</td><td>${x.pump ? "ON" : "OFF"}</td><td><span class="badge ${x.soil < 70 ? "warn" : ""}">${x.soil < 70 ? "Kering" : "Aman"}</span></td></tr>`).join("");
  } catch (e) { $("jam").textContent = "data tidak terbaca"; }
}
muat(); setInterval(muat, 5000);
</script>
"""

class H(BaseHTTPRequestHandler):
    def send(self, body, kind):
        self.send_response(200)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(body.encode())

    def do_GET(self):
        if self.path == "/data":
            self.send(json.dumps(data()), "application/json")
        else:
            self.send(PAGE, "text/html")

    def do_POST(self):
        if self.headers.get("Origin") != "http://localhost:5000":
            return self.send_error(403)
        f = parse_qs(self.rfile.read(int(self.headers["Content-Length"])).decode())
        a = f["a"][0]
        msg = {"ctr": int(time.time() * 1000)}
        if a == "auto":
            msg["mode"] = "auto"
        elif a in ("on", "off"):
            msg.update(mode="manual", pump=1 if a == "on" else 0)
        else:
            msg.update(on=int(f["lo"][0]), off=int(f["hi"][0]))
        c = client("operator")
        c.publish(BASE + "cmd", json.dumps(msg), qos=1).wait_for_publish(10)
        c.disconnect()
        c.loop_stop()
        print("terkirim", msg)
        self.send_response(303)
        self.send_header("Location", "/")
        self.end_headers()

ThreadingHTTPServer(("127.0.0.1", 5000), H).serve_forever()