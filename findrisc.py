"""Logika perhitungan FINDRISC dan manajemen database SQLite gluko.care."""

from datetime import datetime
from io import BytesIO
import json
import random
import sqlite3
import string
from fpdf import FPDF
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

DB_PATH = "glucoguard_data.db"

_EXTRA_COLUMNS = {
    "nama": "TEXT",
    "berat_badan": "REAL",
    "tinggi_badan": "REAL",
    "aktivitas": "TEXT",
    "sayur": "TEXT",
    "hipertensi": "TEXT",
    "gula_tinggi": "TEXT",
    "gestasional": "TEXT",
    "keluarga": "TEXT",
    "minuman_manis": "TEXT",
    "merokok": "TEXT",
    "pola_tidur": "TEXT",
    "gejala_3p": "TEXT",
    "keluhan_lain": "TEXT",
    "rincian_skor": "TEXT",
}


def init_db(db_path: str = DB_PATH) -> None:
    """Inisialisasi tabel skrining dan migrasi kolom tambahan jika diperlukan."""
    with sqlite3.connect(db_path) as conn:
        c = conn.cursor()
        c.execute("""
            CREATE TABLE IF NOT EXISTS skrining_records (
                kode_unik TEXT PRIMARY KEY,
                waktu TEXT,
                nama TEXT,
                usia INTEGER,
                gender TEXT,
                imt REAL,
                lingkar_perut REAL,
                skor INTEGER,
                tingkat_risiko TEXT,
                peluang TEXT,
                berat_badan REAL,
                tinggi_badan REAL,
                aktivitas TEXT,
                sayur TEXT,
                hipertensi TEXT,
                gula_tinggi TEXT,
                gestasional TEXT,
                keluarga TEXT,
                minuman_manis TEXT,
                merokok TEXT,
                pola_tidur TEXT,
                gejala_3p TEXT,
                keluhan_lain TEXT,
                rincian_skor TEXT
            )
        """)
        c.execute("PRAGMA table_info(skrining_records)")
        existing_cols = {row[1] for row in c.fetchall()}
        for col_name, col_type in _EXTRA_COLUMNS.items():
            if col_name not in existing_cols:
                c.execute(f"ALTER TABLE skrining_records ADD COLUMN {col_name} {col_type}")
        conn.commit()


def buat_kode_unik(db_path: str = DB_PATH) -> str:
    """Buat kode unik responden yang belum terdaftar di database."""
    tgl = datetime.now().strftime("%y%m%d")
    with sqlite3.connect(db_path) as conn:
        c = conn.cursor()
        for _ in range(20):
            acak = "".join(random.choices(string.ascii_uppercase + string.digits, k=5))
            kode = f"DBC-{tgl}-{acak}"
            c.execute("SELECT 1 FROM skrining_records WHERE kode_unik = ?", (kode,))
            if c.fetchone() is None:
                return kode
    raise RuntimeError("Gagal menghasilkan kode unik setelah 20 percobaan.")


def hitung_imt(berat_kg: float, tinggi_cm: float) -> float:
    """Hitung Indeks Massa Tubuh (kg/m^2) dibulatkan 1 desimal."""
    tinggi_m = tinggi_cm / 100.0
    return round(berat_kg / (tinggi_m ** 2), 1)


def kategori_imt(imt: float) -> str:
    """Kategorikan IMT berdasarkan ambang batas Asia-Pasifik/Kemenkes."""
    if imt < 18.5:
        return "Berat Badan Kurang"
    if imt < 23.0:
        return "Normal"
    if imt < 25.0:
        return "Kelebihan Berat Badan (Berisiko)"
    if imt < 30.0:
        return "Obesitas I"
    return "Obesitas II"


def kategori_risiko(skor: int) -> tuple[str, str]:
    """Kembalikan label tingkat risiko dan estimasi peluang 10 tahun berdasarkan skor FINDRISC."""
    if skor < 7:
        return "Risiko Rendah", "1 dari 100 orang (1%) berisiko mengalami diabetes dalam 10 tahun."
    if skor <= 11:
        return "Risiko Sedikit Meningkat", "1 dari 25 orang (4%) berisiko mengalami diabetes dalam 10 tahun."
    if skor <= 14:
        return "Risiko Sedang", "1 dari 6 orang (17%) berisiko mengalami diabetes dalam 10 tahun."
    if skor <= 20:
        return "Risiko Tinggi", "1 dari 3 orang (33%) berisiko mengalami diabetes dalam 10 tahun."
    return "Risiko Sangat Tinggi", "1 dari 2 orang (50%) berisiko mengalami diabetes dalam 10 tahun."


