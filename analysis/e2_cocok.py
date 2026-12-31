# python analysis/e2_cocok.py gangguan   (perlu data/e2_gangguan_serial.txt dari Serial Monitor)
import csv, re, sys

k = sys.argv[1]
log = open(f"data/e2_{k}_serial.txt", encoding="utf-8").read()
tiba = {int(x) for x in re.findall(r'"ctr":(\d+)', log)}
rows = list(csv.DictReader(open(f"data/e2_{k}.csv")))
for q in ("0", "1"):
    r = [x for x in rows if x["qos"] == q]
    cmd = sum(int(x["ctr"]) not in tiba for x in r)
    balas = sum(int(x["ctr"]) in tiba and not x["rtt_ms"] for x in r)
    print(f"QoS {q}: n={len(r)} perintah tidak sampai={cmd} balasan hilang/terlambat={balas}")
