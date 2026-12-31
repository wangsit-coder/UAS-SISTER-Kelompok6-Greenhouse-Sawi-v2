import json, time
from common import client
from config import BASE

log = open("data/security_log.txt", "a", encoding="utf-8", buffering=1)
def note(*a):
    line = time.strftime("%F %T ") + " ".join(map(str, a))
    print(line)
    log.write(line + "\n")

bad = client("operator", password="salah")
note("UJI 1 password salah:", bad.result)
bad.loop_stop()

n2 = client("node2")
n2.on_publish = lambda c, u, mid, rc, p: note("UJI 2 node2 publish ke cmd node1:", rc)
n2.publish(BASE + "cmd", json.dumps({"ctr": 1}), qos=1)
time.sleep(3)

def on_message(c, u, m):
    note("UJI 3 balasan perangkat:", m.payload.decode())

op = client("operator", on_message, [BASE + "status"])
old = json.dumps({"ctr": int(time.time() * 1000), "mode": "auto"})
for i in (1, 2):
    note("UJI 3 kirim ke-", i, old)
    op.publish(BASE + "cmd", old, qos=1)
    time.sleep(4)