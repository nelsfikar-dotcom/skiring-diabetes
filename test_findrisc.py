from io import BytesIO
import os
import sqlite3
import tempfile
import unittest
from openpyxl import load_workbook

from findrisc import (
    ambil_semua_skrining,
    buat_excel_rekap,
    buat_kode_unik,
    cari_skrining,
    format_ringkasan_pdf,
    format_ringkasan_teks,
    hitung_findrisc,
    hitung_imt,
    init_db,
    kategori_imt,
    kategori_risiko,
    rapikan_baris_ekspor,
    simpan_skrining,
)


class TestFindriscScoring(unittest.TestCase):
    def test_hitung_imt(self):
        self.assertEqual(hitung_imt(62.0, 165.0), 22.8)
        self.assertEqual(hitung_imt(75.0, 150.0), 33.3)
        self.assertEqual(kategori_imt(22.8), "Normal")
        self.assertEqual(kategori_imt(33.3), "Obesitas II")

    def test_skor_minimum_nol(self):
        res = hitung_findrisc(
            usia=25,
            gender="Laki-laki",
            berat_kg=60.0,
            tinggi_cm=170.0,
            lingkar_perut=80.0,
            aktivitas="Ya, rutin setiap hari",
            sayur="Setiap hari",
            hipertensi="Tidak",
            gula_tinggi="Tidak",
            keluarga="Tidak ada",
        )
        self.assertEqual(res["skor"], 0)
        self.assertEqual(res["tingkat"], "Risiko Rendah")
        self.assertEqual(len(res["rincian"]), 8)

    def test_skor_maksimum_26(self):
        res = hitung_findrisc(
            usia=65,
            gender="Perempuan",
            berat_kg=95.0,
            tinggi_cm=160.0,
            lingkar_perut=95.0,
            aktivitas="Tidak rutin",
            sayur="Tidak setiap hari",
            hipertensi="Ya",
            gula_tinggi="Ya",
            keluarga="Ya: Orang tua, saudara kandung, atau anak kandung (keluarga tingkat 1)",
        )
        self.assertEqual(res["skor"], 26)
        self.assertEqual(res["tingkat"], "Risiko Sangat Tinggi")

    def test_batas_lingkar_perut_gender(self):
        # Laki-laki 94 cm -> +3 poin; Perempuan 80 cm -> +3 poin
        pria = hitung_findrisc(30, "Laki-laki", 60, 170, 94, "Ya, rutin setiap hari", "Setiap hari", "Tidak", "Tidak", "Tidak ada")
        wanita = hitung_findrisc(30, "Perempuan", 55, 165, 80, "Ya, rutin setiap hari", "Setiap hari", "Tidak", "Tidak", "Tidak ada")
        self.assertEqual(pria["skor"], 3)
        self.assertEqual(wanita["skor"], 3)

    def test_kategori_risiko_batas(self):
        self.assertEqual(kategori_risiko(6)[0], "Risiko Rendah")
        self.assertEqual(kategori_risiko(7)[0], "Risiko Sedikit Meningkat")
        self.assertEqual(kategori_risiko(11)[0], "Risiko Sedikit Meningkat")
        self.assertEqual(kategori_risiko(12)[0], "Risiko Sedang")
        self.assertEqual(kategori_risiko(14)[0], "Risiko Sedang")
        self.assertEqual(kategori_risiko(15)[0], "Risiko Tinggi")
        self.assertEqual(kategori_risiko(20)[0], "Risiko Tinggi")
        self.assertEqual(kategori_risiko(21)[0], "Risiko Sangat Tinggi")


class TestDatabaseAndReport(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "test.db")
        init_db(self.db_path)

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_simpan_dan_cari_skrining(self):
        kode = buat_kode_unik(self.db_path)
        self.assertTrue(kode.startswith("DBC-"))

        hasil = hitung_findrisc(
            48, "Laki-laki", 78.0, 170.0, 96.0,
            "Tidak rutin", "Tidak setiap hari", "Ya", "Tidak",
            "Ya: Kakek/nenek, paman/bibi, atau sepupu (keluarga tingkat 2)"
        )
        record = {
            "kode": kode,
            "waktu": "06 Dec 2026, 05:00",
            "nama": "Budi",
            "usia": 48,
            "gender": "Laki-laki",
            "bb": 78.0,
            "tb": 170.0,
            "imt": hasil["imt"],
            "lp": 96.0,
            "aktivitas": "Tidak rutin",
            "sayur": "Tidak setiap hari",
            "hipertensi": "Ya",
            "gula_tinggi": "Tidak",
            "gestasional": "Tidak / Tidak berlaku (Laki-laki)",
            "keluarga": "Ya: Kakek/nenek, paman/bibi, atau sepupu (keluarga tingkat 2)",
            "minuman_manis": "Jarang / tidak setiap hari",
            "merokok": "Tidak",
            "pola_tidur": "Cukup (6-8 jam/hari)",
            "gejala_3p": "Tidak",
            "keluhan_lain": "Tidak",
            "skor": hasil["skor"],
            "tingkat": hasil["tingkat"],
            "peluang": hasil["peluang"],
            "rincian": hasil["rincian"],
        }
        simpan_skrining(record, self.db_path)

        loaded = cari_skrining(kode, self.db_path)
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded["kode_unik"], kode)
        self.assertEqual(loaded["skor"], hasil["skor"])
        self.assertEqual(len(loaded["rincian"]), 8)

        teks = format_ringkasan_teks(record)
        self.assertIn(kode, teks)
        self.assertIn("Rincian Poin per Faktor:", teks)

        pdf_bytes = format_ringkasan_pdf(record)
        self.assertTrue(pdf_bytes.startswith(b"%PDF-"))

        semua = ambil_semua_skrining(self.db_path)
        self.assertEqual(len(semua), 1)
        self.assertEqual(semua[0]["kode_unik"], kode)

        rapi = rapikan_baris_ekspor(semua)
        self.assertEqual(rapi[0]["Kode Unik"], kode)
        self.assertEqual(rapi[0]["Nama / Inisial"], "Budi")
        self.assertEqual(rapi[0]["Kebiasaan Merokok"], "Tidak")

        xlsx_bytes = buat_excel_rekap(semua)
        self.assertTrue(xlsx_bytes.startswith(b"PK"))
        wb = load_workbook(BytesIO(xlsx_bytes))
        ws = wb["Rekap gluko.care"]
        self.assertEqual(ws.cell(row=1, column=1).value, "Kode Unik")
        self.assertEqual(ws.cell(row=2, column=1).value, kode)

    def test_migrasi_tabel_lama(self):
        old_db = os.path.join(self.tmpdir.name, "old.db")
        with sqlite3.connect(old_db) as conn:
            conn.execute("""
                CREATE TABLE skrining_records (
                    kode_unik TEXT PRIMARY KEY,
                    waktu TEXT,
                    usia INTEGER,
                    gender TEXT,
                    imt REAL,
                    lingkar_perut REAL,
                    skor INTEGER,
                    tingkat_risiko TEXT,
                    peluang TEXT
                )
            """)
            conn.commit()

        init_db(old_db)
        with sqlite3.connect(old_db) as conn:
            cols = {row[1] for row in conn.execute("PRAGMA table_info(skrining_records)")}
        self.assertIn("rincian_skor", cols)
        self.assertIn("aktivitas", cols)


if __name__ == "__main__":
    unittest.main()
