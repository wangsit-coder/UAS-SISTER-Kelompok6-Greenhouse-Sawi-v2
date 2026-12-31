# Jalankan dari folder utama repositori: python analysis/paper_figs.py
import csv, statistics
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

plt.rcParams.update({"font.size": 8, "font.family": "serif"})

# Arsitektur tiga lapis
fig, ax = plt.subplots(figsize=(3.4, 3.6)); ax.set_xlim(0, 10); ax.set_ylim(0, 11); ax.axis("off")
def box(x, y, w, h, t):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.08", fc="#eef5ee", ec="#245c2a"))
    ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=7)
def arrow(x1, y1, x2, y2, t):
    ax.annotate("", (x2, y2), (x1, y1), arrowprops=dict(arrowstyle="<->"))
    ax.text((x1 + x2) / 2 + .2, (y1 + y2) / 2, t, fontsize=6.5, va="center")
ax.text(0, 10.7, "Lapis perangkat", weight="bold")
box(.3, 8.8, 2.8, 1.4, "Potensiometer\n(tanah, ADC)\nDHT22 (GPIO)"); box(4, 8.8, 2.6, 1.4, "ESP32\nfilter, hysteresis,\nantrean"); box(7.5, 8.8, 2.2, 1.4, "Relay pompa\ndan LED")
arrow(3.2, 9.5, 3.9, 9.5, ""); arrow(6.7, 9.5, 7.4, 9.5, "")
ax.text(0, 7.6, "Lapis jaringan", weight="bold")
box(2.5, 5.8, 5.6, 1.3, "Broker EMQX Serverless\nautentikasi dan ACL per topik")
arrow(5.3, 8.7, 5.3, 7.2, "Wi-Fi, MQTT/TLS 8883")
ax.text(0, 4.6, "Lapis aplikasi", weight="bold")
box(.3, 2.5, 3, 1.4, "bridge.py\nack, deduplikasi"); box(6.3, 2.5, 3.4, 1.4, "Dashboard web\n(operator)")
box(.3, .2, 3, 1.3, "InfluxDB 2.7\nretensi 30 hari"); box(6.3, .2, 3.4, 1.3, "Grafana\ngrafik dan rule")
arrow(3, 5.7, 1.8, 4, "MQTT/TLS"); arrow(7.6, 5.7, 8, 4, "MQTT/TLS")
arrow(1.8, 2.4, 1.8, 1.6, "HTTP"); arrow(3.4, .85, 6.2, .85, ""); ax.text(4.8, 1.1, "Flux", ha="center", fontsize=6.5)
arrow(7.3, 2.4, 3.4, 1.5, "")
plt.savefig("data/fig_arsitektur.png", dpi=300, bbox_inches="tight"); plt.close()

# Deret waktu E1 (600 detik pertama)
r = list(csv.DictReader(open("data/e1_raw.csv")))[:900]
t = [i * 2 / 60 for i in range(len(r))]
fig, a = plt.subplots(2, 1, figsize=(3.4, 3.2), sharex=True)
for ax, key, name in ((a[0], "mentah", "Mentah"), (a[1], "filter", "Moving average N=10")):
    ax.plot(t, [float(x[key]) for x in r], lw=.6)
    for v in (75, 90):
        ax.axhline(v, color="r", ls="--", lw=.6)
    ax.set_title(name, fontsize=8); ax.set_ylabel("% KL")
a[1].set_xlabel("Waktu (menit)")
plt.tight_layout(); plt.savefig("data/fig_e1_deret.png", dpi=300); plt.close()

# Diagram alir kontrol
fig, ax = plt.subplots(figsize=(3.4, 4.3)); ax.set_xlim(0, 10); ax.set_ylim(0, 13); ax.axis("off")
steps = ["Baca ADC kelembapan tanah\n(tiap 2 detik)", "Tambah derau dan lonjakan,\nbatasi 0–100%", "Moving average N = 10",
         "Mode otomatis?\n(tidak: ikuti perintah manual)", "filt < 75%: pompa ON\nfilt ≥ 90%: pompa OFF\nlainnya: pertahankan",
         "Pompa ON > 60 detik?\nya: OFF dan kunci 30 detik", "Tiap 60 detik: rata-rata\nmasuk antrean telemetri"]
for i, s in enumerate(steps):
    y = 11.6 - i * 1.85
    box(1.5, y, 7, 1.2, s)
    if i < 6:
        ax.annotate("", (5, y - .6), (5, y - .08), arrowprops=dict(arrowstyle="->"))
plt.savefig("data/fig_alir.png", dpi=300, bbox_inches="tight"); plt.close()

# Diagram urutan store-and-forward
fig, ax = plt.subplots(figsize=(3.4, 3.3)); ax.set_xlim(0, 10); ax.set_ylim(0, 10); ax.axis("off")
for x, n in ((1.2, "ESP32"), (5, "Broker"), (8.8, "bridge.py")):
    ax.text(x, 9.6, n, ha="center", weight="bold"); ax.plot([x, x], [0, 9.3], "k:", lw=.7)
def msg(y, a, b, t):
    ax.annotate("", (b, y - .25), (a, y), arrowprops=dict(arrowstyle="->"))
    ax.text((a + b) / 2, y + .08, t, ha="center", fontsize=6.5)
msg(8.6, 1.2, 5, "telemetry seq=n"); msg(8.2, 5, 8.8, "teruskan")
msg(7.3, 8.8, 5, "ack seq=n"); msg(6.9, 5, 1.2, "teruskan; hapus dari antrean")
ax.text(5, 5.5, "koneksi putus: pesan n+1, n+2 ditahan di antrean", ha="center", fontsize=6.5, bbox=dict(fc="#fde9e7", ec="r"))
msg(4.5, 1.2, 5, "telemetry seq=n+1"); msg(4.1, 5, 8.8, "teruskan"); msg(3.2, 8.8, 5, "ack seq=n+1")
msg(2.8, 5, 1.2, "teruskan"); msg(1.7, 1.2, 5, "telemetry seq=n+2"); msg(1.3, 5, 8.8, "teruskan")
plt.savefig("data/fig_urutan.png", dpi=300, bbox_inches="tight"); plt.close()

# E2 per percobaan
fig, a = plt.subplots(2, 1, figsize=(3.4, 3.4), sharex=True)
for ax, k in zip(a, ("normal", "gangguan")):
    rows = list(csv.DictReader(open(f"data/e2_{k}.csv")))
    for q, m in (("0", "o"), ("1", "x")):
        s = [x for x in rows if x["qos"] == q]
        ax.plot([int(x["percobaan"]) for x in s], [float(x["rtt_ms"] or "nan") for x in s], m, ms=3.5, label="QoS " + q)
        for x in s:
            if not x["rtt_ms"]:
                ax.axvline(int(x["percobaan"]) + (-.15 if q == "0" else .15), color="C0" if q == "0" else "C1", lw=.8, ls=":")
    ax.set_title("Jaringan " + k, fontsize=8); ax.set_ylabel("ms"); ax.set_ylim(400, 3100)
a[0].legend(fontsize=7); a[1].set_xlabel("Percobaan ke-")
plt.tight_layout(); plt.savefig("data/fig_e2_coba.png", dpi=300); plt.close()