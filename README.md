# gluko.care · Skrining Risiko Diabetes Tipe 2

Aplikasi web berbasis **Streamlit** untuk skrining dini risiko Diabetes Melitus Tipe 2 menggunakan instrumen standar **FINDRISC (Finnish Diabetes Risk Score)** secara anonim.

## Fitur Utama
- **Beranda & Informed Consent**: Penjelasan instrumen skrining dan persetujuan sukarela sebelum mengisi formulir.
- **Formulir Skrining FINDRISC (8 Parameter)**: Menghitung skor risiko (0–26), Indeks Massa Tubuh (IMT), kategori risiko 10 tahun, rincian poin per faktor, serta tombol unduh ringkasan hasil (`.txt`).
- **Pelacakan Riwayat Anonim**: Menyimpan hasil di SQLite lokal (`glucoguard_data.db`) menggunakan kode unik responden (`DBC-YYMMDD-XXXXX`).
- **Direktori Faskes & Panduan Gizi**: Daftar rumah sakit rujukan (Makassar) beserta tautan Google Maps dan edukasi pola makan/aktivitas fisik.

## Struktur Proyek
- `app.py` — Antarmuka pengguna Streamlit dan navigasi tab.
- `findrisc.py` — Logika perhitungan skor FINDRISC, format ringkasan, dan manajemen database SQLite.
- `test_findrisc.py` — Unit test untuk perhitungan FINDRISC dan operasi database.
- `.streamlit/config.toml` — Konfigurasi tema terang (*light mode*).
- `requirements.txt` — Daftar dependensi Python.

## Cara Menjalankan
1. Buat dan aktifkan virtual environment (opsional, disarankan):
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   ```
2. Pasang dependensi:
   ```bash
   pip install -r requirements.txt
   ```
3. Jalankan aplikasi:
   ```bash
   streamlit run app.py
   ```

## Menjalankan Unit Test
```bash
python -m unittest discover -v
```

> **Disclaimer Medis:** gluko.care adalah alat skrining dan edukasi awal, bukan alat diagnosis medis. Diagnosis diabetes hanya dapat ditegakkan oleh tenaga medis melalui pemeriksaan laboratorium (GDP, GD2PP, atau HbA1c).