def hitung_findrisc(
    usia: int,
    gender: str,
    berat_kg: float,
    tinggi_cm: float,
    lingkar_perut: float,
    aktivitas: str,
    sayur: str,
    hipertensi: str,
    gula_tinggi: str,
    keluarga: str,
) -> dict:
    """Hitung skor total FINDRISC beserta rincian poin tiap parameter."""
    imt = hitung_imt(berat_kg, tinggi_cm)

    poin_usia = 0 if usia < 45 else (2 if usia <= 54 else (3 if usia <= 64 else 4))
    poin_imt = 0 if imt < 25 else (1 if imt <= 30 else 3)

    if gender == "Laki-laki":
        poin_lp = 0 if lingkar_perut < 94 else (3 if lingkar_perut <= 102 else 4)
    else:
        poin_lp = 0 if lingkar_perut < 80 else (3 if lingkar_perut <= 88 else 4)

    poin_aktivitas = 0 if "Ya" in aktivitas else 2
    poin_sayur = 0 if sayur == "Setiap hari" else 1
    poin_hipertensi = 2 if hipertensi == "Ya" else 0
    poin_gula = 5 if gula_tinggi == "Ya" else 0
    poin_keluarga = 0 if keluarga == "Tidak ada" else (3 if "tingkat 2" in keluarga else 5)

    rincian = [
        {"faktor": "Usia", "nilai": f"{usia} tahun", "poin": poin_usia},
        {"faktor": "Indeks Massa Tubuh (IMT)", "nilai": f"{imt} kg/m²", "poin": poin_imt},
        {"faktor": "Lingkar Perut", "nilai": f"{lingkar_perut} cm ({gender})", "poin": poin_lp},
        {"faktor": "Aktivitas Fisik ≥30 mnt/hari", "nilai": aktivitas, "poin": poin_aktivitas},
        {"faktor": "Konsumsi Sayur & Buah", "nilai": sayur, "poin": poin_sayur},
        {"faktor": "Obat Tekanan Darah Tinggi", "nilai": hipertensi, "poin": poin_hipertensi},
        {"faktor": "Riwayat Gula Darah Tinggi", "nilai": gula_tinggi, "poin": poin_gula},
        {"faktor": "Riwayat Diabetes Keluarga", "nilai": keluarga, "poin": poin_keluarga},
    ]

    skor = sum(item["poin"] for item in rincian)
    tingkat, peluang = kategori_risiko(skor)

    return {
        "imt": imt,
        "skor": skor,
        "tingkat": tingkat,
        "peluang": peluang,
        "rincian": rincian,
    }


