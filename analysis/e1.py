# Membuat ulang profil sintetis yang sama dengan e1_wokwi.ino (seed 42) untuk CSV dan grafik
import csv, math, statistics
import matplotlib.pyplot as plt

s = 42
def acak():
    global s
    s ^= (s << 13) & 0xFFFFFFFF
    s ^= s >> 17
    s ^= (s << 5) & 0xFFFFFFFF
    return s

truth, raw, filt = [], [], []
for i in range(3600):
    asli = 82.5 + 12 * math.sin(2 * math.pi * i * 2 / 1800.0)
    u, v = (acak() % 9999 + 1) / 10000.0, (acak() % 10000) / 10000.0
    x = asli + 2 * math.sqrt(-2 * math.log(u)) * math.cos(2 * math.pi * v)
    if acak() % 100 < 2:
        x += 25 if acak() % 2 else -25
    truth.append(asli)
    raw.append(min(100, max(0, x)))
    filt.append(statistics.mean(raw[-10:]))

def switches(data, lo, hi):
    pump, n = False, 0
    for v in data:
        new = True if v < lo else False if v >= hi else pump
        n += new != pump
        pump = new
    return n

rows = [(name, switches(d, lo, hi) / 2, statistics.pstdev(d), statistics.pstdev(a - b for a, b in zip(d, truth)))
        for name, d, lo, hi in (("tunggal", raw, 82.5, 82.5), ("tunggal+filter", filt, 82.5, 82.5),
                                ("hysteresis", raw, 75, 90), ("hysteresis+filter", filt, 75, 90))]
with open("data/e1_raw.csv", "w", newline="") as f:
    csv.writer(f).writerows([("asli", "mentah", "filter")] + list(zip(truth, raw, filt)))
with open("data/e1_hasil.csv", "w", newline="") as f:
    csv.writer(f).writerows([("varian", "switching_per_jam", "sb_pembacaan", "std_galat")] + rows)
for r in rows:
    print("%s: %.1f switching/jam, SB pembacaan %.3f, SB galat %.3f" % r)
plt.bar([r[0] for r in rows], [r[1] for r in rows])
plt.ylabel("Switching per jam")
plt.tight_layout()
plt.savefig("data/e1_switching.png", dpi=200)