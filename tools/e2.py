# python tools/e2.py normal   |   python tools/e2.py gangguan
import csv, json, statistics, sys, threading, time
from common import client
from config import BASE

kondisi = sys.argv[1]
got, want = threading.Event(), [0]

def on_message(c, u, m):
    d = json.loads(m.payload)
    if d.get("ctr") == want[0] and d.get("event") == "OK":
        got.set()

c = client("operator", on_message, [BASE + "status"])

def send(qos, **kw):
    want[0] = int(time.time() * 1000)
    got.clear()
    t = time.perf_counter()
    c.publish(BASE + "cmd", json.dumps({"ctr": want[0], **kw}), qos=qos)
    return (time.perf_counter() - t) * 1000 if got.wait(10) else None

send(1, mode="manual", pump=0, net="bad" if kondisi == "gangguan" else "ok")
with open(f"data/e2_{kondisi}.csv", "w", newline="") as f:
    out = csv.writer(f)
    out.writerow(["qos", "percobaan", "ctr", "rtt_ms"])
    for qos in (0, 1):
        res = []
        for i in range(30):
            ms = send(qos, pump=(i + 1) % 2)
            res.append(ms)
            out.writerow([qos, i + 1, want[0], "" if ms is None else round(ms, 1)])
            print(qos, i + 1, ms)
            time.sleep(2.3)
        ok = sorted(x for x in res if x is not None)
        if len(ok) > 1:
            print(f"QoS {qos}: median={statistics.median(ok):.0f} ms p95={statistics.quantiles(ok, n=20, method='inclusive')[-1]:.0f} ms hilang={100 * (30 - len(ok)) / 30:.1f}%")
send(1, net="ok", mode="auto")