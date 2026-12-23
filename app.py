from datetime import datetime
import os
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from findrisc import (
    ambil_semua_skrining,
    buat_excel_rekap,
    buat_kode_unik,
    cari_skrining,
    format_ringkasan_pdf,
    hapus_semua_skrining,
    hapus_skrining,
    hitung_findrisc,
    init_db,
    kategori_imt,
    rapikan_baris_ekspor,
    simpan_skrining,
    sinkron_baris_gsheet,
    sinkron_semua_gsheet,
)

# ==========================================
# 1. KONFIGURASI HALAMAN & DATABASE
# ==========================================
st.set_page_config(
    page_title="gluko.care · Skrining Risiko Diabetes",
    page_icon="⚕️",
    layout="wide",
    initial_sidebar_state="collapsed",
)


@st.cache_resource
def setup_database():
    init_db()
    return True


setup_database()

# ==========================================
# 2. STATE NAVIGASI & ADMIN
# ==========================================
if "active_tab" not in st.session_state:
    st.session_state.active_tab = "Beranda"
if "hasil_terbaru" not in st.session_state:
    st.session_state.hasil_terbaru = None
if "consent_disetujui" not in st.session_state:
    st.session_state.consent_disetujui = False
if "admin_unlocked" not in st.session_state:
    st.session_state.admin_unlocked = False
if "scroll_to_result" not in st.session_state:
    st.session_state.scroll_to_result = False


def pindah_halaman(nama_tab: str) -> None:
    st.session_state.active_tab = nama_tab
    for key in ("page", "route"):
        if key in st.query_params:
            del st.query_params[key]


route_param = (st.query_params.get("page") or st.query_params.get("route") or "").strip().lower()
if route_param == "rekap":
    st.session_state.active_tab = "Rekap"


def warna_risiko(tingkat: str) -> tuple[str, str, str]:
    """Kembalikan (warna_teks, warna_bg, warna_border) sesuai tingkat risiko."""
    mapping = {
        "Risiko Rendah": ("#166534", "#dcfce7", "#86efac"),
        "Risiko Sedikit Meningkat": ("#075985", "#e0f2fe", "#7dd3fc"),
        "Risiko Sedang": ("#92400e", "#fef3c7", "#fcd34d"),
        "Risiko Tinggi": ("#9a3412", "#ffedd5", "#fdba74"),
        "Risiko Sangat Tinggi": ("#991b1b", "#fee2e2", "#fca5a5"),
    }
    return mapping.get(tingkat, ("#1e293b", "#f1f5f9", "#cbd5e1"))


def get_admin_pin() -> str:
    try:
        return str(st.secrets["admin_pin"])
    except Exception:
        return os.environ.get("GLUCOGUARD_ADMIN_PIN", "glucoguard123")


def get_gsheet_config() -> tuple[dict, str] | None:
    """Ambil konfigurasi Google Sheets dari st.secrets jika tersedia."""
    try:
        sa = dict(st.secrets["gcp_service_account"])
        ref = str(st.secrets.get("gsheet_url") or st.secrets.get("gsheet_id") or "").strip()
        if sa and ref:
            return sa, ref
    except Exception:
        pass
    return None


