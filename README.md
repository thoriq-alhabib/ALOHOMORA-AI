# Chatbot Informasi Akademik Sains Data UPGRISBA (Starter Kit)

Starter kit berbasis Flask dengan **6 berkas data JSON real-time** (data contoh/dummy) yang siap diperbarui ke data resmi tanpa mengubah kode program.

## Cara Menjalankan
1. Instal dependensi:
   pip install -r requirements.txt
2. Jalankan server:
   python app.py
3. Buka browser:
   http://127.0.0.1:5000

## Cara Memperbarui Data (Real-Time)
Edit langsung berkas di folder `data/` (`jadwal_kuliah.json`, `ruangan.json`, `dosen.json`, `pengumuman.json`, `layanan_akademik.json`, `status_antrean.json`). Server tidak memakai cache tetap, sehingga perubahan langsung terbaca pada pertanyaan berikutnya.
