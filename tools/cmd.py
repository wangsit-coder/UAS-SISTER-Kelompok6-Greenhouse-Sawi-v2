# contoh: python tools/cmd.py mode=manual pump=1 | offline=60 | net=bad | mode=auto on=75 off=90
import json, sys, time
from common import client
from config import BASE

msg = {"ctr": int(time.time() * 1000)}
for a in sys.argv[1:]:
    k, v = a.split("=")
    msg[k] = v if k in ("mode", "net") else int(v)
c = client("operator")
c.publish(BASE + "cmd", json.dumps(msg), qos=1).wait_for_publish(10)
print("terkirim", msg)