# ==========================================
# 3. CUSTOM CSS (MODERN HEALTH-TECH LIGHT UI)
# ==========================================
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

    :root {
        color-scheme: light !important;
    }
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {background: transparent !important;}

    .stApp {
        background: linear-gradient(180deg, #f8fafc 0%, #eef2ff 100%) !important;
        color: #0f172a !important;
        font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
    }

    /* Jangan timpa font-family pada span agar ikon Material Symbols (arrow expander, dll) tetap muncul */
    .stApp p, .stApp label, .stApp li, .stApp h1, .stApp h2, .stApp h3, .stApp h4 {
        color: #0f172a !important;
        font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
    }
    [data-testid="stIconMaterial"], .material-symbols-rounded {
        font-family: 'Material Symbols Rounded' !important;
        color: #334155 !important;
    }

    /* Pastikan dropdown selectbox/multiselect & tooltip terbaca jelas */
    div[data-baseweb="popover"], ul[role="listbox"], li[role="option"] {
        background-color: #ffffff !important;
        color: #0f172a !important;
    }
    li[role="option"]:hover {
        background-color: #eef2ff !important;
    }

    /* Pastikan metrik & caption terbaca jelas */
    div[data-testid="stMetricLabel"] p, div[data-testid="stCaptionContainer"] p {
        color: #475569 !important;
    }
    div[data-testid="stMetricValue"] div {
        color: #0f172a !important;
    }

    div[data-baseweb="input"] > div, div[data-baseweb="select"] > div {
        background-color: #ffffff !important;
        border: 1.5px solid #cbd5e1 !important;
        color: #0f172a !important;
        border-radius: 12px !important;
        transition: border-color 0.2s ease;
    }
    div[data-baseweb="input"] > div:focus-within, div[data-baseweb="select"] > div:focus-within {
        border-color: #4f46e5 !important;
        box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.12) !important;
    }
    input {
        color: #0f172a !important;
        -webkit-text-fill-color: #0f172a !important;
    }

    div[data-testid="stExpander"] {
        background-color: #f8fafc !important;
        border: 1px solid #e2e8f0 !important;
        border-radius: 14px !important;
    }
    div[data-testid="stExpander"] summary {
        background-color: #eef2ff !important;
        color: #1e1b4b !important;
        border-radius: 12px !important;
        font-weight: 600 !important;
    }

    div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #ffffff !important;
        border-radius: 22px !important;
        border: 1px solid #e2e8f0 !important;
        padding: 26px !important;
        box-shadow: 0 10px 30px -10px rgba(15, 23, 42, 0.06) !important;
    }

    .brand-bar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 12px;
        background: #ffffff;
        padding: 16px 26px;
        border-radius: 20px;
        border: 1px solid #e2e8f0;
        margin-bottom: 16px;
        box-shadow: 0 4px 16px rgba(15, 23, 42, 0.04);
    }
    .brand-logo {
        display: flex;
        align-items: center;
        gap: 14px;
    }
    .logo-box {
        background: linear-gradient(135deg, #4f46e5 0%, #2563eb 100%);
        color: #ffffff !important;
        width: 46px;
        height: 46px;
        border-radius: 14px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 22px;
        font-weight: bold;
        box-shadow: 0 6px 14px rgba(79, 70, 229, 0.25);
    }

    .indigo-hero {
        background: linear-gradient(125deg, #1e1b4b 0%, #3730a3 55%, #2563eb 100%);
        border-radius: 24px;
        padding: 40px 38px;
        margin-bottom: 22px;
        box-shadow: 0 20px 35px -12px rgba(55, 48, 163, 0.35);
    }
    .stApp .indigo-hero,
    .stApp .indigo-hero * {
        color: #ffffff !important;
    }
    .hero-tag {
        display: inline-block;
        background: rgba(255, 255, 255, 0.16);
        border: 1px solid rgba(255, 255, 255, 0.28);
        padding: 6px 14px;
        border-radius: 999px;
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 0.6px;
        margin-bottom: 14px;
    }

    .feature-box {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 18px;
        padding: 22px;
        height: 100%;
        box-shadow: 0 4px 14px rgba(15, 23, 42, 0.03);
        transition: transform 0.15s ease, box-shadow 0.15s ease;
    }
    .feature-box:hover {
        transform: translateY(-2px);
        box-shadow: 0 10px 24px rgba(15, 23, 42, 0.06);
    }
    .icon-circle {
        width: 46px;
        height: 46px;
        border-radius: 12px;
        background: #eef2ff;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 22px;
        margin-bottom: 14px;
    }

    .risk-banner {
        border-radius: 16px;
        padding: 18px 22px;
        margin: 12px 0 16px 0;
    }

    .section-badge {
        display: inline-block;
        background: #eef2ff;
        color: #4338ca !important;
        padding: 4px 12px;
        border-radius: 999px;
        font-size: 12px;
        font-weight: 700;
        margin-bottom: 8px;
    }

    /* ===== PROFESSIONAL BUTTON STYLES ===== */
    /* Primary buttons (Submit, Continue, etc.) */
    div.stButton > button[kind="primary"],
    div[data-testid="stFormSubmitButton"] > button,
    div[data-testid="stDownloadButton"] > button {
        background: linear-gradient(135deg, #4f46e5 0%, #3b82f6 100%) !important;
        border: none !important;
        border-radius: 12px !important;
        padding: 0.75rem 1.5rem !important;
        font-weight: 600 !important;
        font-size: 15px !important;
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        box-shadow:
            0 4px 14px rgba(79, 70, 229, 0.25),
            0 0 0 1px rgba(79, 70, 229, 0.08) !important;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important;
        letter-spacing: 0.01em !important;
    }
    div.stButton > button[kind="primary"]:hover,
    div[data-testid="stFormSubmitButton"] > button:hover,
    div[data-testid="stDownloadButton"] > button:hover {
        transform: translateY(-2px) !important;
        box-shadow:
            0 8px 24px rgba(79, 70, 229, 0.3),
            0 0 0 1px rgba(79, 70, 229, 0.12) !important;
        background: linear-gradient(135deg, #4338ca 0%, #2563eb 100%) !important;
    }
    div.stButton > button[kind="primary"]:active,
    div[data-testid="stFormSubmitButton"] > button:active,
    div[data-testid="stDownloadButton"] > button:active {
        transform: translateY(0) !important;
        box-shadow:
            0 2px 8px rgba(79, 70, 229, 0.2),
            0 0 0 1px rgba(79, 70, 229, 0.1) !important;
        transition: all 0.1s ease !important;
    }
    div.stButton > button[kind="primary"]:focus-visible,
    div[data-testid="stFormSubmitButton"] > button:focus-visible,
    div[data-testid="stDownloadButton"] > button:focus-visible {
        outline: none !important;
        box-shadow:
            0 0 0 3px rgba(79, 70, 229, 0.35),
            0 4px 14px rgba(79, 70, 229, 0.25) !important;
    }
    div.stButton > button[kind="primary"] p,
    div.stButton > button[kind="primary"] span,
    div.stButton > button[kind="primary"] div,
    div[data-testid="stFormSubmitButton"] > button p,
    div[data-testid="stFormSubmitButton"] > button span,
    div[data-testid="stFormSubmitButton"] > button div,
    div[data-testid="stDownloadButton"] > button p,
    div[data-testid="stDownloadButton"] > button span {
        color: #ffffff !important;
    }

    /* Secondary buttons (Back, Cancel, etc.) */
    div.stButton > button[kind="secondary"] {
        background-color: #ffffff !important;
        border: 1.5px solid #e2e8f0 !important;
        border-radius: 12px !important;
        padding: 0.7rem 1.4rem !important;
        font-weight: 600 !important;
        font-size: 15px !important;
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        color: #334155 !important;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04) !important;
        transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1) !important;
    }
    div.stButton > button[kind="secondary"]:hover {
        border-color: #a5b4fc !important;
        background-color: #f8fafc !important;
        transform: translateY(-1px) !important;
        box-shadow: 0 6px 16px rgba(79, 70, 229, 0.12) !important;
    }
    div.stButton > button[kind="secondary"]:active {
        transform: translateY(0) !important;
        box-shadow: 0 1px 4px rgba(15, 23, 42, 0.06) !important;
        transition: all 0.1s ease !important;
    }
    div.stButton > button[kind="secondary"]:focus-visible {
        outline: none !important;
        box-shadow:
            0 0 0 3px rgba(79, 70, 229, 0.25),
            0 2px 6px rgba(15, 23, 42, 0.04) !important;
        border-color: #4f46e5 !important;
    }
    div.stButton > button[kind="secondary"] p {
        color: #334155 !important;
    }

    /* Disabled state */
    div.stButton > button:disabled,
    div[data-testid="stFormSubmitButton"] > button:disabled,
    div[data-testid="stDownloadButton"] > button:disabled {
        opacity: 0.5 !important;
        cursor: not-allowed !important;
        transform: none !important;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04) !important;
    }

    /* ===== STREAMLIT RADIO BUTTONS AS SELECTABLE PILLS ===== */
    div[data-testid="stRadio"] {
        margin: 8px 0 16px 0;
    }
    div[data-testid="stRadio"] [data-testid="stRadioGroup"] {
        display: flex !important;
        flex-direction: row;
        flex-wrap: wrap;
        gap: 10px;
        width: 100%;
    }
    div[data-testid="stRadio"] label[data-testid="stRadioOption"] {
        display: inline-flex !important;
        flex: 0 1 auto;
        min-width: 0;
        flex-direction: row;
        align-items: center;
        justify-content: center;
        padding: 10px 16px !important;
        background: #ffffff;
        border: 1.5px solid #dbe3f0;
        border-radius: 999px;
        cursor: pointer;
        transition: all 0.18s ease;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
        gap: 8px;
        position: relative;
    }
    div[data-testid="stRadio"] label[data-testid="stRadioOption"] > div:last-child {
        display: flex;
        align-items: center;
        gap: 8px;
    }
    div[data-testid="stRadio"] label[data-testid="stRadioOption"] > div:last-child > div:first-child {
        display: none !important;
    }
    div[data-testid="stRadio"] label[data-testid="stRadioOption"]:hover {
        border-color: #818cf8;
        background: #f5f6ff;
        box-shadow: 0 4px 12px rgba(79, 70, 229, 0.1);
        transform: translateY(-1px);
    }
    div[data-testid="stRadio"] label[data-testid="stRadioOption"][data-selected="true"] {
        border-color: #4f46e5;
        background: linear-gradient(135deg, #4f46e5 0%, #6366f1 100%);
        box-shadow: 0 4px 12px rgba(79, 70, 229, 0.24);
    }

    div[data-testid="stRadio"] label[data-testid="stRadioOption"]::before {
        content: "";
        display: grid;
        place-items: center;
        width: 18px;
        height: 18px;
        border-radius: 50%;
        border: 1.5px solid #cbd5e1;
        flex-shrink: 0;
        transition: all 0.2s ease;
        background: #ffffff;
    }
    div[data-testid="stRadio"] label[data-testid="stRadioOption"][data-selected="true"]::before {
        content: "";
        border-color: #ffffff;
        background: #ffffff;
        background-image: radial-gradient(circle, #4f46e5 0 4px, #ffffff 4.5px);
    }
    div[data-testid="stRadio"] label[data-testid="stRadioOption"] [data-testid="stMarkdownContainer"] p {
        font-size: 15px;
        font-weight: 500;
        color: #1e293b;
        line-height: 1.4;
        margin: 0;
        transition: color 0.2s ease;
    }
    div[data-testid="stRadio"] label[data-testid="stRadioOption"][data-selected="true"] [data-testid="stMarkdownContainer"] p {
        color: #ffffff !important;
        font-weight: 600;
    }
    div[data-testid="stRadio"] label[data-testid="stRadioOption"]:has(input:focus-visible) {
        outline: 3px solid rgba(79, 70, 229, 0.3);
        outline-offset: 2px;
    }

    /* Selectbox styling for family history question */
    .custom-select-wrapper {
        position: relative;
    }
    .custom-select-wrapper select {
        width: 100%;
        padding: 14px 48px 14px 18px;
        font-size: 15px;
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-weight: 500;
        color: #1e293b;
        background: #ffffff;
        border: 2px solid #e2e8f0;
        border-radius: 14px;
        appearance: none;
        cursor: pointer;
        transition: all 0.2s ease;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
    }
    .custom-select-wrapper select:hover {
        border-color: #a5b4fc;
        box-shadow: 0 6px 20px rgba(79, 70, 229, 0.1);
    }
    .custom-select-wrapper select:focus {
        outline: none;
        border-color: #4f46e5;
        box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.15), 0 6px 20px rgba(79, 70, 229, 0.1);
    }
    .custom-select-wrapper::after {
        content: "▼";
        position: absolute;
        right: 18px;
        top: 50%;
        transform: translateY(-50%);
        font-size: 11px;
        color: #64748b;
        pointer-events: none;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# 4. BAR NAVIGASI ATAS (6 TAB UTAMA)
# ==========================================
spacer_l, wrapper, spacer_r = st.columns([0.2, 3.6, 0.2])

with wrapper:
    st.markdown("""
    <div class="brand-bar">
        <div class="brand-logo">
            <div class="logo-box">
                <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#ffffff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                    <path d="M10 2v4"/>
                    <path d="M14 2v4"/>
                    <path d="M5 10h14"/>
                    <path d="M6 10a6 6 0 0 0 12 0"/>
                    <path d="M9 16l-1 5h8l-1-5"/>
                    <path d="M15.5 4.5l3-2.5"/>
                </svg>
            </div>
            <div>
                <div style="font-weight:800; font-size:20px; color:#0f172a !important;">gluko.care</div>
                <div style="font-size:12.5px; color:#64748b !important;">Platform Skrining Dini Diabetes Melitus Tipe 2</div>
            </div>
        </div>
        <div style="background:#eef2ff; color:#4338ca !important; padding:6px 14px; border-radius:999px; font-size:12px; font-weight:700;">
            Standar Klinis FINDRISC
        </div>
    </div>
    """, unsafe_allow_html=True)

    nav_items = [
        ("Beranda", "🏠 Beranda"),
        ("Skrining", "📝 Skrining"),
        ("Riwayat", "🔎 Riwayat"),
        ("Faskes", "🏥 Faskes"),
        ("Gizi", "🥗 Gizi"),
    ]
    nav_cols = st.columns(len(nav_items))
    for col, (tab_key, label) in zip(nav_cols, nav_items):
        with col:
            if st.button(
                label,
                key=f"nav_{tab_key}",
                type="primary" if st.session_state.active_tab == tab_key else "secondary",
                use_container_width=True,
            ):
                pindah_halaman(tab_key)
                st.rerun()

    st.write("")

    # ==========================================
    # TAB 1: BERANDA
    # ==========================================
    if st.session_state.active_tab == "Beranda":
        st.markdown("""
        <div class="indigo-hero">
            <div class="hero-tag" style="color:#ffffff !important;">DETEKSI DINI TANPA JARUM SUNTIK</div>
            <div style="font-size:34px; font-weight:800; margin:0 0 12px 0; line-height:1.2; color:#ffffff !important;">
                Ukur Tingkat Risiko Diabetes Anda dalam 3 Menit
            </div>
            <p style="font-size:15.5px; max-width:740px; line-height:1.65; opacity:0.95; margin-bottom:0; color:#ffffff !important;">
                gluko.care menggunakan parameter medis <b style="color:#ffffff !important;">FINDRISC (Finnish Diabetes Risk Score)</b> untuk memetakan
                potensi risiko Diabetes Melitus Tipe 2 dalam 10 tahun ke depan berdasarkan profil tubuh dan gaya hidup Anda.
            </p>
        </div>
        """, unsafe_allow_html=True)

        f1, f2, f3 = st.columns(3, gap="medium")
        with f1:
            st.markdown("""
            <div class="feature-box">
                <div class="icon-circle">📊</div>
                <h4 style="margin:0 0 8px 0; font-size:17px;">1. Evaluasi 8 Parameter</h4>
                <p style="font-size:14px; color:#475569 !important; margin:0; line-height:1.55;">
                    Menghitung skor risiko berdasarkan usia, Indeks Massa Tubuh (IMT), lingkar pinggang, pola makan, aktivitas fisik, dan riwayat keluarga.
                </p>
            </div>
            """, unsafe_allow_html=True)
        with f2:
            st.markdown("""
            <div class="feature-box">
                <div class="icon-circle">🔐</div>
                <h4 style="margin:0 0 8px 0; font-size:17px;">2. Privasi Tanpa Identitas</h4>
                <p style="font-size:14px; color:#475569 !important; margin:0; line-height:1.55;">
                    Tidak meminta nama asli, alamat, maupun NIK. Sistem memberikan <b>Kode Unik Responden</b> untuk memantau riwayat skrining Anda.
                </p>
            </div>
            """, unsafe_allow_html=True)
        with f3:
            st.markdown("""
            <div class="feature-box">
                <div class="icon-circle">🩺</div>
                <h4 style="margin:0 0 8px 0; font-size:17px;">3. Rekomendasi Tindak Lanjut</h4>
                <p style="font-size:14px; color:#475569 !important; margin:0; line-height:1.55;">
                    Dapatkan rincian poin risiko, ringkasan yang dapat diunduh, serta daftar rumah sakit rujukan untuk pemeriksaan gula darah.
                </p>
            </div>
            """, unsafe_allow_html=True)

        st.write("")
        with st.container(border=True):
            st.markdown("### Persetujuan Sebelum Memulai (Informed Consent)")
            with st.expander("Klik untuk membaca rincian lembar persetujuan & disclaimer medis"):
                st.markdown("""
                1. **Tujuan Skrining:** Instrumen ini dirancang untuk edukasi dan deteksi dini faktor risiko Diabetes Tipe 2, **bukan alat diagnosis medis**.
                2. **Kerahasiaan Data:** Seluruh isian bersifat anonim dan hanya ditandai dengan kode acak.
                3. **Tindak Lanjut Klinis:** Diagnosis pasti diabetes hanya dapat ditegakkan oleh dokter melalui pemeriksaan laboratorium (Gula Darah Puasa, GD2PP, atau HbA1c).
                """)
            setuju = st.checkbox(
                "Saya telah memahami penjelasan di atas dan bersedia mengisi kuesioner secara sukarela.",
                value=st.session_state.consent_disetujui,
            )
            st.session_state.consent_disetujui = setuju
            if st.button("Lanjut ke Formulir Skrining →", type="primary", disabled=not setuju):
                pindah_halaman("Skrining")
                st.rerun()

    # ==========================================
    # TAB 2: FORMULIR SKRINING (Multi-Step: Bagian A → Bagian B)
    # ==========================================
    elif st.session_state.active_tab == "Skrining":
        if not st.session_state.consent_disetujui:
            with st.container(border=True):
                st.warning("⚠️ Silakan baca dan setujui **Lembar Persetujuan (Informed Consent)** di halaman Beranda terlebih dahulu sebelum mengisi formulir skrining.")
                if st.button("← Kembali ke Beranda untuk Persetujuan", type="primary"):
                    pindah_halaman("Beranda")
                    st.rerun()
        else:
            # Initialize step state
            if "skrining_step" not in st.session_state:
                st.session_state.skrining_step = 1
            if "bagian_a_data" not in st.session_state:
                st.session_state.bagian_a_data = {}

            # Progress indicator
            step = st.session_state.skrining_step
            progress_cols = st.columns([1, 1, 6])
            with progress_cols[0]:
                st.markdown(f"""
                <div style="text-align:center; padding:8px;">
                    <div style="width:36px; height:36px; border-radius:50%; background:{'#4f46e5' if step >= 1 else '#e2e8f0'}; color:{'white' if step >= 1 else '#94a3b8'}; display:flex; align-items:center; justify-content:center; font-weight:700; margin:0 auto 4px auto;">1</div>
                    <div style="font-size:11px; font-weight:600; color:{'#4f46e5' if step >= 1 else '#94a3b8'};">Bagian A</div>
                </div>
                """, unsafe_allow_html=True)
            with progress_cols[1]:
                st.markdown(f"""
                <div style="text-align:center; padding:8px;">
                    <div style="width:36px; height:36px; border-radius:50%; background:{'#4f46e5' if step >= 2 else '#e2e8f0'}; color:{'white' if step >= 2 else '#94a3b8'}; display:flex; align-items:center; justify-content:center; font-weight:700; margin:0 auto 4px auto;">2</div>
                    <div style="font-size:11px; font-weight:600; color:{'#4f46e5' if step >= 2 else '#94a3b8'};">Bagian B</div>
                </div>
                """, unsafe_allow_html=True)
            with progress_cols[2]:
                st.markdown(f"""
                <div style="margin-top:14px;">
                    <div style="height:4px; background:#e2e8f0; border-radius:2px; overflow:hidden;">
                        <div style="width:{50 if step >= 1 else 0}%; height:100%; background:linear-gradient(90deg, #4f46e5, #3b82f6); transition:width 0.3s ease;"></div>
                    </div>
                </div>
                """, unsafe_allow_html=True)

            st.write("")

            # ===================== BAGIAN A =====================
            if not st.session_state.hasil_terbaru and step == 1:
                with st.container(border=True):
                    st.markdown('<span class="section-badge">BAGIAN A</span>', unsafe_allow_html=True)
                    st.markdown("## 📋 Profil & Antropometri")
                    st.caption("Isi data profil dan ukuran tubuh Anda. Data ini digunakan untuk menghitung IMT dan skor risiko.")

                    with st.form("form_bagian_a"):
                        col1, col2 = st.columns(2, gap="large")
                        with col1:
                            nama = st.text_input("Nama ", placeholder="Nama lengkap", value=st.session_state.bagian_a_data.get("nama", ""))
                            usia = st.number_input("Usia Anda saat ini (tahun)", min_value=15, max_value=100, value=st.session_state.bagian_a_data.get("usia", 28))
                            gender = st.selectbox("Jenis Kelamin", ["Laki-laki", "Perempuan"], index=0 if st.session_state.bagian_a_data.get("gender", "Laki-laki") == "Laki-laki" else 1)
                        with col2:
                            bb = st.number_input("Berat Badan (kg)", min_value=30.0, max_value=200.0, value=st.session_state.bagian_a_data.get("bb", 62.0), step=0.5)
                            tb = st.number_input("Tinggi Badan (cm)", min_value=100.0, max_value=220.0, value=st.session_state.bagian_a_data.get("tb", 165.0), step=0.5)
                            lp = st.number_input(
                                "Lingkar Perut / Pinggang (cm)",
                                min_value=50.0,
                                max_value=180.0,
                                value=st.session_state.bagian_a_data.get("lp", 80.0),
                                step=0.5,
                                help="Ukur melingkar sejajar pusar (antara tulang rusuk terbawah dan puncak tulang pinggul) saat napas normal.",
                            )

                        st.write("")
                        col_next, col_space = st.columns([1, 3])
                        with col_next:
                            next_a = st.form_submit_button("Lanjut ke Bagian B →", type="primary", use_container_width=True)

                        if next_a:
                            # Validasi sederhana
                            if not nama.strip():
                                st.error("Nama / Inisial wajib diisi.")
                            elif bb <= 0 or tb <= 0 or lp <= 0:
                                st.error("Berat badan, tinggi badan, dan lingkar perut harus diisi dengan nilai valid.")
                            else:
                                st.session_state.bagian_a_data = {
                                    "nama": nama.strip(),
                                    "usia": usia,
                                    "gender": gender,
                                    "bb": bb,
                                    "tb": tb,
                                    "lp": lp,
                                }
                                st.session_state.skrining_step = 2
                                st.rerun()

            # ===================== BAGIAN B =====================
            elif not st.session_state.hasil_terbaru and step == 2:
                with st.container(border=True):
                    st.markdown('<span class="section-badge">BAGIAN B</span>', unsafe_allow_html=True)
                    st.markdown("## 📋 Riwayat Medis, Faktor Risiko & Gejala Klinis")
                    st.caption("1–5: Riwayat Medis & Faktor Risiko Dasar · 6–10: Gaya Hidup & Gejala Klinis")

                    with st.form("form_bagian_b"):
                        # Question 1: Family history (selectbox)
                        st.markdown("**1. Apakah ada anggota keluarga (orang tua/saudara kandung/kakek-nenek) yang terdiagnosis Diabetes Melitus?**")
                        keluarga = st.selectbox(
                            "",
                            [
                                "Tidak ada",
                                "Ya: Kakek/nenek, paman/bibi, atau sepupu (keluarga tingkat 2)",
                                "Ya: Orang tua, saudara kandung, atau anak kandung (keluarga tingkat 1)",
                            ],
                            label_visibility="collapsed",
                        )

                        # Question 2: Physical activity
                        st.markdown("**2. Apakah Anda berolahraga / beraktivitas fisik minimal 30 menit setiap hari?**")
                        aktivitas = st.radio(
                            "",
                            ["Ya, rutin setiap hari", "Tidak rutin"],
                            horizontal=True,
                            label_visibility="collapsed",
                            key="q2_radio",
                        )

                        # Question 3: Vegetable/fruit consumption
                        st.markdown("**3. Seberapa sering Anda mengonsumsi sayuran dan buah-buahan?**")
                        sayur = st.radio(
                            "",
                            ["Setiap hari", "Tidak setiap hari"],
                            horizontal=True,
                            label_visibility="collapsed",
                            key="q3_radio",
                        )

                        # Question 4: Hypertension history
                        st.markdown("**4. Apakah Anda memiliki riwayat tekanan darah tinggi (hipertensi) atau rutin minum obat darah tinggi?**")
                        hipertensi = st.radio(
                            "",
                            ["Tidak", "Ya"],
                            horizontal=True,
                            label_visibility="collapsed",
                            key="q4_radio",
                        )

                        # Question 5a: High blood sugar history
                        st.markdown("**5a. Apakah Anda pernah dinyatakan memiliki kadar gula darah tinggi saat pemeriksaan kesehatan?**")
                        gula_tinggi = st.radio(
                            "",
                            ["Tidak", "Ya"],
                            horizontal=True,
                            label_visibility="collapsed",
                            key="q5a_radio",
                        )

                        # Question 5b: Gestational diabetes (women only)
                        st.markdown("**5b. Khusus Wanita: Apakah Anda memiliki riwayat diabetes gestasional (gula darah tinggi saat hamil)?**")
                        gestasional = st.radio(
                            "",
                            ["Tidak / Tidak berlaku (Laki-laki)", "Ya, pernah saat hamil"],
                            horizontal=True,
                            label_visibility="collapsed",
                            key="q5b_radio",
                        )

                        # Question 6: Sweet drinks consumption
                        st.markdown("**6. Seberapa sering Anda mengonsumsi makanan/minuman manis (teh manis, kopi susu, minuman kemasan)?**")
                        minuman_manis = st.radio(
                            "",
                            ["Jarang / tidak setiap hari", "Hampir setiap hari / setiap hari"],
                            horizontal=True,
                            label_visibility="collapsed",
                            key="q6_radio",
                        )

                        # Question 7: Smoking
                        st.markdown("**7. Apakah Anda merokok atau sering terpapar asap rokok secara rutin?**")
                        merokok = st.radio(
                            "",
                            ["Tidak", "Ya"],
                            horizontal=True,
                            label_visibility="collapsed",
                            key="q7_radio",
                        )

                        # Question 8: Sleep pattern
                        st.markdown("**8. Bagaimana pola tidur Anda dalam seminggu terakhir?**")
                        pola_tidur = st.radio(
                            "",
                            ["Cukup (6-8 jam/hari)", "Kurang (< 6 jam) / sering begadang"],
                            horizontal=True,
                            label_visibility="collapsed",
                            key="q8_radio",
                        )

                        # Question 9: 3P symptoms
                        st.markdown("**9. Apakah Anda sering mengalami keluhan 3P (sering haus, sering lapar, sering BAK malam hari)?**")
                        gejala_3p = st.radio(
                            "",
                            ["Tidak", "Ya, cukup sering"],
                            horizontal=True,
                            label_visibility="collapsed",
                            key="q9_radio",
                        )

                        # Question 10: Other symptoms
                        st.markdown("**10. Apakah Anda sering merasa cepat lelah, kesemutan di tangan/kaki, atau penglihatan kabur?**")
                        keluhan_lain = st.radio(
                            "",
                            ["Tidak", "Ya, pernah/sering"],
                            horizontal=True,
                            label_visibility="collapsed",
                            key="q10_radio",
                        )

                        st.write("")
                        col_back, col_submit = st.columns([1, 1])
                        with col_back:
                            back_b = st.form_submit_button("← Kembali ke Bagian A", type="secondary", use_container_width=True)
                        with col_submit:
                            submit_b = st.form_submit_button("🔍 Hitung & Analisis Skor Risiko", type="primary", use_container_width=True)

                        if back_b:
                            st.session_state.skrining_step = 1
                            st.rerun()

                        if submit_b:
                            # Ambil data Bagian A
                            a = st.session_state.bagian_a_data
                            riwayat_gula_atau_gestasional = "Ya" if (gula_tinggi == "Ya" or "Ya" in gestasional) else "Tidak"
                            hasil_hitung = hitung_findrisc(
                                usia=a["usia"],
                                gender=a["gender"],
                                berat_kg=a["bb"],
                                tinggi_cm=a["tb"],
                                lingkar_perut=a["lp"],
                                aktivitas=aktivitas,
                                sayur=sayur,
                                hipertensi=hipertensi,
                                gula_tinggi=riwayat_gula_atau_gestasional,
                                keluarga=keluarga,
                            )
                            kode = buat_kode_unik()
                            waktu = datetime.now().strftime("%d %b %Y, %H:%M")

                            record = {
                                "kode": kode,
                                "waktu": waktu,
                                "nama": a["nama"],
                                "usia": a["usia"],
                                "gender": a["gender"],
                                "bb": a["bb"],
                                "tb": a["tb"],
                                "imt": hasil_hitung["imt"],
                                "lp": a["lp"],
                                "aktivitas": aktivitas,
                                "sayur": sayur,
                                "hipertensi": hipertensi,
                                "gula_tinggi": gula_tinggi,
                                "gestasional": gestasional,
                                "keluarga": keluarga,
                                "minuman_manis": minuman_manis,
                                "merokok": merokok,
                                "pola_tidur": pola_tidur,
                                "gejala_3p": gejala_3p,
                                "keluhan_lain": keluhan_lain,
                                "skor": hasil_hitung["skor"],
                                "tingkat": hasil_hitung["tingkat"],
                                "peluang": hasil_hitung["peluang"],
                                "rincian": hasil_hitung["rincian"],
                            }
                            simpan_skrining(record)
                            gs_cfg = get_gsheet_config()
                            if gs_cfg:
                                try:
                                    sinkron_baris_gsheet(record, gs_cfg[0], gs_cfg[1])
                                except Exception:
                                    pass
                            st.session_state.hasil_terbaru = record
                            st.session_state.scroll_to_result = True
                            # Reset step untuk skrining baru nanti
                            st.session_state.skrining_step = 1
                            st.session_state.bagian_a_data = {}
                            st.rerun()

            if st.session_state.hasil_terbaru:
                res = st.session_state.hasil_terbaru
                txt_col, bg_col, brd_col = warna_risiko(res["tingkat"])
                st.write("")
                st.markdown('<div id="hasil-skrining"></div>', unsafe_allow_html=True)
                with st.container(border=True):
                    st.success("✅ Skrining berhasil disimpan! Simpan atau salin Kode Unik Anda di bawah ini:")
                    kode_col, copy_col = st.columns([3, 1.3])
                    with kode_col:
                        st.code(res["kode"], language=None)
                    with copy_col:
                        components.html(
                            f"""
                            <button id="copy-btn" onclick="
                                navigator.clipboard.writeText('{res['kode']}').then(() => {{
                                    const b = document.getElementById('copy-btn');
                                    b.innerText = '✅ Tersalin!';
                                    b.style.background = '#16a34a';
                                    setTimeout(() => {{
                                        b.innerText = '📋 Salin Kode';
                                        b.style.background = 'linear-gradient(135deg, #4f46e5 0%, #3b82f6 100%)';
                                    }}, 2000);
                                }});
                            " style="
                                width: 100%;
                                height: 42px;
                                border: none;
                                border-radius: 10px;
                                background: linear-gradient(135deg, #4f46e5 0%, #3b82f6 100%);
                                color: #ffffff;
                                font-family: 'Plus Jakarta Sans', sans-serif;
                                font-size: 14px;
                                font-weight: 600;
                                cursor: pointer;
                            ">📋 Salin Kode</button>
                            """,
                            height=48,
                        )

                    st.markdown(f"""
                    <div class="risk-banner" style="background:{bg_col}; border:1.5px solid {brd_col};">
                        <div style="font-size:13px; font-weight:700; color:{txt_col} !important; text-transform:uppercase; letter-spacing:0.5px;">
                            Kategori Risiko Anda
                        </div>
                        <div style="font-size:26px; font-weight:800; color:{txt_col} !important; margin:4px 0;">
                            {res['tingkat']} ({res['skor']} / 26 poin)
                        </div>
                        <div style="font-size:14.5px; color:{txt_col} !important;">
                            {res['peluang']}
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

                    st.progress(min(res["skor"] / 26, 1.0))

                    m1, m2, m3, m4 = st.columns(4)
                    m1.metric("Total Skor FINDRISC", f"{res['skor']} / 26")
                    m2.metric("Usia / Gender", f"{res['usia']} th · {res['gender']}")
                    m3.metric("Indeks Massa Tubuh", f"{res['imt']} kg/m²", delta=kategori_imt(res["imt"]), delta_color="off")
                    m4.metric("Lingkar Perut", f"{res['lp']} cm")

                    st.divider()
                    if res["skor"] < 7:
                        st.info("💡 **Saran Tindakan:** Risiko Anda masih rendah. Pertahankan pola makan seimbang, batasi gula tambahan, dan olahraga minimal 150 menit per minggu.")
                    elif res["skor"] <= 14:
                        st.warning("⚠️ **Saran Tindakan:** Risiko Anda mulai meningkat/sedang. Disarankan mulai memperbaiki pola makan (prinsip 3J) dan melakukan cek **Gula Darah Sewaktu (GDS)** atau **Gula Darah Puasa (GDP)** secara berkala di Puskesmas atau klinik terdekat.")
                    else:
                        st.error("🚨 **Saran Tindakan Penting:** Skor Anda menunjukkan risiko tinggi/sangat tinggi. Segera konsultasikan ke dokter atau Puskesmas untuk pemeriksaan laboratorium (**Gula Darah Puasa / GD2PP / HbA1c**).")

                    catatan_tambahan = []
                    if "setiap hari" in str(res.get("minuman_manis", "")).lower() and "tidak" not in str(res.get("minuman_manis", "")).lower():
                        catatan_tambahan.append("Kurangi konsumsi makanan/minuman manis harian (maksimal 4 sendok makan gula/hari).")
                    if res.get("merokok") == "Ya":
                        catatan_tambahan.append("Kurangi atau hentikan paparan rokok karena nikotin dapat meningkatkan resistensi insulin.")
                    if "Kurang" in str(res.get("pola_tidur", "")):
                        catatan_tambahan.append("Upayakan tidur cukup 6–8 jam/hari karena kurang tidur mengganggu regulasi hormon insulin.")
                    if "Ya" in str(res.get("gejala_3p", "")) or "Ya" in str(res.get("keluhan_lain", "")):
                        catatan_tambahan.append("Anda melaporkan adanya keluhan fisik (3P / cepat lelah / kesemutan). Sangat dianjurkan segera cek gula darah di Puskesmas atau dokter.")

                    if catatan_tambahan:
                        st.markdown("**📌 Catatan Gaya Hidup & Gejala Tambahan:**")
                        for c_item in catatan_tambahan:
                            st.markdown(f"- {c_item}")

                    with st.expander("📘 Edukasi Singkat: Mengenal Diabetes & Pola Makan Sehat"):
                        st.markdown("""
                        **Apa itu Diabetes Melitus Tipe 2?**  
                        Diabetes Tipe 2 adalah kondisi ketika tubuh tidak memproduksi cukup insulin atau sel tubuh menjadi kurang sensitif terhadap insulin (*resistensi insulin*), sehingga kadar gula darah menumpuk di pembuluh darah. Gejala klasik yang sering muncul dikenal sebagai **3P**: sering haus (*polidipsia*), sering lapar (*polifagia*), dan sering buang air kecil terutama malam hari (*poliuria*).

                        **Cara Mengatur Pola Makan Sehat (Prinsip 3J):**
                        1. **Tepat Jadwal:** Makan teratur 3 kali makan utama dan 2 kali selingan sehat di jam yang konsisten agar gula darah tidak naik-turun drastis.
                        2. **Tepat Jumlah:** Gunakan konsep **Isi Piringku** — 1/2 piring sayur dan buah, 1/4 piring karbohidrat kompleks, dan 1/4 piring lauk berprotein.
                        3. **Tepat Jenis:** Pilih karbohidrat berserat tinggi (nasi merah, oat, ubi, jagung), batasi gula tambahan (maks. 4 sdm/hari), serta kurangi gorengan dan minuman manis kemasan.
                        """)

                    if res.get("rincian"):
                        with st.expander("📋 Lihat Rincian Poin per Faktor Risiko"):
                            for item in res["rincian"]:
                                c_f, c_v, c_p = st.columns([2, 2, 1])
                                c_f.write(f"**{item['faktor']}**")
                                c_v.write(item["nilai"])
                                c_p.write(f"`+{item['poin']} poin`")

                    act1, act2 = st.columns(2)
                    with act1:
                        st.download_button(
                            label="📥 Unduh Ringkasan Hasil (PDF)",
                            data=format_ringkasan_pdf(res),
                            file_name=f"glukocare_{res['kode']}.pdf",
                            mime="application/pdf",
                            use_container_width=True,
                        )
                    with act2:
                        if st.button("🔄 Mulai Skrining Baru", use_container_width=True):
                            st.session_state.hasil_terbaru = None
                            st.session_state.skrining_step = 1
                            st.rerun()

                    # --- Bagian Tambahan: Google Calendar, Kode Responden, Aksi Lanjutan & Peringatan ---
                    from datetime import timedelta
                    from urllib.parse import quote

                    tgl_2w = (datetime.now() + timedelta(days=14)).strftime("%Y%m%d")
                    tgl_6m = (datetime.now() + timedelta(days=180)).strftime("%Y%m%d")
                    cal_gula_url = (
                        "https://calendar.google.com/calendar/render?action=TEMPLATE"
                        f"&text={quote('Periksa Gula Darah / HbA1c (gluko.care)')}"
                        f"&dates={tgl_2w}/{tgl_2w}"
                        f"&details={quote('Pengingat pemeriksaan kadar gula darah puasa (GDP), GD2PP, atau HbA1c berdasarkan hasil skrining gluko.care.')}"
                    )
                    cal_ulang_url = (
                        "https://calendar.google.com/calendar/render?action=TEMPLATE"
                        f"&text={quote('Skrining Ulang Diabetes FINDRISC (gluko.care)')}"
                        f"&dates={tgl_6m}/{tgl_6m}"
                        f"&details={quote('Pengingat untuk melakukan skrining ulang risiko diabetes tipe 2 di gluko.care.')}"
                    )

                    st.write("")
                    with st.container(border=True):
                        st.markdown("🔔 **Pasang pengingat di Google Calendar**")
                        cal_c1, cal_c2 = st.columns(2)
                        with cal_c1:
                            st.link_button(
                                "Ingatkan periksa gula darah (2 minggu lagi)",
                                cal_gula_url,
                                use_container_width=True,
                            )
                        with cal_c2:
                            st.link_button(
                                "Ingatkan skrining ulang (6 bulan lagi)",
                                cal_ulang_url,
                                use_container_width=True,
                            )

                    st.markdown(f"""
                    <div style="border: 1.5px dashed #94a3b8; border-radius: 12px; padding: 16px 20px; background: #f8fafc; margin: 12px 0;">
                        <div style="font-size: 13px; color: #475569; margin-bottom: 4px;">🎫 Kode responden kamu</div>
                        <div style="font-size: 24px; font-weight: 800; color: #0f766e; letter-spacing: 0.5px;">{res['kode']}</div>
                        <div style="font-size: 12.5px; color: #64748b; margin-top: 4px;">
                            Simpan atau foto kode ini. Kode ini dipakai untuk melihat kembali hasil skriningmu di menu Riwayat.
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

                    nav_c1, nav_c2, nav_c3 = st.columns(3)
                    with nav_c1:
                        st.link_button(
                            "🏥 Cari Puskesmas terdekat",
                            "https://www.google.com/maps/search/puskesmas+terdekat/",
                            type="primary",
                            use_container_width=True,
                        )
                    with nav_c2:
                        if st.button("🥗 Tips pola makan", use_container_width=True):
                            pindah_halaman("Gizi")
                            st.rerun()
                    with nav_c3:
                        if st.button("Selesai ✓", type="primary", use_container_width=True):
                            st.session_state.hasil_terbaru = None
                            st.session_state.skrining_step = 1
                            pindah_halaman("Beranda")
                            st.rerun()

                    st.markdown("""
                    <div style="font-size: 12.5px; font-style: italic; color: #64748b; margin-top: 8px; margin-bottom: 12px;">
                        Hasil ini adalah skrining risiko berdasarkan jawabanmu, bukan diagnosis. Status diabetes hanya bisa dipastikan lewat pemeriksaan kadar gula darah (GDP/GD2PP/HbA1c) oleh tenaga kesehatan.
                    </div>
                    <div style="background: #fef2f2; border: 1px solid #fecaca; border-radius: 10px; padding: 14px 18px; text-align: center; color: #991b1b; font-size: 13px; line-height: 1.5;">
                        Jika kamu merasa lemas berat, pandangan kabur mendadak, sesak napas, atau penurunan kesadaran, segera ke IGD atau fasilitas kesehatan terdekat, atau hubungi <b><u>112</u></b> (gratis).
                    </div>
                    <div style="font-size: 12.5px; color: #64748b; margin-top: 10px;">Jawaban tersimpan ✓</div>
                    """, unsafe_allow_html=True)

                if st.session_state.scroll_to_result:
                    components.html(
                        """
                        <script>
                            setTimeout(() => {
                                const el = window.parent.document.getElementById('hasil-skrining');
                                if (el) {
                                    el.scrollIntoView({ behavior: 'smooth', block: 'start' });
                                }
                            }, 150);
                        </script>
                        """,
                        height=0,
                    )
                    st.session_state.scroll_to_result = False

    # ==========================================
    # TAB 3: CEK RIWAYAT (RESPONDEN)
    # ==========================================
    elif st.session_state.active_tab == "Riwayat":
        with st.container(border=True):
            st.markdown("## 🔎 Lacak Riwayat Skrining Anda")
            st.write("Masukkan **Kode Unik Responden** (contoh: `DBC-261206-A1B2C`) yang Anda peroleh setelah mengisi kuesioner.")

            c_in, c_btn = st.columns([3, 1])
            with c_in:
                kode_cari = st.text_input(
                    "Kode Unik Responden",
                    placeholder="DBC-XXXXXX-XXXXX",
                    label_visibility="collapsed",
                ).strip().upper()
            with c_btn:
                cari = st.button("Cari Data", type="primary", use_container_width=True)

            if cari:
                if kode_cari:
                    data = cari_skrining(kode_cari)
                    if data:
                        txt_col, bg_col, brd_col = warna_risiko(data["tingkat_risiko"])
                        st.success(f"Data skrining ditemukan · **{data.get('nama') or '-'}** (Tanggal: {data['waktu']})")
                        st.markdown(f"""
                        <div class="risk-banner" style="background:{bg_col}; border:1.5px solid {brd_col};">
                            <div style="font-size:22px; font-weight:800; color:{txt_col} !important;">
                                {data['tingkat_risiko']} · {data['skor']} / 26 poin
                            </div>
                            <div style="font-size:14px; color:{txt_col} !important; margin-top:4px;">
                                {data['peluang']}
                            </div>
                        </div>
                        """, unsafe_allow_html=True)

                        r1, r2, r3 = st.columns(3)
                        r1.metric("Usia / Gender", f"{data['usia']} th · {data['gender']}")
                        r2.metric("Indeks Massa Tubuh", f"{data['imt']} kg/m²")
                        r3.metric("Lingkar Perut", f"{data['lingkar_perut']} cm")

                        if data.get("rincian"):
                            with st.expander("📋 Rincian Poin per Faktor Risiko"):
                                for item in data["rincian"]:
                                    c_f, c_v, c_p = st.columns([2, 2, 1])
                                    c_f.write(f"**{item['faktor']}**")
                                    c_v.write(item["nilai"])
                                    c_p.write(f"`+{item['poin']} poin`")
                    else:
                        st.error("Kode responden tidak ditemukan dalam sistem. Periksa kembali huruf dan angka kode Anda.")
                else:
                    st.warning("Silakan ketikkan kode responden terlebih dahulu.")

    # ==========================================
    # TAB 4: DIREKTORI FASKES
    # ==========================================
    elif st.session_state.active_tab == "Faskes":
        st.markdown("""
        <div class="indigo-hero" style="padding:30px 36px;">
            <div style="margin:0 0 8px 0; font-size:26px; font-weight:800; color:#ffffff !important;">🏥 Direktori Layanan Pemeriksaan Gula Darah</div>
            <p style="margin:0; font-size:14.5px; opacity:0.92; color:#ffffff !important;">
                Layanan darurat medis nasional & Kota Makassar hubungi <b style="color:#ffffff !important;">112</b> (Bebas Pulsa 24 Jam).
            </p>
        </div>
        """, unsafe_allow_html=True)

        daftar_rs = [
            {"nama": "RS Universitas Hasanuddin", "jenis": "RS Pendidikan · IGD 24 Jam", "alamat": "Jl. Perintis Kemerdekaan Km. 10, Tamalanrea, Makassar", "telp": "(0411) 591331", "map": "https://maps.google.com/?q=RS+Universitas+Hasanuddin+Makassar"},
            {"nama": "RSUP Dr. Wahidin Sudirohusodo", "jenis": "RS Rujukan Utama · Poli Endokrin", "alamat": "Jl. Perintis Kemerdekaan Km. 11, Tamalanrea, Makassar", "telp": "(0411) 584677", "map": "https://maps.google.com/?q=RSUP+Dr+Wahidin+Sudirohusodo+Makassar"},
            {"nama": "RSUP Dr. Tadjuddin Chalid", "jenis": "RS Umum · Poli Penyakit Dalam", "alamat": "Jl. Paccerakkang No. 67, Daya, Biringkanaya, Makassar", "telp": "(0411) 512902", "map": "https://maps.google.com/?q=RSUP+Dr+Tadjuddin+Chalid+Makassar"},
            {"nama": "RSUD Daya Kota Makassar", "jenis": "RS Daerah · IGD 24 Jam", "alamat": "Jl. Perintis Kemerdekaan Km. 14, Daya, Makassar", "telp": "(0411) 513127", "map": "https://maps.google.com/?q=RSUD+Daya+Makassar"},
            {"nama": "RSUD Labuang Baji", "jenis": "RSUD Provinsi · Poli Penyakit Dalam", "alamat": "Jl. Dr. Ratulangi No. 81, Mamajang, Makassar", "telp": "(0411) 872120", "map": "https://maps.google.com/?q=RSUD+Labuang+Baji+Makassar"},
            {"nama": "RS Stella Maris Makassar", "jenis": "RS Swasta · Poli Penyakit Dalam & Lab", "alamat": "Jl. Somba Opu No. 273, Ujung Pandang, Makassar", "telp": "(0411) 854341", "map": "https://maps.google.com/?q=RS+Stella+Maris+Makassar"},
            {"nama": "RS Awal Bros Makassar", "jenis": "RS Swasta · Layanan Diabetes & Endokrin", "alamat": "Jl. Jend. Urip Sumoharjo No. 43, Panakkukang, Makassar", "telp": "(0411) 454567", "map": "https://maps.google.com/?q=RS+Awal+Bros+Makassar"},
            {"nama": "RS Hermina Makassar", "jenis": "RS Swasta · Poli Penyakit Dalam & Lab", "alamat": "Jl. Toddopuli Raya Timur No. 7, Manggala, Makassar", "telp": "(0411) 4091817", "map": "https://maps.google.com/?q=RS+Hermina+Makassar"},
            {"nama": "RS Siloam Makassar", "jenis": "RS Swasta · IGD 24 Jam & Lab Lengkap", "alamat": "Jl. Metro Tanjung Bunga Kav. 9, Tamalate, Makassar", "telp": "(0411) 3662900", "map": "https://maps.google.com/?q=Siloam+Hospitals+Makassar"},
            {"nama": "RS Islam Faisal Makassar", "jenis": "RS Swasta · Poli Penyakit Dalam", "alamat": "Jl. A. P. Pettarani, Rappocini, Makassar", "telp": "(0411) 871942", "map": "https://maps.google.com/?q=RS+Islam+Faisal+Makassar"},
        ]

        kata_kunci = st.text_input("🔍 Cari rumah sakit berdasarkan nama, layanan, atau alamat", placeholder="Contoh: Endokrin, Daya, Tamalanrea...").strip().lower()
        hasil_rs = [
            rs for rs in daftar_rs
            if not kata_kunci or kata_kunci in rs["nama"].lower() or kata_kunci in rs["jenis"].lower() or kata_kunci in rs["alamat"].lower()
        ]

        if not hasil_rs:
            st.info("Tidak ada fasilitas kesehatan yang cocok dengan kata kunci pencarian Anda.")
        else:
            col1, col2 = st.columns(2, gap="medium")
            for i, rs in enumerate(hasil_rs):
                with (col1 if i % 2 == 0 else col2):
                    st.markdown(f"""
                    <div class="feature-box" style="margin-bottom:16px;">
                        <span style="background:#eef2ff; color:#4338ca !important; padding:4px 10px; border-radius:999px; font-size:12px; font-weight:700;">{rs['jenis']}</span>
                        <h4 style="margin:10px 0 6px 0; font-size:18px;">{rs['nama']}</h4>
                        <p style="font-size:13.5px; color:#475569 !important; margin:0 0 6px 0;">📍 {rs['alamat']}</p>
                        <p style="font-size:13.5px; color:#2563eb !important; font-weight:700; margin:0 0 14px 0;">📞 {rs['telp']}</p>
                        <a href="{rs['map']}" target="_blank" style="display:inline-block; background:#f8fafc; border:1px solid #cbd5e1; padding:8px 16px; border-radius:10px; text-decoration:none; color:#0f172a !important; font-size:13px; font-weight:600;">
                            Buka Lokasi di Google Maps ↗
                        </a>
                    </div>
                    """, unsafe_allow_html=True)

    # ==========================================
    # TAB 5: PANDUAN GIZI
    # ==========================================
    elif st.session_state.active_tab == "Gizi":
        st.markdown("""
        <div class="indigo-hero" style="padding:30px 36px;">
            <div style="margin:0 0 8px 0; font-size:26px; font-weight:800; color:#ffffff !important;">🥗 Panduan Gizi & Mengenal Diabetes</div>
            <p style="margin:0; font-size:14.5px; opacity:0.92; color:#ffffff !important;">
                Pahami mekanisme Diabetes Melitus Tipe 2 dan langkah praktis mengatur pola makan sehat harian (Prinsip 3J).
            </p>
        </div>
        """, unsafe_allow_html=True)

        with st.container(border=True):
            st.markdown("### 📘 Mengenal Diabetes Melitus Tipe 2")
            st.markdown("""
            **Diabetes Melitus Tipe 2** terjadi saat tubuh mengalami **resistensi insulin**, sehingga glukosa (gula) sulit masuk ke dalam sel dan menumpuk dalam darah. Kondisi ini sering berkembang perlahan tanpa gejala awal yang jelas.

            - **Waspadai Gejala Klasik 3P:** Sering buang air kecil terutama malam hari (*poliuria*), mudah haus (*polidipsia*), dan mudah lapar (*polifagia*), disertai cepat lelah atau kesemutan.
            - **Prinsip Pola Makan Sehat 3J:** **Tepat Jadwal** (makan teratur), **Tepat Jumlah** (sesuai kebutuhan kalori / Isi Piringku), dan **Tepat Jenis** (pilih karbohidrat kompleks berserat tinggi, protein tanpa lemak jenuh, serta batasi gula tambahan).
            """)
        st.write("")

        g1, g2 = st.columns(2, gap="medium")
        with g1:
            st.markdown("""
            <div class="feature-box" style="margin-bottom:16px;">
                <div class="icon-circle">🌾</div>
                <h4>1. Beralih ke Karbohidrat Indeks Glikemik Rendah</h4>
                <ul style="font-size:14px; color:#475569 !important; line-height:1.6;">
                    <li>Kurangi porsi nasi putih berlebih; kombinasikan dengan nasi merah, oat, jagung, atau ubi rebus.</li>
                    <li>Serat memperlambat penyerapan glukosa sehingga gula darah tidak melonjak tajam setelah makan.</li>
                </ul>
            </div>
            <div class="feature-box">
                <div class="icon-circle">🧋</div>
                <h4>2. Batasi Gula Harian (Maksimal 4 Sendok Makan)</h4>
                <ul style="font-size:14px; color:#475569 !important; line-height:1.6;">
                    <li>Hindari kebiasaan konsumsi minuman manis kemasan, boba, dan kopi susu bergula tinggi.</li>
                    <li>Biasakan membaca label informasi nilai gizi pada kemasan makanan/minuman.</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)
        with g2:
            st.markdown("""
            <div class="feature-box" style="margin-bottom:16px;">
                <div class="icon-circle">🥦</div>
                <h4>3. Urutan Makan: Serat & Protein Dulu</h4>
                <ul style="font-size:14px; color:#475569 !important; line-height:1.6;">
                    <li>Mulai makan dengan sayuran hijau dan lauk berprotein (ikan, ayam tanpa kulit, telur, tempe) sebelum menyantap nasi.</li>
                    <li>Metode ini terbukti klinis menekan lonjakan gula darah pasca-makan hingga 30%.</li>
                </ul>
            </div>
            <div class="feature-box">
                <div class="icon-circle">🏃</div>
                <h4>4. Aktivitas Fisik 150 Menit per Minggu</h4>
                <ul style="font-size:14px; color:#475569 !important; line-height:1.6;">
                    <li>Jalan cepat selama 30 menit sehari (5 hari seminggu) membantu otot menyerap glukosa darah lebih efektif.</li>
                    <li>Hindari duduk terlalu lama; lakukan peregangan ringan setiap 1 jam bekerja/kuliah.</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)

    # ==========================================
    # TAB 6: REKAP DATA (PENGELOLA / ADMIN)
    # ==========================================
    elif st.session_state.active_tab == "Rekap":
        with st.container(border=True):
            st.markdown("## 📊 Rekapitulasi Data Responden (Pengelola)")
            st.caption("Halaman ini ditujukan bagi pengelola/peneliti untuk memantau seluruh hasil skrining yang masuk dan mengekspor data.")

            if not st.session_state.admin_unlocked:
                st.info("🔐 Masukkan **PIN Pengelola** untuk membuka rekap seluruh responden.")
                pin_col, btn_col = st.columns([3, 1])
                with pin_col:
                    pin_input = st.text_input("PIN Pengelola", type="password", placeholder="Masukkan PIN pengelola", label_visibility="collapsed")
                with btn_col:
                    if st.button("Buka Rekap", type="primary", use_container_width=True):
                        if pin_input == get_admin_pin():
                            st.session_state.admin_unlocked = True
                            st.rerun()
                        else:
                            st.error("PIN tidak sesuai.")
            else:
                top_l, top_r = st.columns([4, 1])
                with top_r:
                    if st.button("🔒 Kunci Halaman", use_container_width=True):
                        st.session_state.admin_unlocked = False
                        st.rerun()

                semua_data = ambil_semua_skrining()
                gs_cfg = get_gsheet_config()

                with st.expander("☁️ Koneksi Google Spreadsheet", expanded=False):
                    if gs_cfg:
                        st.success("✅ Terhubung ke Google Spreadsheet. Setiap skrining baru otomatis terkirim ke sheet `Rekap`.")
                        g_col1, g_col2 = st.columns(2)
                        with g_col1:
                            if st.button("🔄 Sinkronkan Semua Data ke Spreadsheet", use_container_width=True):
                                if not semua_data:
                                    st.info("Belum ada data untuk disinkronkan.")
                                else:
                                    try:
                                        jml = sinkron_semua_gsheet(semua_data, gs_cfg[0], gs_cfg[1])
                                        st.success(f"Sinkronisasi selesai! {jml} baris baru ditambahkan.")
                                    except Exception as err:
                                        st.error(f"Gagal sinkronisasi: {err}")
                        with g_col2:
                            if gs_cfg[1].startswith("http"):
                                st.link_button("↗️ Buka Google Spreadsheet", gs_cfg[1], use_container_width=True)
                    else:
                        st.info("Google Spreadsheet belum dihubungkan. Saat ini data tersimpan di SQLite lokal dan dapat diunduh sebagai Excel (`.xlsx`) atau CSV rapi di bawah.")
                        st.markdown("""
                        **Cara menghubungkan ke Google Spreadsheet (Streamlit Secrets):**
                        1. Buat *Service Account* di Google Cloud Console & aktifkan **Google Sheets API** + **Google Drive API**.
                        2. Bagikan (*Share*) Google Spreadsheet Anda ke email Service Account tersebut sebagai **Editor**.
                        3. Tambahkan ke `.streamlit/secrets.toml` (atau **App Settings → Secrets** di Streamlit Cloud):
                        ```toml
                        gsheet_url = "https://docs.google.com/spreadsheets/d/ID_SPREADSHEET_ANDA/edit"

                        [gcp_service_account]
                        type = "service_account"
                        project_id = "..."
                        private_key_id = "..."
                        private_key = "-----BEGIN PRIVATE KEY-----\\n...\\n-----END PRIVATE KEY-----\\n"
                        client_email = "...@....iam.gserviceaccount.com"
                        client_id = "..."
                        auth_uri = "https://accounts.google.com/o/oauth2/auth"
                        token_uri = "https://oauth2.googleapis.com/token"
                        ```
                        """)

                if not semua_data:
                    st.info("Belum ada responden yang mengisi formulir skrining.")
                else:
                    df = pd.DataFrame(semua_data)

                    total_resp = len(df)
                    rata_skor = round(df["skor"].mean(), 1)
                    rata_imt = round(df["imt"].mean(), 1)
                    risiko_tinggi = int(df["tingkat_risiko"].isin(["Risiko Tinggi", "Risiko Sangat Tinggi"]).sum())
                    persen_tinggi = round((risiko_tinggi / total_resp) * 100, 1)

                    k1, k2, k3, k4 = st.columns(4)
                    k1.metric("Total Responden", f"{total_resp}")
                    k2.metric("Rata-rata Skor", f"{rata_skor} / 26")
                    k3.metric("Risiko Tinggi/Sangat Tinggi", f"{risiko_tinggi} ({persen_tinggi}%)")
                    k4.metric("Rata-rata IMT", f"{rata_imt} kg/m²")

                    st.divider()
                    st.markdown("#### Distribusi Tingkat Risiko")
                    distribusi = df["tingkat_risiko"].value_counts()
                    st.bar_chart(distribusi)

                    st.divider()
                    st.markdown("#### Daftar Responden")
                    f_col1, f_col2 = st.columns(2)
                    with f_col1:
                        filter_risiko = st.multiselect(
                            "Filter Tingkat Risiko",
                            options=sorted(df["tingkat_risiko"].dropna().unique().tolist()),
                            default=[],
                        )
                    with f_col2:
                        filter_gender = st.multiselect(
                            "Filter Jenis Kelamin",
                            options=sorted(df["gender"].dropna().unique().tolist()),
                            default=[],
                        )

                    filtered_rows = [
                        row for row in semua_data
                        if (not filter_risiko or row.get("tingkat_risiko") in filter_risiko)
                        and (not filter_gender or row.get("gender") in filter_gender)
                    ]
                    df_rapi = pd.DataFrame(rapikan_baris_ekspor(filtered_rows))

                    st.dataframe(df_rapi, use_container_width=True, hide_index=True)

                    dl_col1, dl_col2 = st.columns(2)
                    with dl_col1:
                        st.download_button(
                            label="📥 Unduh Excel (.xlsx) · Rapi Otomatis",
                            data=buat_excel_rekap(filtered_rows),
                            file_name=f"rekap_glukocare_{datetime.now().strftime('%Y%m%d')}.xlsx",
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            use_container_width=True,
                        )
                    with dl_col2:
                        csv_bytes = df_rapi.to_csv(index=False, sep=";").encode("utf-8-sig")
                        st.download_button(
                            label="📄 Unduh CSV (Delimiter `;` untuk Excel)",
                            data=csv_bytes,
                            file_name=f"rekap_glukocare_{datetime.now().strftime('%Y%m%d')}.csv",
                            mime="text/csv",
                            use_container_width=True,
                        )

                    with st.expander("🗑️ Hapus Data Responden (Database Lokal)"):
                        opsi_hapus = [
                            f"{r['kode_unik']} · {r.get('nama', '-')} ({r.get('waktu', '-')})"
                            for r in filtered_rows
                        ]
                        pilihan_hapus = st.multiselect(
                            "Pilih data yang ingin dihapus:",
                            options=opsi_hapus,
                            placeholder="Pilih satu atau lebih kode responden...",
                        )
                        h_col1, h_col2 = st.columns(2)
                        with h_col1:
                            if st.button("🗑️ Hapus Data Terpilih", type="secondary", use_container_width=True, disabled=not pilihan_hapus):
                                kode_terpilih = [p.split(" · ")[0] for p in pilihan_hapus]
                                jml = hapus_skrining(kode_terpilih)
                                st.success(f"{jml} data berhasil dihapus.")
                                st.rerun()
                        with h_col2:
                            konfirmasi_semua = st.checkbox("Saya yakin ingin menghapus SEMUA data lokal")
                            if st.button("⚠️ Kosongkan Semua Data", type="primary", use_container_width=True, disabled=not konfirmasi_semua):
                                jml = hapus_semua_skrining()
                                st.success(f"Seluruh {jml} data lokal berhasil dikosongkan.")
                                st.rerun()
