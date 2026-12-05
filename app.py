import streamlit as st
import pandas as pd
from datetime import datetime

# ==========================================
# KONFIGURASI HALAMAN
# ==========================================
st.set_page_config(
    page_title="DiabeCheck · Skrining Risiko Diabetes",
    page_icon="🩸",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ==========================================
# CUSTOM CSS (TAMPILAN MODERN & BERSIH)
# ==========================================
st.markdown(
    """
<style>
    .main-header {
        background: linear-gradient(135deg, #0f766e 0%, #0ea5e9 100%);
        padding: 2rem;
        border-radius: 15px;
        color: white;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
    }
    .main-header h1 {
        color: white;
        margin: 0;
        font-size: 2.2rem;
        font-weight: 700;
    }
    .main-header p {
        color: #e0f2fe;
        margin-top: 0.5rem;
        font-size: 1.05rem;
    }
    .card {
        background-color: #ffffff;
        padding: 1.5rem;
        border-radius: 12px;
        border: 1px solid #e2e8f0;
        box-shadow: 0 2px 8px rgba(0,0,0,0.04);
        margin-bottom: 1rem;
    }
    .result-box-low {
        background-color: #ecfdf5;
        border-left: 6px solid #10b981;
        padding: 1.5rem;
        border-radius: 10px;
        color: #065f46;
    }
    .result-box-mod {
        background-color: #fffbeb;
        border-left: 6px solid #f59e0b;
        padding: 1.5rem;
        border-radius: 10px;
        color: #92400e;
    }
    .result-box-high {
        background-color: #fef2f2;
        border-left: 6px solid #ef4444;
        padding: 1.5rem;
        border-radius: 10px;
        color: #991b1b;
    }
</style>
""",
    unsafe_allow_html=True,
)

# ==========================================
# HEADER APLIKASI
# ==========================================
st.markdown(
    """
<div class="main-header">
    <h1>🩸 DiabeCheck — Skrining Risiko Diabetes Melitus</h1>
    <p>Instrumen deteksi dini risiko Diabetes Tipe 2 berbasis kuesioner klinis FINDRISC (Finnish Diabetes Risk Score).</p>
</div>
""",
    unsafe_allow_html=True,
)

# ==========================================
# SIDEBAR INFORMASI & PANDUAN
# ==========================================
with st.sidebar:
    st.image("https://cdn-icons-png.flaticon.com/512/2966/2966327.png", width=80)
    st.title("Tentang DiabeCheck")
    st.info(
        "Aplikasi ini membantu menilai tingkat risiko seseorang mengalami **Diabetes Melitus Tipe 2** "
        "dalam 10 tahun ke depan berdasarkan faktor usia, antropometri (IMT & lingkar perut), "
        "gaya hidup, serta riwayat kesehatan."
    )
    st.markdown("### 📊 Kategori Skor Risiko")
    st.markdown("""
    - **< 7:** Risiko Rendah (1%)
    - **7 – 11:** Risiko Sedikit Meningkat (4%)
    - **12 – 14:** Risiko Sedang (17%)
    - **15 – 20:** Risiko Tinggi (33%)
    - **> 20:** Risiko Sangat Tinggi (50%)
    """)
    st.warning(
        "⚠️ **Disclaimer:** Hasil skrining ini bersifat edukatif dan bukan pengganti diagnosis dokter."
    )

# ==========================================
# FORM INPUT SKRINING
# ==========================================
col_form, col_result = st.columns([1.2, 1], gap="large")

with col_form:
    st.subheader("📋 Formulir Data & Kuesioner Pasien")

    with st.form("form_skrining_diabetes"):
        # Data Identitas
        st.markdown("**1. Identitas Dasar**")
        c1, c2 = st.columns(2)
        with c1:
            nama = st.text_input(
                "Nama Lengkap / Inisial", placeholder="Contoh: Budi Santoso"
            )
            jenis_kelamin = st.selectbox("Jenis Kelamin", ["Laki-laki", "Perempuan"])
        with c2:
            usia = st.number_input(
                "Usia (Tahun)", min_value=15, max_value=100, value=30, step=1
            )

        st.divider()

        # Data Antropometri
        st.markdown("**2. Pengukuran Tubuh (Antropometri)**")
        c3, c4, c5 = st.columns(3)
        with c3:
            berat_badan = st.number_input(
                "Berat Badan (kg)",
                min_value=30.0,
                max_value=200.0,
                value=65.0,
                step=0.5,
            )
        with c4:
            tinggi_badan = st.number_input(
                "Tinggi Badan (cm)",
                min_value=100.0,
                max_value=220.0,
                value=165.0,
                step=0.5,
            )
        with c5:
            lingkar_perut = st.number_input(
                "Lingkar Perut (cm)",
                min_value=50.0,
                max_value=180.0,
                value=82.0,
                step=0.5,
            )

        st.divider()

        # Gaya Hidup & Gejala
        st.markdown("**3. Gaya Hidup & Riwayat Kesehatan**")
        aktivitas_fisik = st.radio(
            "Apakah Anda melakukan aktivitas fisik/olahraga minimal 30 menit setiap hari?",
            ["Ya", "Tidak"],
            horizontal=True,
        )

        konsumsi_sayur_buah = st.radio(
            "Seberapa sering Anda mengonsumsi sayur, buah, atau makanan berserat?",
            ["Setiap hari", "Tidak setiap hari"],
            horizontal=True,
        )

        riwayat_hipertensi = st.radio(
            "Apakah Anda pernah mengonsumsi obat tekanan darah tinggi (hipertensi) secara rutin?",
            ["Tidak", "Ya"],
            horizontal=True,
        )

        riwayat_gula_tinggi = st.radio(
            "Apakah Anda pernah dinyatakan memiliki kadar gula darah tinggi (saat pemeriksaan kesehatan/hamil)?",
            ["Tidak", "Ya"],
            horizontal=True,
        )

        riwayat_keluarga = st.selectbox(
            "Apakah ada anggota keluarga yang terdiagnosis Diabetes Melitus?",
            [
                "Tidak ada",
                "Ya: Kakek/nenek, bibi/paman, atau sepupu (keluarga tingkat 2)",
                "Ya: Orang tua, saudara kandung, atau anak kandung (keluarga tingkat 1)",
            ],
        )

        st.divider()
        st.markdown("**4. Keluhan Gejala Klasik Diabetes (Opsional/Pendukung)**")
        gejala = st.multiselect(
            "Pilih gejala yang sering Anda rasakan akhir-akhir ini:",
            [
                "Sering merasa sangat haus (Polidipsia)",
                "Sering buang air kecil terutama malam hari (Poliuria)",
                "Cepat lapar meski sudah makan (Polifagia)",
                "Berat badan turun drastis tanpa sebab jelas",
                "Sering kesemutan atau baal di tangan/kaki",
                "Luka sulit sembuh",
            ],
        )

        submitted = st.form_submit_button(
            "🔍 Analisis Risiko Diabetes", use_container_width=True, type="primary"
        )


# ==========================================
# LOGIKA PERHITUNGAN SKOR FINDRISC
# ==========================================
def hitung_risiko_diabetes(
    usia, jk, bb, tb, lp, aktivitas, sayur, hipertensi, gula_tinggi, keluarga
):
    skor = 0
    rincian = {}

    # 1. Skor Usia
    if usia < 45:
        s_usia = 0
    elif 45 <= usia <= 54:
        s_usia = 2
    elif 55 <= usia <= 64:
        s_usia = 3
    else:
        s_usia = 4
    skor += s_usia
    rincian["Usia"] = s_usia

    # 2. Skor IMT (Indeks Massa Tubuh)
    tinggi_m = tb / 100.0
    imt = round(bb / (tinggi_m**2), 1)
    if imt < 25:
        s_imt = 0
    elif 25 <= imt <= 30:
        s_imt = 1
    else:
        s_imt = 3
    skor += s_imt
    rincian["IMT"] = s_imt

    # 3. Skor Lingkar Perut
    if jk == "Laki-laki":
        if lp < 94:
            s_lp = 0
        elif 94 <= lp <= 102:
            s_lp = 3
        else:
            s_lp = 4
    else:
        if lp < 80:
            s_lp = 0
        elif 80 <= lp <= 88:
            s_lp = 3
        else:
            s_lp = 4
    skor += s_lp
    rincian["Lingkar Perut"] = s_lp

    # 4. Aktivitas Fisik
    s_akt = 0 if aktivitas == "Ya" else 2
    skor += s_akt
    rincian["Aktivitas Fisik"] = s_akt

    # 5. Konsumsi Sayur & Buah
    s_sayur = 0 if konsumsi_sayur_buah == "Setiap hari" else 1
    skor += s_sayur
    rincian["Pola Makan"] = s_sayur

    # 6. Riwayat Obat Hipertensi
    s_hip = 2 if hipertensi == "Ya" else 0
    skor += s_hip
    rincian["Hipertensi"] = s_hip

    # 7. Riwayat Gula Darah Tinggi
    s_gula = 5 if gula_tinggi == "Ya" else 0
    skor += s_gula
    rincian["Riwayat Gula Tinggi"] = s_gula

    # 8. Riwayat Keluarga
    if keluarga == "Tidak ada":
        s_kel = 0
    elif "tingkat 2" in keluarga:
        s_kel = 3
    else:
        s_kel = 5
    skor += s_kel
    rincian["Riwayat Keluarga"] = s_kel

    return skor, imt, rincian


# ==========================================
# KOLOM HASIL ANALISIS
# ==========================================
with col_result:
    st.subheader("📊 Hasil Evaluasi & Rekomendasi")

    if submitted:
        skor_total, imt, rincian_skor = hitung_risiko_diabetes(
            usia,
            jenis_kelamin,
            berat_badan,
            tinggi_badan,
            lingkar_perut,
            aktivitas_fisik,
            konsumsi_sayur_buah,
            riwayat_hipertensi,
            riwayat_gula_tinggi,
            riwayat_keluarga,
        )

        # Kategori Status IMT
        if imt < 18.5:
            status_imt = "Berat Badan Kurang"
        elif 18.5 <= imt < 25.0:
            status_imt = "Normal"
        elif 25.0 <= imt < 30.0:
            status_imt = "Berlebih (Overweight)"
        else:
            status_imt = "Obesitas"

        # Metrik Ringkasan
        m1, m2, m3 = st.columns(3)
        m1.metric("Total Skor FINDRISC", f"{skor_total} / 26")
        m2.metric("Indeks Massa Tubuh", f"{imt} kg/m²", status_imt)
        m3.metric("Gejala Klasik", f"{len(gejala)} Gejala")

        st.markdown("---")

        # Penentuan Tingkat Risiko
        if skor_total < 7:
            kategori = "RISIKO RENDAH"
            estimasi = (
                "1 dari 100 orang (1%) berisiko mengalami diabetes dalam 10 tahun."
            )
            box_class = "result-box-low"
            saran = [
                "Pertahankan pola makan seimbang (kurangi gula berlebih dan karbohidrat olahan).",
                "Tetap rutin berolahraga minimal 150 menit per minggu.",
                "Lakukan pemeriksaan gula darah rutin setiap 1–3 tahun sekali.",
            ]
        elif 7 <= skor_total <= 11:
            kategori = "RISIKO SEDIKIT MENINGKAT"
            estimasi = (
                "1 dari 25 orang (4%) berisiko mengalami diabetes dalam 10 tahun."
            )
            box_class = "result-box-low"
            saran = [
                "Mulai perhatikan porsi konsumsi gula harian (maksimal 4 sendok makan/hari).",
                "Tingkatkan konsumsi serat dari sayuran hijau dan buah rendah indeks glikemik.",
                "Jaga berat badan dan lingkar perut tetap ideal.",
            ]
        elif 12 <= skor_total <= 14:
            kategori = "RISIKO SEDANG"
            estimasi = (
                "1 dari 6 orang (17%) berisiko mengalami diabetes dalam 10 tahun."
            )
            box_class = "result-box-mod"
            saran = [
                "Disarankan melakukan pemeriksaan **Gula Darah Puasa (GDP)** atau **HbA1c** di fasilitas kesehatan.",
                "Terapkan program penurunan berat badan jika IMT di atas normal.",
                "Konsultasikan pengaturan pola makan dengan ahli gizi atau dokter umum.",
            ]
        elif 15 <= skor_total <= 20:
            kategori = "RISIKO TINGGI"
            estimasi = (
                "1 dari 3 orang (33%) berisiko mengalami diabetes dalam 10 tahun."
            )
            box_class = "result-box-high"
            saran = [
                "**Segera periksakan kadar gula darah** (GDP, GD2PP, dan HbA1c) ke puskesmas atau klinik terdekat.",
                "Waspadai gejala klasik seperti sering haus, sering buang air kecil, dan penurunan berat badan.",
                "Ubah gaya hidup secara intensif di bawah pengawasan tenaga medis.",
            ]
        else:
            kategori = "RISIKO SANGAT TINGGI"
            estimasi = (
                "1 dari 2 orang (50%) berisiko mengalami diabetes dalam 10 tahun."
            )
            box_class = "result-box-high"
            saran = [
                "**Sangat disarankan berkonsultasi langsung dengan Dokter** untuk pemeriksaan laboratorium lengkap.",
                "Kemungkinan besar Anda sudah berada pada fase **Prediabetes** atau **Diabetes Tipe 2** yang belum terdiagnosis.",
                "Pantau tekanan darah dan kadar gula darah secara berkala.",
            ]

        # Tampilkan Kotak Hasil
        nama_tampil = nama if nama.strip() != "" else "Pengguna"
        st.markdown(
            f"""
        <div class="{box_class}">
            <h3 style="margin-top:0;">Status: {kategori}</h3>
            <p><strong>Pasien:</strong> {nama_tampil} ({jenis_kelamin}, {usia} tahun)</p>
            <p><strong>Estimasi Klinis:</strong> {estimasi}</p>
        </div>
        """,
            unsafe_allow_html=True,
        )

        # Peringatan Tambahan Jika Ada Gejala Klasik
        if len(gejala) >= 2:
            st.error(
                f"⚠️ **Perhatian Khusus:** Anda melaporkan **{len(gejala)} gejala klasik diabetes**. "
                "Meskipun skor kuesioner rendah atau sedang, adanya gejala ini menandakan perlunya "
                "pemeriksaan gula darah sewaktu (GDS) secepatnya."
            )

        # Daftar Rekomendasi
        st.markdown("### 💡 Rekomendasi Tindakan")
        for item in saran:
            st.markdown(f"- {item}")

        # Visualisasi Kontribusi Faktor Risiko
        st.markdown("### 📈 Kontribusi Faktor Risiko Anda")
        df_rincian = pd.DataFrame(
            {
                "Faktor Risiko": list(rincian_skor.keys()),
                "Poin Skor": list(rincian_skor.values()),
            }
        ).set_index("Faktor Risiko")
        st.bar_chart(df_rincian)

        # Tombol Download Laporan CSV
        laporan_data = pd.DataFrame(
            [
                {
                    "Tanggal Skrining": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "Nama": nama_tampil,
                    "Usia": usia,
                    "Jenis Kelamin": jenis_kelamin,
                    "IMT": imt,
                    "Lingkar Perut (cm)": lingkar_perut,
                    "Skor FINDRISC": skor_total,
                    "Kategori Risiko": kategori,
                    "Jumlah Gejala": len(gejala),
                }
            ]
        )
        csv = laporan_data.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="📥 Unduh Hasil Skrining (CSV)",
            data=csv,
            file_name=f"hasil_skrining_diabetes_{nama_tampil.lower().replace(' ', '_')}.csv",
            mime="text/csv",
            use_container_width=True,
        )
    else:
        st.info(
            "👈 Silakan lengkapi formulir di sebelah kiri, lalu klik tombol **Analisis Risiko Diabetes** untuk melihat hasil evaluasi."
        )
