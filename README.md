> [!IMPORTANT]
> **Video Presentasi & Demo Kelompok 6:** [Tonton di YouTube](https://youtu.be/JwMWs2KtNt4)

# Smart Greenhouse Sawi (MQTT)
1. EMQX Serverless: user node1, node2, bridge, operator dan ACL (config/acl.md). CA disimpan ke config/ca.crt.
2. Salin tools/config.example.py ke tools/config.py dan firmware/secrets.example.h ke secrets.h, lalu isi.
   Pasang paket: python -m venv .venv, lalu .\.venv\Scripts\pip install -r requirements.txt
3. Wokwi (ESP32): sketch.ino, diagram.json, secrets.h, libraries.txt.
4. docker compose up -d
5. .\.venv\Scripts\python tools\bridge.py
6. .\.venv\Scripts\python tools\tombol.py lalu buka http://localhost:5000
7. E1: firmware/e1_wokwi/e1_wokwi.ino di proyek Wokwi terpisah, lalu analysis\e1.py (data yang sama)
8. E2: tools\e2.py normal, tools\e2.py gangguan, analysis\e2_plot.py
9. Keamanan: tools\security.py
10. Offline: tools\cmd.py offline=150
11. Grafik laporan: analysis\paper_figs.py
12. Video Presentasi: https://youtu.be/JwMWs2KtNt4 
