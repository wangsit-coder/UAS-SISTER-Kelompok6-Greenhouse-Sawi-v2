import csv
import matplotlib.pyplot as plt

labels, data, lost = [], [], []
for kondisi in ("normal", "gangguan"):
    rows = list(csv.DictReader(open(f"data/e2_{kondisi}.csv")))
    for qos in ("0", "1"):
        sel = [r for r in rows if r["qos"] == qos]
        ok = [float(r["rtt_ms"]) for r in sel if r["rtt_ms"]]
        labels.append(f"{kondisi}\nQoS {qos}")
        data.append(ok)
        lost.append(100 * (len(sel) - len(ok)) / len(sel))

fig, (a, b) = plt.subplots(1, 2, figsize=(10, 4))
a.boxplot(data)
a.set_xticks(range(1, 5), labels)
a.set_ylabel("Latensi pergi-pulang (ms)")
b.bar(labels, lost)
b.set_ylabel("Hilang atau > 10 detik (%)")
plt.tight_layout()
plt.savefig("data/e2_grafik.png", dpi=200)