def simpan_skrining(data: dict, db_path: str = DB_PATH) -> None:
    """Simpan hasil skrining ke database SQLite dengan koneksi per transaksi."""
    with sqlite3.connect(db_path) as conn:
        c = conn.cursor()
        c.execute(
            """
            INSERT INTO skrining_records (
                kode_unik, waktu, nama, usia, gender, imt, lingkar_perut,
                skor, tingkat_risiko, peluang, berat_badan, tinggi_badan,
                aktivitas, sayur, hipertensi, gula_tinggi, gestasional, keluarga,
                minuman_manis, merokok, pola_tidur, gejala_3p, keluhan_lain,
                rincian_skor
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["kode"],
                data["waktu"],
                data.get("nama", "-"),
                data["usia"],
                data["gender"],
                data["imt"],
                data["lp"],
                data["skor"],
                data["tingkat"],
                data["peluang"],
                data.get("bb"),
                data.get("tb"),
                data.get("aktivitas"),
                data.get("sayur"),
                data.get("hipertensi"),
                data.get("gula_tinggi"),
                data.get("gestasional"),
                data.get("keluarga"),
                data.get("minuman_manis"),
                data.get("merokok"),
                data.get("pola_tidur"),
                data.get("gejala_3p"),
                data.get("keluhan_lain"),
                json.dumps(data.get("rincian", []), ensure_ascii=False),
            ),
        )
        conn.commit()


def cari_skrining(kode_unik: str, db_path: str = DB_PATH) -> dict | None:
    """Cari data skrining berdasarkan kode unik responden."""
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute("SELECT * FROM skrining_records WHERE kode_unik = ?", (kode_unik,))
        row = c.fetchone()
        if row is None:
            return None
        hasil = dict(row)
        if hasil.get("rincian_skor"):
            try:
                hasil["rincian"] = json.loads(hasil["rincian_skor"])
            except json.JSONDecodeError:
                hasil["rincian"] = []
        else:
            hasil["rincian"] = []
        return hasil


def hapus_skrining(kode_list: list[str], db_path: str = DB_PATH) -> int:
    """Hapus data skrining berdasarkan daftar kode unik."""
    if not kode_list:
        return 0
    with sqlite3.connect(db_path) as conn:
        c = conn.cursor()
        placeholders = ",".join("?" for _ in kode_list)
        c.execute(f"DELETE FROM skrining_records WHERE kode_unik IN ({placeholders})", tuple(kode_list))
        conn.commit()
        return c.rowcount


def hapus_semua_skrining(db_path: str = DB_PATH) -> int:
    """Hapus seluruh data skrining dari database lokal."""
    with sqlite3.connect(db_path) as conn:
        c = conn.cursor()
        c.execute("DELETE FROM skrining_records")
        conn.commit()
        return c.rowcount


def ambil_semua_skrining(db_path: str = DB_PATH) -> list[dict]:
    """Ambil seluruh data skrining dari yang terbaru untuk halaman rekap admin."""
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute("SELECT * FROM skrining_records ORDER BY rowid DESC")
        return [dict(row) for row in c.fetchall()]


EKSPOR_KOLOM = [
    ("kode_unik", "Kode Unik"),
    ("waktu", "Waktu Skrining"),
    ("nama", "Nama / Inisial"),
    ("usia", "Usia (Tahun)"),
    ("gender", "Jenis Kelamin"),
    ("berat_badan", "Berat Badan (kg)"),
    ("tinggi_badan", "Tinggi Badan (cm)"),
    ("imt", "IMT (kg/m2)"),
    ("lingkar_perut", "Lingkar Perut (cm)"),
    ("aktivitas", "Aktivitas Fisik"),
    ("sayur", "Konsumsi Sayur & Buah"),
    ("hipertensi", "Obat Hipertensi"),
    ("gula_tinggi", "Riwayat Gula Tinggi"),
    ("gestasional", "Diabetes Gestasional (Wanita)"),
    ("keluarga", "Riwayat Keluarga"),
    ("minuman_manis", "Konsumsi Manis"),
    ("merokok", "Kebiasaan Merokok"),
    ("pola_tidur", "Pola Tidur"),
    ("gejala_3p", "Keluhan 3P"),
    ("keluhan_lain", "Lelah / Kesemutan"),
    ("skor", "Total Skor"),
    ("tingkat_risiko", "Tingkat Risiko"),
    ("peluang", "Estimasi Peluang"),
]


def _nilai_ekspor(row: dict, db_key: str):
    """Ambil nilai kolom secara aman baik dari dict DB maupun dict session form."""
    alias = {
        "kode_unik": "kode",
        "berat_badan": "bb",
        "tinggi_badan": "tb",
        "lingkar_perut": "lp",
        "tingkat_risiko": "tingkat",
    }
    val = row.get(db_key)
    if val is None and db_key in alias:
        val = row.get(alias[db_key])
    return "-" if val is None or val == "" else val


def rapikan_baris_ekspor(rows: list[dict]) -> list[dict]:
    """Ubah daftar record menjadi kolom terstruktur dengan header rapi."""
    hasil = []
    for row in rows:
        hasil.append({label: _nilai_ekspor(row, key) for key, label in EKSPOR_KOLOM})
    return hasil


def buat_excel_rekap(rows: list[dict]) -> bytes:
    """Buat file Excel (.xlsx) dengan header berwarna, border, dan lebar kolom otomatis."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Rekap gluko.care"

    headers = [label for _, label in EKSPOR_KOLOM]
    ws.append(headers)

    header_fill = PatternFill(start_color="3730A3", end_color="3730A3", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    zebra_fill = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")
    thin_side = Side(style="thin", color="CBD5E1")
    cell_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = cell_border
    ws.row_dimensions[1].height = 26

    data_rapi = rapikan_baris_ekspor(rows)
    for row_idx, item in enumerate(data_rapi, start=2):
        ws.append([item[label] for label in headers])
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=row_idx, column=col_idx)
            cell.font = Font(name="Calibri", size=10.5, color="0F172A")
            cell.border = cell_border
            cell.alignment = Alignment(
                horizontal="center" if col_idx in (1, 4, 6, 7, 8, 9, 15) else "left",
                vertical="center",
                wrap_text=True,
            )
            if row_idx % 2 == 1:
                cell.fill = zebra_fill

    for col_idx, label in enumerate(headers, start=1):
        max_len = len(label)
        for row_idx in range(2, len(data_rapi) + 2):
            val_str = str(ws.cell(row=row_idx, column=col_idx).value or "")
            if len(val_str) > max_len:
                max_len = len(val_str)
        ws.column_dimensions[get_column_letter(col_idx)].width = min(max(max_len + 4, 13), 42)

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{max(len(data_rapi) + 1, 1)}"

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _buka_worksheet_gsheet(service_account_info: dict, spreadsheet_ref: str, worksheet_name: str = "Rekap"):
    """Buka atau buat worksheet Google Sheets menggunakan Service Account."""
    import gspread

    gc = gspread.service_account_from_dict(service_account_info)
    if spreadsheet_ref.startswith("http"):
        sh = gc.open_by_url(spreadsheet_ref)
    else:
        sh = gc.open_by_key(spreadsheet_ref)

    try:
        ws = sh.worksheet(worksheet_name)
    except gspread.WorksheetNotFound:
        ws = sh.add_worksheet(title=worksheet_name, rows=1000, cols=len(EKSPOR_KOLOM))

    headers = [label for _, label in EKSPOR_KOLOM]
    first_row = ws.row_values(1)
    if first_row != headers:
        if not first_row:
            ws.append_row(headers, value_input_option="USER_ENTERED")
        else:
            ws.update("A1", [headers], value_input_option="USER_ENTERED")
    return ws


def sinkron_baris_gsheet(
    row: dict,
    service_account_info: dict,
    spreadsheet_ref: str,
    worksheet_name: str = "Rekap",
) -> None:
    """Tambahkan satu hasil skrining baru ke Google Sheets jika belum ada."""
    ws = _buka_worksheet_gsheet(service_account_info, spreadsheet_ref, worksheet_name)
    kode = str(_nilai_ekspor(row, "kode_unik"))
    existing_codes = set(ws.col_values(1)[1:])
    if kode in existing_codes:
        return
    headers = [label for _, label in EKSPOR_KOLOM]
    rapi = rapikan_baris_ekspor([row])[0]
    ws.append_row([rapi[h] for h in headers], value_input_option="USER_ENTERED")


def sinkron_semua_gsheet(
    rows: list[dict],
    service_account_info: dict,
    spreadsheet_ref: str,
    worksheet_name: str = "Rekap",
) -> int:
    """Sinkronkan seluruh data SQLite yang belum ada di Google Sheets; kembalikan jumlah baris baru."""
    ws = _buka_worksheet_gsheet(service_account_info, spreadsheet_ref, worksheet_name)
    existing_codes = set(ws.col_values(1)[1:])
    headers = [label for _, label in EKSPOR_KOLOM]
    baris_baru = []
    for row in reversed(rows):
        kode = str(_nilai_ekspor(row, "kode_unik"))
        if kode not in existing_codes:
            rapi = rapikan_baris_ekspor([row])[0]
            baris_baru.append([rapi[h] for h in headers])
            existing_codes.add(kode)
    if baris_baru:
        ws.append_rows(baris_baru, value_input_option="USER_ENTERED")
    return len(baris_baru)


def format_ringkasan_teks(res: dict) -> str:
    """Format ringkasan hasil skrining untuk diunduh sebagai file teks."""
    baris = [
        "==========================================",
        "  GLUKO.CARE · RINGKASAN SKRINING DIABETES",
        "==========================================",
        f"Kode Unik      : {res['kode']}",
        f"Waktu Skrining : {res['waktu']}",
        f"Nama / Inisial : {res.get('nama', '-')}",
        f"Usia / Gender  : {res['usia']} tahun / {res['gender']}",
        f"IMT            : {res['imt']} kg/m2",
        f"Lingkar Perut  : {res['lp']} cm",
        "------------------------------------------",
        f"Total Skor     : {res['skor']} / 26",
        f"Tingkat Risiko : {res['tingkat']}",
        f"Estimasi Klinis: {res['peluang']}",
    ]
    if res.get("rincian"):
        baris.append("------------------------------------------")
        baris.append("Rincian Poin per Faktor:")
        for item in res["rincian"]:
            baris.append(f"- {item['faktor']} ({item['nilai']}): +{item['poin']} poin")
    baris.extend([
        "------------------------------------------",
        "Catatan: Hasil ini merupakan skrining awal,",
        "bukan diagnosis medis. Konsultasikan ke dokter",
        "atau faskes terdekat untuk pemeriksaan lab",
        "(GDP / GD2PP / HbA1c).",
        "==========================================",
    ])
    return "\n".join(baris) + "\n"


def _latin1_safe(text: object) -> str:
    """Konversi simbol non-Latin1 agar aman dirender oleh font standar PDF."""
    s = str(text)
    replacements = {
        "·": "-",
        "≥": ">=",
        "²": "^2",
        "—": "-",
        "–": "-",
    }
    for src, dst in replacements.items():
        s = s.replace(src, dst)
    return s.encode("latin-1", "replace").decode("latin-1")


def format_ringkasan_pdf(res: dict) -> bytes:
    """Buat dokumen PDF ringkasan hasil skrining untuk diunduh responden."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()

    # Header banner
    pdf.set_fill_color(55, 48, 163)
    pdf.rect(0, 0, 210, 32, style="F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 17)
    pdf.set_y(9)
    pdf.cell(0, 8, "gluko.care - Ringkasan Skrining Diabetes", ln=True, align="C")
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 6, "Instrumen FINDRISC (Finnish Diabetes Risk Score)", ln=True, align="C")

    pdf.set_y(40)
    pdf.set_text_color(15, 23, 42)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "Data Responden", ln=True)
    pdf.set_draw_color(226, 232, 240)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(3)

    info_rows = [
        ("Kode Unik", res["kode"]),
        ("Waktu Skrining", res["waktu"]),
        ("Nama / Inisial", res.get("nama", "-")),
        ("Usia / Gender", f"{res['usia']} tahun / {res['gender']}"),
        ("Indeks Massa Tubuh", f"{res['imt']} kg/m^2"),
        ("Lingkar Perut", f"{res['lp']} cm"),
    ]
    for label, val in info_rows:
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(48, 7, _latin1_safe(label), border=0)
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(0, 7, _latin1_safe(f": {val}"), ln=True)

    pdf.ln(4)
    pdf.set_fill_color(238, 242, 255)
    pdf.set_draw_color(165, 180, 252)
    y_box = pdf.get_y()
    pdf.rect(10, y_box, 190, 26, style="DF")
    pdf.set_xy(14, y_box + 4)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(30, 27, 75)
    pdf.cell(0, 7, _latin1_safe(f"Hasil: {res['tingkat']} (Skor {res['skor']} / 26)"), ln=True)
    pdf.set_x(14)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(182, 6, _latin1_safe(f"Estimasi Klinis: {res['peluang']}"))

    pdf.set_y(y_box + 32)
    pdf.set_text_color(15, 23, 42)
    if res.get("rincian"):
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, "Rincian Poin per Faktor Risiko", ln=True)
        pdf.set_fill_color(241, 245, 249)
        pdf.set_font("Helvetica", "B", 9.5)
        pdf.cell(72, 8, "Faktor", border=1, fill=True)
        pdf.cell(92, 8, "Kondisi / Jawaban", border=1, fill=True)
        pdf.cell(26, 8, "Poin", border=1, ln=True, align="C", fill=True)

        pdf.set_font("Helvetica", "", 9.5)
        for item in res["rincian"]:
            pdf.cell(72, 7.5, _latin1_safe(item["faktor"])[:36], border=1)
            pdf.cell(92, 7.5, _latin1_safe(item["nilai"])[:46], border=1)
            pdf.cell(26, 7.5, f"+{item['poin']}", border=1, ln=True, align="C")

    pdf.ln(6)
    pdf.set_font("Helvetica", "I", 9)
    pdf.set_text_color(71, 85, 105)
    pdf.multi_cell(
        0,
        5,
        _latin1_safe(
            "Disclaimer Medis: Hasil ini merupakan skrining dan edukasi awal, bukan diagnosis medis. "
            "Diagnosis pasti diabetes hanya dapat ditegakkan oleh dokter melalui pemeriksaan laboratorium "
            "(Gula Darah Puasa, GD2PP, atau HbA1c)."
        ),
    )

    return bytes(pdf.output())
