"""app_tampilan.py - Antarmuka Streamlit DSS Klasterisasi Pola Nilai Akademik Siswa."""
from core_sistem import *
from datetime import datetime
from scipy.cluster.hierarchy import dendrogram
import streamlit as st
try:
    st.set_page_config(page_title="DSS Klasterisasi CBT SMAN 3 Bontang", layout="wide",
                       initial_sidebar_state="expanded")
except Exception:                      # sudah diatur di tempat lain
    pass
try:                                   # kunci tema terang; berlaku penuh setelah halaman dimuat ulang
    for _k, _v in (("theme.base", "light"), ("theme.primaryColor", "#1f4e5f"),
                   ("theme.backgroundColor", "#f7f5f0"), ("theme.secondaryBackgroundColor", "#efebe2"),
                   ("theme.textColor", "#1d2329")):
        st._config.set_option(_k, _v)
except Exception:
    pass
if not hasattr(st, 'html'):
    st.html = lambda content, **kw: st.markdown(str(content), unsafe_allow_html=True)

# ANTARMUKA: NAVIGASI SIDEBAR BERTAHAP SESUAI TAHAPAN CRISP-DM
# ============================================================
CSS_TEMA = """<style>
:root{--ink:#1d2329;--muted:#6a7077;--line:#e3ded2;--paper:#f7f5f0;--card:#ffffff;--accent:#1f4e5f;--accent-soft:#e3ecee;--ok:#4a7c59;--warn:#b0762c;--serif:Georgia,'Times New Roman',serif;}
.stApp{background:var(--paper);}
[data-testid="stHeader"]{background:transparent;}
#MainMenu,footer{visibility:hidden;}
.block-container{padding-top:2.2rem;padding-bottom:3rem;max-width:1180px;}
h1,h2,h3,h4{font-family:var(--serif);color:var(--ink);letter-spacing:-.01em;font-weight:600;}
[data-testid="stSidebar"]{background:#efebe2;border-right:1px solid var(--line);}
[data-testid="stSidebar"] .block-container{padding-top:1.4rem;}

.page-head{border-bottom:1px solid var(--line);padding-bottom:1rem;margin-bottom:1.5rem;}
.page-top{display:flex;justify-content:space-between;align-items:center;margin-bottom:.45rem;}
.page-step{font-size:.7rem;letter-spacing:.14em;text-transform:uppercase;color:var(--muted);}
.uat-badge{font-size:.7rem;border:1px solid var(--line);color:var(--muted);padding:2px 10px;border-radius:999px;background:#fff;font-weight:500;letter-spacing:.02em;margin-left:.6rem;}
.page-top .uat-badge{margin-left:0;}
.page-head h1{font-size:2.05rem;margin:.1rem 0 .45rem;padding:0;line-height:1.2;}
.page-head p{color:var(--muted);max-width:780px;font-size:.95rem;line-height:1.65;margin:0 0 1rem;}
.progress{display:flex;gap:3px;}
.progress span{flex:1;height:3px;background:#e0dbcf;border-radius:2px;}
.progress span.on{background:var(--accent);}

.section-header{margin:2.1rem 0 .8rem;padding-bottom:.45rem;border-bottom:1px solid var(--line);}
.section-title{font-family:var(--serif);font-size:1.2rem;font-weight:600;color:var(--ink);display:flex;align-items:center;}
.section-description{color:var(--muted);font-size:.88rem;margin-top:.2rem;line-height:1.55;}

.info-card,.aq-metric-card{background:var(--card);border:1px solid var(--line);border-radius:6px;padding:14px 16px;}
.info-card-label,.aq-metric-label{font-size:.68rem;letter-spacing:.12em;text-transform:uppercase;color:var(--muted);font-weight:600;}
.info-card-value,.aq-metric-val{font-family:var(--serif);font-size:1.75rem;color:var(--ink);line-height:1.25;margin:.2rem 0 .1rem;}
.info-card-description,.aq-metric-sub{font-size:.8rem;color:var(--muted);}
.aq-metric-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:.3rem 0 1.3rem;}

.explanation-box,.aq-info-box,.bu-desc-box{background:#fbfaf6;border:1px solid var(--line);border-left:3px solid var(--accent);border-radius:4px;padding:14px 18px;margin:.4rem 0 1.1rem;font-size:.9rem;color:#3b4148;line-height:1.7;}
.explanation-title{font-family:var(--serif);font-weight:600;font-size:1rem;margin-bottom:.35rem;color:var(--ink);}
.explanation-text{font-size:.9rem;color:#3b4148;line-height:1.7;}
.explanation-text code{background:#efebe2;padding:2px 7px;border-radius:3px;}
.chip{display:inline-block;border:1px solid var(--line);background:#fff;border-radius:999px;padding:4px 14px;font-size:.8rem;color:#3b4148;margin:0 0 1rem;}
.status-card{background:#fff;border:1px solid var(--line);border-radius:6px;padding:12px 16px;margin:.2rem 0 1.2rem;}
.status-title{font-weight:600;display:flex;align-items:center;gap:.55rem;color:var(--ink);}
.status-indicator{width:8px;height:8px;border-radius:50%;background:var(--ok);display:inline-block;}
.status-indicator.warn{background:var(--warn);}
.status-description{font-size:.85rem;color:var(--muted);margin-top:.25rem;}

.sb-brand{padding:.1rem 0 1rem;border-bottom:1px solid var(--line);margin-bottom:.9rem;}
.sb-title{font-family:var(--serif);font-size:1.2rem;font-weight:600;color:var(--ink);line-height:1.3;}
.sb-sub{font-size:.74rem;color:var(--muted);margin-top:.3rem;line-height:1.55;}
.sb-label{font-size:.66rem;letter-spacing:.16em;text-transform:uppercase;color:var(--muted);margin:.9rem 0 .4rem;font-weight:600;}
.sb-sep{height:1px;background:var(--line);margin:1rem 0 .3rem;}
.footer{border-top:1px solid var(--line);margin-top:3rem;padding-top:1rem;font-size:.74rem;color:var(--muted);text-align:center;letter-spacing:.02em;}

.klaster-row{display:flex;gap:.65rem;align-items:center;margin:.45rem 0;}
.klaster-dot{width:10px;height:10px;border-radius:50%;flex-shrink:0;}
.klaster-nama{font-size:.88rem;font-weight:600;color:var(--ink);}
.klaster-sub{font-size:.75rem;color:var(--muted);}

.bu-section-title{font-family:var(--serif);font-size:1.3rem;font-weight:600;color:var(--ink);margin:2rem 0 .5rem;padding-bottom:.4rem;border-bottom:1px solid var(--line);}
.masalah-card,.tujuan-card{display:flex;gap:16px;align-items:flex-start;padding:12px 2px;border-bottom:1px solid var(--line);}
.masalah-num,.tujuan-check{font-family:var(--serif);font-size:1.15rem;color:var(--accent);min-width:24px;font-weight:600;}
.masalah-text{font-size:.92rem;color:#3b4148;line-height:1.65;}
.tujuan-title{font-weight:600;color:var(--ink);margin-bottom:.15rem;}
.tujuan-desc{font-size:.88rem;color:#3b4148;line-height:1.6;}

[data-testid="stMetric"]{background:#fff;border:1px solid var(--line);border-radius:6px;padding:12px 16px;}
[data-testid="stMetricLabel"] p{font-size:.7rem;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);font-weight:600;}
[data-testid="stMetricValue"]{font-family:var(--serif);}
.stButton>button,.stDownloadButton>button{border-radius:4px;border:1px solid #cfc9bb;background:#fff;font-weight:500;color:var(--ink);}
.stButton>button:hover,.stDownloadButton>button:hover{border-color:var(--accent);color:var(--accent);}
button[kind="primary"],[data-testid="stBaseButton-primary"]{background:var(--accent)!important;color:#fff!important;border:1px solid var(--accent)!important;}
[data-testid="stSidebar"] .stButton>button{justify-content:flex-start;text-align:left;border:none;background:transparent;padding:.3rem .65rem;font-size:.88rem;box-shadow:none;}
[data-testid="stSidebar"] .stButton>button:hover{background:#e6e1d5;color:var(--ink);}
[data-testid="stSidebar"] button[kind="primary"],[data-testid="stSidebar"] [data-testid="stBaseButton-primary"]{background:var(--accent-soft)!important;color:var(--accent)!important;font-weight:600;border:none!important;}
[data-testid="stExpander"]{border:1px solid var(--line);border-radius:6px;background:#fff;}
[data-testid="stSidebar"] [data-testid="stExpander"]{background:transparent;border:1px solid var(--line);}
[data-testid="stDataFrame"]{border:1px solid var(--line);border-radius:6px;}
button[data-baseweb="tab"]{font-weight:500;}

/* ===== Paksa palet terang: tetap terbaca walau Streamlit memakai tema gelap ===== */
.stApp{color-scheme:light;color:var(--ink);}
[data-testid="stHeader"],[data-testid="stToolbar"]{background:transparent!important;}
[data-testid="stAppDeployButton"],[data-testid="stDeployButton"],.stDeployButton{display:none!important;}
[data-testid="stToolbar"] *,[data-testid="stMainMenu"] *,[data-testid="stSidebarCollapseButton"] *,[data-testid="stSidebarCollapsedControl"] *,[data-testid="collapsedControl"] *{color:var(--ink)!important;}
.stApp :is(p,span,li,label,small,summary,h1,h2,h3,h4,h5,h6,[data-testid="stWidgetLabel"]){color:var(--ink);}
.stApp [data-testid="stCaptionContainer"],.stApp [data-testid="stCaptionContainer"] *{color:var(--muted);}
.page-step,.uat-badge,.page-head p{color:var(--muted)!important;}
[data-testid="stMarkdownContainer"] a{color:var(--accent);}
[data-testid="stMarkdownContainer"] code{background:#efebe2!important;color:var(--ink)!important;}
[data-testid="stRadio"] label *,[data-testid="stCheckbox"] label *,[data-testid="stToggle"] label *{color:var(--ink)!important;}

[data-testid="stExpander"] summary{background:transparent!important;color:var(--ink)!important;}
[data-testid="stExpander"] summary *{color:var(--ink)!important;}
[data-testid="stExpander"] summary:hover{background:#f1eee6!important;}
[data-testid="stSidebar"] [data-testid="stExpander"] summary:hover{background:#e6e1d5!important;}
[data-testid="stExpander"] details[open]>summary{background:transparent!important;}
[data-testid="stExpanderDetails"]{background:transparent!important;color:var(--ink);}

.stApp [data-baseweb="input"],.stApp [data-baseweb="base-input"],.stApp [data-baseweb="textarea"],.stApp [data-baseweb="select"]>div{background:#fff!important;border-color:#cfc9bb!important;}
.stApp input,.stApp textarea{background:#fff!important;color:var(--ink)!important;-webkit-text-fill-color:var(--ink)!important;}
.stApp [data-baseweb="select"] *{color:var(--ink);}
[data-baseweb="popover"] ul,[data-baseweb="popover"] [role="listbox"],[data-baseweb="menu"]{background:#fff!important;}
[data-baseweb="popover"] li,[data-baseweb="popover"] li *{color:var(--ink)!important;}
[data-baseweb="popover"] li:hover{background:#f1eee6!important;}
[data-baseweb="tag"]{background:var(--accent-soft)!important;}
[data-baseweb="tag"] *{color:var(--accent)!important;}
[data-testid="stNumberInput"] button{background:#f1eee6!important;color:var(--ink)!important;}

[data-testid="stFileUploaderDropzone"]{background:#fff!important;border:1px dashed #cfc9bb!important;}
[data-testid="stFileUploaderDropzone"] *{color:var(--muted)!important;}
[data-testid="stFileUploaderDropzone"] button{background:#fff!important;color:var(--ink)!important;border:1px solid #cfc9bb!important;}
[data-testid="stAlert"],[data-testid="stNotification"]{background:#fbfaf6!important;border:1px solid var(--line)!important;border-radius:6px;}
[data-testid="stAlert"] *,[data-testid="stNotification"] *{color:var(--ink)!important;}

button[kind="secondary"],[data-testid="stBaseButton-secondary"]{background:#fff!important;color:var(--ink)!important;}
button[kind="secondary"] *,[data-testid="stBaseButton-secondary"] *{color:inherit!important;}
[data-testid="stSidebar"] button[kind="secondary"],[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"]{background:transparent!important;}
[data-testid="stSidebar"] button[kind="primary"] *,[data-testid="stSidebar"] [data-testid="stBaseButton-primary"] *{color:inherit!important;}
button[kind="primary"] *,[data-testid="stBaseButton-primary"] *{color:inherit!important;}

button[data-baseweb="tab"]{color:var(--muted)!important;}
button[data-baseweb="tab"][aria-selected="true"]{color:var(--accent)!important;}
[data-baseweb="tab-highlight"]{background:var(--accent)!important;}
[data-baseweb="tab-border"]{background:var(--line)!important;}
[data-testid="stMetric"] *{color:var(--ink);}
[data-testid="stMetricLabel"] *{color:var(--muted)!important;}
</style>"""
st.html(CSS_TEMA)

plt.rcParams.update({
    "figure.facecolor": "#f7f5f0", "axes.facecolor": "#f7f5f0", "savefig.facecolor": "#f7f5f0",
    "axes.edgecolor": "#c9c4b8", "axes.labelcolor": "#3b4148", "axes.titleweight": "semibold",
    "axes.titlesize": 11, "axes.labelsize": 9.5, "xtick.color": "#5b6066", "ytick.color": "#5b6066",
    "text.color": "#22262b", "grid.color": "#d9d4c7", "legend.fontsize": 8.5,
})

SUMBER_UPLOAD = "Upload Data Baru (Excel/CSV)"
SUMBER_DB = "Data Utama (Database XAMPP)"

# Navigasi mengikuti 6 fase CRISP-DM.
# Tiap fase: (nama fase, keterangan singkat, [(halaman, keterangan), ...])
FASE = [
    ("Business Understanding", "Problem, goals, approach",
     [("Background & Objectives", "System context")]),
    ("Data Understanding", "Data acquisition & exploration",
     [("Data Acquisition", "UAT 1.1 - 1.2"),
      ("Data Exploration", "UAT 1.3")]),
    ("Data Preparation", "Missing values, feature engineering & scaling",
     [("Handling Missing Value", "UAT 1.4a"),
      ("Feature Engineering", "UAT 1.4b"),
      ("Normalization & PCA", "UAT 1.4")]),
    ("Modeling", "Independent clustering comparison",
     [("Clustering Model", "UAT 1.5")]),
    ("Evaluation", "Evaluation & consistency check",
     [("Model Evaluation", "UAT 1.6"),
      ("Replication per Class", "UAT 1.7")]),
    ("Deployment", "Results & export",
     [("Results & Export", "UAT 2.1 - 2.5")]),
]
HALAMAN = [(h, c) for _, _, hal in FASE for h, c in hal]       # urutan datar = urutan fase
NAMA = [h[0] for h in HALAMAN]
CAPTION = {n: c for n, c in HALAMAN}
NAMA_FASE = [f[0] for f in FASE]
CAPTION_FASE = {f[0]: f[1] for f in FASE}
FASE_DARI = {h: (i + 1, f[0]) for i, f in enumerate(FASE) for h, _ in f[2]}   # halaman -> (no fase, nama fase)
NAMA_AKUISISI = "Data Acquisition"
WARNA_KLASTER = ["#1f4e5f", "#b0762c", "#5b7f4f", "#8b3a46", "#5d5b8d", "#7a7f86", "#a28b3c", "#3d7d83"]


@st.cache_data(ttl=60, show_spinner=False)
def muat_db():
    return muat_dari_mysql()


@st.cache_data(show_spinner=False)
def akuisisi_upload(data: bytes, nama: str, semester: tuple = SEMESTER_BAWAAN):
    try:
        return akuisisi_file(data, nama, semester), None
    except Exception as e:
        return None, str(e)


@st.cache_data(show_spinner=False)
def pca_saja(df, fitur):
    return hitung_pca(df, fitur)


@st.cache_data(show_spinner=False)
def analisis(df, fitur, label, k, ruang="penuh", ambang=AMBANG_Z):
    return jalankan_analisis(df, fitur, label, k, ruang, ambang)


@st.cache_data(show_spinner=False)
def evaluasi_k(df, fitur, ruang="penuh"):
    return evaluasi_rentang_k(df, fitur, ruang=ruang)


def param_model():
    """Pengaturan yang dipakai lintas halaman: (ruang analisis, ambang skor-z deskripsi mapel relatif tinggi/rendah)."""
    return ("penuh", float(st.session_state.get("P_ambang", AMBANG_Z)))


# ---------------- komponen tampilan ----------------
def kartu(label, value, description=""):
    st.html(f"""
        <div class="info-card">
            <div class="info-card-label">{label}</div>
            <div class="info-card-value">{value}</div>
            <div class="info-card-description">{description}</div>
        </div>""")


def halaman_aktif():
    """Halaman yang sedang dibuka. Disimpan di session_state DAN di URL (?page=...) supaya tetap bertahan
    walau sesi Streamlit ter-reset (mis. saat unggah file)."""
    nilai = st.session_state.get("page_aktif")
    if nilai in NAMA:
        return nilai
    try:
        dari_url = st.query_params.get("page")
    except Exception:
        dari_url = None
    nilai = dari_url if dari_url in NAMA else NAMA[0]
    st.session_state["page_aktif"] = nilai
    return nilai


def kepala(n, judul, uat, deskripsi):
    """Kepala halaman. Parameter n dipertahankan agar pemanggilan lama tetap jalan; posisi dihitung dari halaman aktif."""
    idx = NAMA.index(halaman_aktif())
    no_fase, nama_fase = FASE_DARI[NAMA[idx]]
    seg = "".join(f'<span class="{"on" if i <= idx else ""}"></span>' for i in range(len(NAMA)))
    st.html(f"""
        <div class="page-head">
            <div class="page-top"><span class="page-step">CRISP-DM · Phase {no_fase} of {len(FASE)} · {nama_fase}</span>
                <span class="uat-badge">{uat}</span></div>
            <h1>{judul}</h1>
            <p>{deskripsi}</p>
            <div class="progress">{seg}</div>
        </div>""")


def bagian(judul, deskripsi="", badge=""):
    b = f'<span class="uat-badge">{badge}</span>' if badge else ""
    st.html(f"""<div class="section-header"><div class="section-title">{judul}{b}</div>
        <div class="section-description">{deskripsi}</div></div>""")


def panduan_pengguna(tujuan, komponen, cara_baca, batasan=None):
    """Penjelasan kontekstual yang dapat dibuka operator saat menggunakan halaman."""
    with st.expander("Panduan penggunaan dan cara membaca", expanded=False):
        st.markdown(f"**Tujuan halaman**\n\n{tujuan}")
        st.markdown(f"**Komponen yang ditampilkan**\n\n{komponen}")
        st.markdown(f"**Cara membaca hasil**\n\n{cara_baca}")
        if batasan:
            st.info(batasan)


def ke_excel(**sheets) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        for nama, d in sheets.items():
            d.to_excel(w, index=False, sheet_name=nama[:31])
    return buf.getvalue()


def buat_radar_chart(ax, categories, values_list, labels, colors):
    """Radar/spider chart untuk profil klaster."""
    N = len(categories)
    angles = np.linspace(0, 2 * np.pi, N, endpoint=False).tolist()
    angles += angles[:1]
    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(categories, size=8, color='#334155')
    ax.set_ylim(0, 100)
    ax.set_yticks([60, 70, 80, 90])
    ax.set_yticklabels(['60', '70', '80', '90'], size=7, color='#94a3b8')
    ax.grid(color='#e2e8f0', linestyle='--', alpha=0.7)
    ax.spines['polar'].set_visible(False)
    for vals, lbl, clr in zip(values_list, labels, colors):
        v = list(vals) + [vals[0]]
        ax.plot(angles, v, color=clr, linewidth=2)
        ax.fill(angles, v, color=clr, alpha=0.12)
        ax.plot(angles[0], v[0], 'o', color=clr, markersize=4)


def simpan_ke_mysql(df, fitur, ganti=True) -> int:
    """UAT-1.2: simpan data bersih (Nilai Akhir desimal) ke tabel MySQL nilai_kelas_10."""
    import mysql.connector

    tabel = os.getenv("DB_TABLE", "nilai_kelas_10")
    conn = mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"), user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""), database=os.getenv("DB_NAME", "db_cbt_sman3"))
    try:
        cur = conn.cursor()
        if ganti:
            cur.execute(f"DROP TABLE IF EXISTS `{tabel}`")
        defs = ", ".join(f"`{k}` DECIMAL(5,2) NOT NULL" for k in fitur)
        cur.execute(f"CREATE TABLE IF NOT EXISTS `{tabel}` (id INT AUTO_INCREMENT PRIMARY KEY, "
                    f"nisn VARCHAR(20) NULL, nama_siswa VARCHAR(150) NOT NULL, kelas VARCHAR(30) NULL, {defs})")
        kolom = ["nisn", "nama_siswa", "kelas"] + list(fitur)
        sql = (f"INSERT INTO `{tabel}` (" + ", ".join(f"`{c}`" for c in kolom) + ") VALUES ("
               + ", ".join(["%s"] * len(kolom)) + ")")
        data = []
        for _, r in df.iterrows():
            nisn = r["nisn"] if "nisn" in df.columns and isinstance(r["nisn"], str) else None
            kelas = str(r["kelas"]) if "kelas" in df.columns and pd.notna(r["kelas"]) else None
            data.append([nisn, r["nama_siswa"], kelas] + [float(r[k]) for k in fitur])
        cur.executemany(sql, data)
        conn.commit()
        cur.execute(f"SELECT COUNT(*) FROM `{tabel}`")
        return int(cur.fetchone()[0])
    finally:
        conn.close()


def ke_halaman(nama):
    st.session_state["page_aktif"] = nama
    try:
        st.query_params["page"] = nama          # simpan di URL agar tidak hilang bila sesi ter-reset
    except Exception:
        pass


def hapus_dataset():
    for kunci in ("akui_upload", "akui_asli", "nama_upload", "db_tersimpan", "kelas_filter", "_akui_penuh"):
        st.session_state.pop(kunci, None)


# ---------------- data aktif (lintas halaman) ----------------
def akui_penuh():
    """Dataset lengkap sesuai sumber data terpilih, sebelum Filter Kelas. Kembali (akui, nama, dari_db, pesan_error)."""
    if sumber_data == SUMBER_DB:
        df_db, err = muat_db()
        if err:
            return None, "", True, err
        try:
            return akuisisi_dataframe(df_db, "database"), "Database Internal (tabel nilai_kelas_10)", True, None
        except Exception as e:
            return None, "", True, str(e)
    akui = st.session_state.get("akui_asli") or st.session_state.get("akui_upload")
    return akui, st.session_state.get("nama_upload", ""), False, None


def daftar_kelas(akui) -> list:
    if akui is None or "kelas" not in akui.df.columns:
        return []
    return sorted(akui.df["kelas"].dropna().astype(str).unique().tolist())


def dataset_aktif():
    """Dataset yang dipakai analisis = dataset lengkap setelah Filter Kelas di sidebar (bila ada).
    Dataset lengkap disimpan di session_state['_akui_penuh'] untuk halaman Replication per Class."""
    akui, nama, dari_db, err = akui_penuh()
    st.session_state["_akui_penuh"] = akui
    opts = daftar_kelas(akui)
    pilih = [k for k in (st.session_state.get("kelas_filter") or []) if k in opts]
    if akui is not None and len(opts) > 1 and pilih and set(pilih) != set(opts):
        df_f = akui.df[akui.df["kelas"].astype(str).isin(pilih)].reset_index(drop=True)
        akui = AkuisisiResult(df_f, akui.fitur, akui.label, akui.mode, akui.laporan,
                              akui.peringatan, akui.meta, akui.tabel)
    return akui, nama, dari_db, err


METODE_LABEL = {
    "rata-rata": "Isi dengan rata-rata mata pelajaran (bawaan)",
    "median": "Isi dengan median mata pelajaran",
    "hapus": "Hapus siswa yang memiliki nilai kosong",
}


def metode_kosong() -> str:
    return st.session_state.get("P_kosong", "rata-rata")


def terapkan_penanganan(akui):
    """Salinan dataset dengan nilai kosong ditangani sesuai pilihan di Handling Missing Value."""
    df2, info = tangani_nilai_kosong(akui.df, akui.fitur, metode_kosong())
    meta = dict(akui.meta)
    meta["penanganan"] = info
    meta["baris_akhir"] = len(df2)
    return AkuisisiResult(df2, akui.fitur, akui.label, akui.mode, akui.laporan, akui.peringatan, meta, akui.tabel)


def butuh_data(catatan_kelas: bool = True, mentah: bool = False):
    """Halaman setelah Akuisisi hanya jalan bila dataset sudah ada.
    mentah=True mengembalikan data apa adanya (nilai kosong masih ada), dipakai Data Exploration dan Handling Missing Value.
    Halaman lain otomatis memakai data yang nilai kosongnya sudah ditangani."""
    akui, nama, dari_db, err = dataset_aktif()
    if akui is None:
        st.html("""<div class="explanation-box"><div class="explanation-title">Dataset belum tersedia</div>
            <div class="explanation-text">Tahap ini membutuhkan data. Selesaikan <b>Data Acquisition</b> pada fase Data Understanding terlebih dahulu.</div></div>""")
        if err:
            st.error(f"Data tidak dapat dimuat: {err}")
        st.button("Go to Data Acquisition", on_click=ke_halaman, args=(NAMA_AKUISISI,))
        st.stop()
    if not akui.meta.get("lengkap", False):
        st.error(f"Hanya {len(akui.fitur)} dari {JUMLAH_MAPEL} mata pelajaran wajib yang terdeteksi. Analisis penelitian "
                 f"memerlukan {JUMLAH_MAPEL} mata pelajaran. Perbaiki file atau gunakan koreksi pemetaan kolom pada Data Acquisition.")
        izin = st.checkbox("Lanjutkan tetap (hanya percobaan, bukan hasil final)", key="izinkan_tidak_lengkap")
        if not izin:
            st.button("Go to Data Acquisition", on_click=ke_halaman, args=(NAMA_AKUISISI,), key="kembali_akuisisi")
            st.stop()
        st.warning("Mode percobaan: data tidak lengkap, hasil tidak boleh dipakai sebagai hasil final.")
    teks_kosong = ""
    if not mentah:
        akui = terapkan_penanganan(akui)
        _inf = akui.meta["penanganan"]
        if _inf["sel_kosong"]:
            teks_kosong = f" &nbsp;·&nbsp; {_inf['sel_kosong']} nilai kosong ditangani ({_inf['metode']})"
    kls = daftar_kelas(akui)
    teks_kelas = (f" &nbsp;·&nbsp; Kelas: {', '.join(kls)}") if kls else ""
    st.html(f'<div class="chip">Dataset aktif: <b>{nama}</b> &nbsp;·&nbsp; {len(akui.df):,} siswa &nbsp;·&nbsp; '
            f'{len(akui.fitur)} variabel nilai{teks_kelas}{teks_kosong}</div>')
    if catatan_kelas and len(kls) > 1:
        st.info(f"Data aktif memuat {len(kls)} kelas sekaligus. Untuk analisis utama penelitian, pilih satu kelas "
                "(mis. XII A) pada Filter Kelas di sidebar. Halaman Replication per Class tetap memakai semua kelas.")
    return akui, nama, dari_db


def tombol_lanjut(idx=None):
    """Tombol ke halaman berikutnya (urutan CRISP-DM). Parameter idx diabaikan; posisi dihitung dari halaman aktif."""
    i = NAMA.index(halaman_aktif())
    if i + 1 < len(NAMA):
        nxt = NAMA[i + 1]
        st.markdown("<br>", unsafe_allow_html=True)
        st.button(f"Continue to {nxt}  ({FASE_DARI[nxt][1]})", on_click=ke_halaman, args=(nxt,), key=f"lanjut_{i}")


# ============================================================
# SIDEBAR
# ============================================================
halaman = halaman_aktif()
try:                                              # cerminkan halaman aktif ke URL
    if st.query_params.get("page") != halaman:
        st.query_params["page"] = halaman
except Exception:
    pass
_fase_aktif = FASE_DARI[halaman][1]

with st.sidebar:
    st.html("""
        <div class="sb-brand">
            <div class="sb-title">DSS Klasterisasi Pola Nilai</div>
            <div class="sb-sub">SMAN 3 Bontang<br>Alur kerja CRISP-DM</div>
        </div>
        <div class="sb-label">Tahapan CRISP-DM</div>""")
    # Setiap fase = satu dropdown; isinya daftar halaman pada fase tersebut.
    for _no, (_fase, _ket, _hal) in enumerate(FASE, start=1):
        _aktif = (_fase == _fase_aktif)
        with st.expander(f"**{_no}. {_fase}**" if _aktif else f"{_no}. {_fase}", expanded=_aktif):
            st.caption(_ket)
            for _nama, _cap in _hal:
                st.button(_nama, key=f"nav_{_nama}", help=_cap, use_container_width=True,
                          type="primary" if _nama == halaman else "secondary",
                          on_click=ke_halaman, args=(_nama,))
    st.html('<div class="sb-sep"></div><div class="sb-label">Sumber Data</div>')
    sumber_data = st.selectbox("Sumber Data Uji:", [SUMBER_UPLOAD, SUMBER_DB], key="sumber_data")

    # Filter kelas: muncul bila data (upload maupun database) memuat lebih dari satu kelas.
    # Data lengkap tidak diubah; filter diterapkan di dataset_aktif().
    _kelas_opts = daftar_kelas(akui_penuh()[0])
    if len(_kelas_opts) > 1:
        _sekarang = [k for k in (st.session_state.get("kelas_filter") or []) if k in _kelas_opts]
        st.session_state["kelas_filter"] = _sekarang or list(_kelas_opts)
        st.html('<div class="sb-sep"></div><div class="sb-label">Filter Kelas</div>')
        _pilih = st.multiselect("Tampilkan kelas:", _kelas_opts, key="kelas_filter")
        if _pilih and set(_pilih) != set(_kelas_opts):
            st.caption(f"Filter aktif: {', '.join(_pilih)}")
    else:
        st.session_state.pop("kelas_filter", None)


# ============================================================
# HALAMAN 1: AKUISISI DATA (UAT 1.1 - 1.2)  -- belum ada klaster/Silhouette
# ============================================================
def grafik_rata_rata(df, fitur, label):
    """Bar chart rata-rata nilai per mata pelajaran (nilai kosong tidak ikut dihitung)."""
    rata = df[fitur].mean().rename(index=label).sort_values(ascending=False)
    fig, ax = plt.subplots(figsize=(11, max(5.5, len(rata) * 0.42)), constrained_layout=True)
    batang = ax.barh(rata.index.astype(str), rata.values, color="#1f4e5f", height=0.66)
    ax.bar_label(batang, fmt="%.1f", padding=5, fontsize=9, color="#334155")
    ax.set_xlim(0, 105)
    ax.set_xlabel("Rata-rata nilai", labelpad=9)
    ax.set_ylabel("Mata pelajaran", labelpad=10)
    ax.invert_yaxis()
    ax.tick_params(axis="y", labelsize=9, pad=7)
    ax.tick_params(axis="x", labelsize=9)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.grid(axis="x", linestyle="--", alpha=0.25)
    ax.set_axisbelow(True)
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)


def ringkasan_kosong_ui(df, fitur, label):
    """Ringkasan nilai kosong: kartu angka, tabel per mata pelajaran, dan daftar siswa terdampak."""
    total = len(df) * len(fitur)
    kosong = int(df[fitur].isna().sum().sum())
    sis = siswa_kosong(df, fitur, label)
    c1, c2, c3 = st.columns(3)
    c1.metric("Nilai kosong", f"{kosong:,}")
    c2.metric("Persentase dari seluruh nilai", f"{(kosong / total * 100 if total else 0):.2f}%")
    c3.metric("Siswa terdampak", f"{len(sis):,}")
    if kosong == 0:
        st.success("Tidak ada nilai kosong pada 15 mata pelajaran.")
        return
    tab = ringkas_kosong(df, fitur, label)
    st.markdown("**Nilai kosong per mata pelajaran**")
    st.dataframe(tab[tab["Jumlah Kosong"] > 0].sort_values("Jumlah Kosong", ascending=False),
                 use_container_width=True, hide_index=True)
    st.markdown("**Siswa yang memiliki nilai kosong**")
    st.dataframe(sis, use_container_width=True, hide_index=True)


def halaman_akuisisi():
    kepala(2, "Data Acquisition", "UAT 1.1 - 1.2",
           "Mengambil data nilai rapor dari file Excel/CSV atau database, membersihkannya, dan memastikan 15 mata pelajaran wajib terbaca.")

    st.html("""
    <div class="aq-info-box">
        <b>Sumber Data:</b> File Excel/CSV nilai rapor dari Guru BK atau tabel MySQL XAMPP.<br/>
        Sistem mencari baris header secara otomatis, mengenali NISN, nama siswa, dan 15 mata pelajaran wajib,
        lalu membersihkan format data (desimal, baris rekap, duplikat). Nilai kosong tidak diubah di tahap ini; ditampilkan di Data Exploration dan ditangani di Data Preparation.
        <b>Pengelompokan belum dilakukan pada tahap ini.</b> Setelah akuisisi, lanjutkan ke <b>Data Exploration</b> (masih fase Data Understanding); normalisasi dan reduksi dimensi dilakukan pada fase Data Preparation.
    </div>""")

    panduan_pengguna(
        "Memasukkan data nilai rapor dari file Excel/CSV atau database, membersihkannya, dan memastikan 15 mata pelajaran wajib terbaca sebelum analisis.",
        "Pilihan sumber data di sidebar, unggah satu file atau beberapa file sekaligus (satu file per kelas, otomatis digabung), semester yang dianalisis (selalu Semester 1 dan 2), preview data, ringkasan jumlah siswa dan mata pelajaran, laporan pembersihan, serta opsi simpan ke database.",
        "Status Validasi Sukses berarti 15 mata pelajaran terbaca. Bila kurang dari 15, status menjadi Validasi Belum Lengkap dan tahap berikutnya terkunci, kecuali Anda sengaja memilih mode percobaan. Bila beberapa file diunggah sekaligus, kelas dibaca dari nama file (nilai_XII_A.xlsx menjadi XII A), hanya mata pelajaran yang ada di semua file yang dipakai, dan NISN kembar antarfile dibuang. Periksa tabel ringkasan per file.",
        "Tahap ini hanya memastikan data terbaca dan dibersihkan, pengelompokan belum dilakukan. Nilai kosong tidak diisi atau dihapus di tahap ini, hanya dicatat pada laporan; cara penanganannya dipilih pada Handling Missing Value. Tab Rata-rata Nilai menunjukkan rata-rata tiap mata pelajaran dari data yang terbaca. Data yang lolos validasi belum otomatis valid secara akademik."
    )
    akui, nama_ds, dari_db = None, "", False
    if sumber_data == SUMBER_UPLOAD:
        sem_t = tuple(SEMESTER_BAWAAN)          # selalu Semester 1 dan 2, dirata-rata per mata pelajaran
        st.caption("Semester yang dianalisis: Semester 1 dan 2, dirata-rata per mata pelajaran.")
        berkas_list = st.file_uploader(
            "Upload file Excel/CSV dari Guru BK (satu file, atau beberapa file sekaligus untuk digabung, satu file per kelas):",
            type=["xlsx", "xls", "csv"],
            accept_multiple_files=True,
            key="uploader_file"
        )
        if berkas_list is None:
            berkas_list = []
        elif not isinstance(berkas_list, list):
            berkas_list = [berkas_list] if berkas_list else []

        if berkas_list:
            st.caption(f"{len(berkas_list)} file dipilih: {', '.join(b.name for b in berkas_list)}")
            try:
                if len(berkas_list) == 1:
                    hasil_auto, galat = akuisisi_upload(berkas_list[0].getvalue(), berkas_list[0].name, sem_t)
                    if galat:
                        st.error(f"Data tidak dapat dibaca: {galat}")
                        hasil_auto = None
                else:
                    hasil_auto = akuisisi_banyak_file(
                        [b.getvalue() for b in berkas_list],
                        [b.name for b in berkas_list],
                        sem_t
                    )
                    galat = None
            except Exception as e:
                st.error(f"Gagal membaca file: {e}")
                hasil_auto, galat = None, str(e)

            if hasil_auto is not None:
                final = hasil_auto
                hilang = [kk for kk in MAPEL if kk not in hasil_auto.fitur]
                if hilang and hasil_auto.mode == "mapel" and len(berkas_list) == 1:
                    with st.expander("Koreksi pemetaan kolom (opsional)", expanded=False):
                        st.caption("Pilih kolom di bawah hanya jika ada mata pelajaran yang seharusnya ikut dihitung.")
                        tambahan = {}
                        for kk in hilang:
                            pilih = st.multiselect(MAPEL[kk][0], options=list(hasil_auto.tabel.columns),
                                                   key=f"man_{kk}_{berkas_list[0].name}")
                            if pilih:
                                tambahan[kk] = pilih
                        if tambahan:
                            try:
                                info = {a: b for a, b in hasil_auto.meta.items() if a in ("sheet", "baris_header")}
                                final = proses_tabel(hasil_auto.tabel, f"file:{berkas_list[0].name}", tambahan=tambahan, semester=sem_t)
                                final.meta.update(info)
                            except Exception as e:
                                st.error(f"Koreksi manual gagal: {e}")
                nama_ds = (f"{len(berkas_list)} File Upload: "
                           + ", ".join(b.name for b in berkas_list[:3])
                           + (f" +{len(berkas_list)-3} lainnya" if len(berkas_list) > 3 else ""))
                st.session_state["akui_upload"] = final
                st.session_state["akui_asli"] = final
                st.session_state["nama_upload"] = nama_ds
        akui, nama_ds = st.session_state.get("akui_upload"), st.session_state.get("nama_upload", "")
        if not berkas_list and akui is not None:
            st.info(f"Dataset aktif dari sesi ini: {nama_ds}. Unggah file baru untuk menggantinya.")
            st.button("Hapus dataset aktif", on_click=hapus_dataset, key="hapus_ds")
    else:
        akui, nama_ds, dari_db, err = dataset_aktif()
        if err:
            st.error("Gagal terhubung ke database XAMPP. Pastikan MySQL aktif dan database db_cbt_sman3 tersedia, "
                     "atau pilih sumber Upload Data Baru (Excel/CSV).")
            with st.expander("Detail error"):
                st.code(err)
        else:
            st.info("Sumber data: tabel nilai_kelas_10 pada database XAMPP (data yang sudah tersimpan).")

    if akui is None:
        st.html("""
        <div class="aq-info-box">
            <b>Menunggu data</b> &mdash; Unggah file Excel atau CSV nilai rapor,
            atau hubungkan ke database XAMPP. Tidak perlu mengubah format file.
        </div>""")
        # Tabel variabel (info awal)
        st.markdown("#### Variabel yang akan dianalisis (15 mata pelajaran wajib)")
        var_data = [(nama, kode, "Wajib", "Rata-rata nilai semester 1 dan 2")
                    for kode, (nama, _) in MAPEL.items()]
        df_v = pd.DataFrame(var_data, columns=["Mata Pelajaran","Kode Kolom","Status","Pengolahan"])
        st.dataframe(df_v, use_container_width=True, hide_index=True,
            column_config={
                "Kode Kolom": st.column_config.TextColumn(width="small"),
            })
        st.caption("Sistem mendeteksi kolom ini secara otomatis dari nama kolom file Excel yang diunggah.")
        return

    # ── 4 Metric cards bergaya kating ────────────────────────
    total_s  = len(akui.df)
    total_v  = len(akui.fitur)
    total_w  = len(akui.peringatan)
    baris_aw = akui.meta.get('baris_awal', '-')
    st.html(f"""
    <div class="aq-metric-grid">
        <div class="aq-metric-card green">
            <div class="aq-metric-val">{total_s:,}</div>
            <div class="aq-metric-label">Total Siswa</div>
            <div class="aq-metric-sub">Data valid siap proses</div>
        </div>
        <div class="aq-metric-card blue">
            <div class="aq-metric-val">{total_v}</div>
            <div class="aq-metric-label">Variabel Nilai</div>
            <div class="aq-metric-sub">Mata pelajaran terdeteksi</div>
        </div>
        <div class="aq-metric-card orange">
            <div class="aq-metric-val">{total_w}</div>
            <div class="aq-metric-label">Catatan Pembersihan</div>
            <div class="aq-metric-sub">Anomali format ditangani</div>
        </div>
        <div class="aq-metric-card purple">
            <div class="aq-metric-val">{baris_aw}</div>
            <div class="aq-metric-label">Baris pada File</div>
            <div class="aq-metric-sub">Sebelum pembersihan</div>
        </div>
    </div>""")

    # Status validasi
    ind_cls = 'warn' if akui.peringatan else ''
    lengkap = bool(akui.meta.get("lengkap", False))
    ind_cls = "warn" if (akui.peringatan or not lengkap) else ""
    judul_status = "Validasi Sukses" if lengkap else f"Validasi Belum Lengkap ({total_v} dari {JUMLAH_MAPEL} mata pelajaran)"
    st.html(f"""<div class="status-card"><div class="status-title">
        <span class="status-indicator {ind_cls}"></span> {judul_status}</div>
        <div class="status-description">{nama_ds} &nbsp;|&nbsp; {total_s:,} siswa &nbsp;|&nbsp;
        Mode akuisisi: <b>{akui.mode}</b></div></div>""")
    if not lengkap:
        st.error(f"Hanya {total_v} dari {JUMLAH_MAPEL} mata pelajaran wajib yang terdeteksi. Tahap berikutnya terkunci "
                 "sampai data lengkap. Periksa nama kolom, atau pakai koreksi pemetaan kolom di atas.")
    per_file = akui.meta.get("per_file")
    if per_file:
        st.markdown("**Ringkasan per file**")
        st.dataframe(pd.DataFrame(per_file), use_container_width=True, hide_index=True)

    # ── Tabs konten ──────────────────────────────────────────
    tab_file, tab_rata, tab_kolom, tab_simpan = st.tabs([
        "Isi File Mentah", "Rata-rata Nilai", "Info Kolom & Variabel", "Simpan ke MySQL (UAT 1.2)"
    ])

    with tab_rata:
        st.markdown("**Rata-rata nilai tiap mata pelajaran**")
        st.caption("Dihitung dari data yang terbaca. Nilai kosong tidak ikut dihitung. Rata-rata dan sebaran lebih lengkap ada di Data Exploration.")
        grafik_rata_rata(akui.df, akui.fitur, akui.label)
        _rt = akui.df[akui.fitur].agg(["mean", "min", "max"]).T.round(2)
        _rt.index = [akui.label.get(f, f) for f in _rt.index]
        _rt.columns = ["Rata-rata", "Nilai terendah", "Nilai tertinggi"]
        st.dataframe(_rt, use_container_width=True)

    with tab_file:
        st.markdown(f"**Laporan akuisisi & pembersihan data** &nbsp; `UAT 1.1`", unsafe_allow_html=True)
        st.caption(f"Sheet: {akui.meta.get('sheet', '-')} | baris header terdeteksi: "
                   f"{akui.meta.get('baris_header', '-')} | "
                   f"baris awal {akui.meta['baris_awal']} -> baris valid {akui.meta['baris_akhir']}")
        st.dataframe(pd.DataFrame(akui.laporan), use_container_width=True, hide_index=True)
        for p in akui.peringatan:
            st.warning(p)
        if not akui.peringatan:
            st.success("Tidak ada anomali format. Data langsung dipakai tanpa modifikasi tambahan.")

    with tab_kolom:
        st.markdown("**Variabel nilai yang terdeteksi sistem**")
        var_data2 = [(nama, kode, "Wajib", "Rata-rata semester 1 dan 2")
                     for kode, (nama, _) in MAPEL.items()]
        df_v2 = pd.DataFrame(var_data2, columns=["Mata Pelajaran","Kode Kolom","Status","Pengolahan"])
        st.dataframe(df_v2, use_container_width=True, hide_index=True,
            column_config={
                "Kode Kolom": st.column_config.TextColumn(width="small"),
            })
        fitur_aktif = set(akui.fitur)
        semua = set(MAPEL.keys())
        hilang = semua - fitur_aktif
        if hilang:
            st.warning("Mata pelajaran tidak terdeteksi: " + ", ".join(MAPEL[h][0] for h in sorted(hilang, key=list(MAPEL).index))
                       + ". Periksa nama kolom di file Excel.")
        else:
            st.success("Semua 15 mata pelajaran wajib berhasil terdeteksi dari file.")

    with tab_simpan:
        st.markdown("**Penyimpanan ke MySQL** &nbsp; `UAT 1.2`", unsafe_allow_html=True)
        st.caption("Menyimpan Nilai Akhir (rata-rata Semester 1 dan 2) yang sudah bersih ke tabel nilai_kelas_10.")
        if dari_db:
            st.info("Data sudah berasal dari tabel nilai_kelas_10; tidak ada yang perlu disimpan.")
        elif akui.mode != "mapel":
            st.warning("Penyimpanan ke MySQL hanya tersedia bila nama mata pelajaran terdeteksi.")
        else:
            st.caption("Nilai kosong disimpan setelah ditangani sesuai pilihan di Handling Missing Value (bawaan: isi rata-rata). "
                       "Tabel dibuat ulang dengan kolom nisn, nama_siswa, kelas, dan 15 nilai. Bila 'Ganti isi tabel lama' dimatikan, "
                       "baris baru ditambahkan di bawah data lama, sehingga data bisa dobel.")
            ganti = st.checkbox("Ganti isi tabel lama (data sebelumnya di tabel dihapus)", value=True)
            if st.button("Simpan data bersih ke MySQL (UAT 1.2)"):
                try:
                    n_db = simpan_ke_mysql(terapkan_penanganan(akui).df, [f for f in akui.fitur if f in MAPEL], ganti)
                    st.session_state["db_tersimpan"] = nama_ds
                    st.success(f"Tersimpan. Tabel nilai_kelas_10 kini berisi {n_db} baris.")
                except Exception as e:
                    st.error(f"Gagal menyimpan ke MySQL: {e}")

    if lengkap:
        tombol_lanjut(1)

# ============================================================
# HALAMAN 2: EKSPLORASI DATA (UAT 1.3)
# ============================================================
def halaman_eksplorasi():
    kepala(3, "Data Exploration", "UAT 1.3",
           "Pemeriksaan data secara visual: nilai akhir tiap mata pelajaran, ringkasan statistik, dan nilai yang kosong.")
    panduan_pengguna(
        "Memahami karakteristik data dan menemukan masalah (termasuk nilai kosong) sebelum persiapan data dan klasterisasi.",
        "Tabel nilai siswa (15 baris pertama), rata-rata tiap mata pelajaran, ringkasan nilai kosong, boxplot per kelas (hanya bila data memuat lebih dari satu kelas), dan ringkasan statistik deskriptif (jumlah, rata-rata, simpangan baku, minimum, maksimum).",
        "Rata-rata menunjukkan pusat nilai dan simpangan baku menunjukkan sebaran. Perhatikan rentang nilai tiap mata pelajaran: bila nilai antarsiswa hanya berbeda beberapa poin, pemisahan klaster nanti cenderung lemah. Titik di luar whisker boxplot perlu diperiksa, bukan otomatis dihapus. Bagian Nilai Kosong hanya menampilkan temuan; cara penanganannya dipilih pada Data Preparation (Handling Missing Value).",
        "Nilai ekstrem yang merupakan nilai asli siswa tetap dipertahankan. Koreksi hanya dilakukan bila ditemukan kesalahan input atau format. Halaman ini menampilkan semua kelas yang ada pada dataset aktif."
    )
    akui, _, _ = butuh_data(catatan_kelas=False, mentah=True)
    df_aktif, fitur, label = akui.df, akui.fitur, akui.label

    bagian("Data nilai siswa", "Menampilkan baris pertama dari data yang sudah dibersihkan formatnya. Sel kosong menandakan nilai yang tidak terisi.")
    ident = [c for c in ("nisn", "nama_siswa") if c in df_aktif.columns]
    st.dataframe(df_aktif[ident + fitur].rename(columns=label).head(15), use_container_width=True, hide_index=True)
    st.caption(f"Menampilkan {min(15, len(df_aktif))} dari {len(df_aktif):,} siswa.")

    bagian("Rata-rata Nilai per Mata Pelajaran", "Gambaran awal kekuatan tiap mata pelajaran pada seluruh siswa.")
    grafik_rata_rata(df_aktif, fitur, label)

    bagian("Nilai Kosong", "Sel nilai yang tidak terisi pada data. Bagian ini hanya menampilkan temuan.")
    ringkasan_kosong_ui(df_aktif, fitur, label)
    st.caption(f"Cara penanganan saat ini: {METODE_LABEL[metode_kosong()]}. Pilihan hapus atau isi nilai ada di Data Preparation.")
    st.button("Buka Handling Missing Value", on_click=ke_halaman, args=("Handling Missing Value",), key="ke_missing")

    # --- Box plot per kelas (jika ada kolom kelas) ---
    if "kelas" in df_aktif.columns:
        bagian("Distribusi Nilai per Kelas",
               "Box plot untuk melihat sebaran dan outlier setiap mata pelajaran antar kelas.")
        mapel_tab = [label.get(f, f) for f in fitur]
        tab_objs = st.tabs(mapel_tab)
        kelas_unik = sorted(df_aktif["kelas"].dropna().unique())
        pal = WARNA_KLASTER
        for tab_obj, fk in zip(tab_objs, fitur):
            with tab_obj:
                fig, ax = plt.subplots(figsize=(max(6, len(kelas_unik) * 1.2), 3.6))
                data_bp = [df_aktif[df_aktif["kelas"] == kls][fk].dropna().values
                           for kls in kelas_unik]
                bp = ax.boxplot(data_bp, patch_artist=True, widths=0.55,
                                medianprops=dict(color='#0f172a', linewidth=2))
                for patch, clr in zip(bp['boxes'], pal[:len(kelas_unik)]):
                    patch.set_facecolor(clr)
                    patch.set_alpha(0.6)
                ax.set_xticks(range(1, len(kelas_unik) + 1))
                ax.set_xticklabels(kelas_unik, fontsize=9)
                ax.set_ylabel("Nilai"); ax.set_ylim(0, 100)
                ax.grid(axis='y', linestyle='--', alpha=0.25)
                ax.spines[["top", "right"]].set_visible(False)
                st.pyplot(fig, use_container_width=True)
                plt.close(fig)

    with st.expander("Ringkasan statistik nilai"):
        st.dataframe(df_aktif[fitur].rename(columns=label).describe().T, use_container_width=True)
        if "kelas" in df_aktif.columns:
            st.markdown("**Rata-rata per Kelas:**")
            st.dataframe(
                df_aktif.groupby("kelas")[fitur].mean().round(2).rename(columns=label),
                use_container_width=True
            )
    tombol_lanjut(2)


# ============================================================
# HALAMAN: HANDLING MISSING VALUE (UAT 1.4a)
# ============================================================
def halaman_missing():
    kepala(4, "Handling Missing Value", "UAT 1.4a",
           "Memeriksa nilai kosong dan anomali pada data nilai, lalu menanganinya sebelum pemodelan.")
    panduan_pengguna(
        "Memastikan tidak ada nilai kosong atau anomali yang masuk ke pemodelan, dan menjelaskan cara penanganannya.",
        "Ringkasan nilai kosong dan anomali, pilihan cara penanganan (isi rata-rata, isi median, atau hapus siswa), dan hasil penanganan.",
        "Nilai kosong adalah sel nilai yang tidak terisi pada file. Anomali adalah nilai di luar rentang 0 sampai 100 atau bukan angka; keduanya diperlakukan sebagai nilai kosong. Cara penanganan yang dipilih di sini dipakai oleh semua halaman berikutnya.",
        "Mengisi dengan rata-rata menjaga jumlah siswa, tetapi nilai pengganti mengikuti rata-rata kelompok sehingga bisa meredam perbedaan. Nilai pengganti dihitung dari data yang sedang aktif (mengikuti Filter Kelas). Menghapus siswa mengurangi jumlah data. Siswa dengan lebih dari separuh nilai kosong sudah dibuang saat akuisisi karena terlalu sedikit informasi."
    )
    akui, _, _ = butuh_data(catatan_kelas=False, mentah=True)
    df, fitur, label = akui.df, akui.fitur, akui.label
    meta = akui.meta

    bagian("Langkah 1: Deteksi nilai kosong dan anomali", "Pemeriksaan pada data hasil akuisisi.")
    ringkasan_kosong_ui(df, fitur, label)
    st.markdown("**Anomali yang ditemukan saat akuisisi**")
    st.dataframe(pd.DataFrame([
        ("Nilai di luar rentang 0 sampai 100", int(meta.get("anomali_rentang", 0)),
         "Dianggap kosong, lalu ditangani seperti nilai kosong lain."),
        ("Nilai mata pelajaran yang hanya punya sebagian semester", int(meta.get("semester_parsial", 0)),
         "Rata-rata dihitung dari semester yang tersedia."),
        ("Baris dibuang karena nilai kosong berlebihan (lebih dari 50%)", int(meta.get("baris_hampir_kosong_dibuang", 0)),
         "Dibuang saat akuisisi karena informasinya terlalu sedikit untuk diisi."),
    ], columns=["Jenis temuan", "Jumlah", "Penanganan"]), use_container_width=True, hide_index=True)

    bagian("Langkah 2: Pilih cara penanganan", "Pilihan berlaku untuk seluruh tahap berikutnya.")
    opsi = list(METODE_LABEL)
    pilih = st.radio("Cara penanganan nilai kosong", opsi, index=opsi.index(metode_kosong()),
                     format_func=lambda x: METODE_LABEL[x], key="kosong_radio")
    st.session_state["P_kosong"] = pilih
    st.info({
        "rata-rata": "Nilai kosong diganti dengan rata-rata mata pelajaran itu pada data aktif. Siswa tetap dipakai karena nilai lain miliknya masih informatif.",
        "median": "Nilai kosong diganti dengan median mata pelajaran itu. Median lebih tahan terhadap nilai ekstrem dibanding rata-rata.",
        "hapus": "Siswa yang memiliki nilai kosong dibuang dari analisis. Jumlah data berkurang.",
    }[pilih])

    df2, info = tangani_nilai_kosong(df, fitur, pilih)
    bagian("Langkah 3: Hasil penanganan")
    m1, m2, m3 = st.columns(3)
    m1.metric("Siswa sebelum", f"{len(df):,}")
    m2.metric("Siswa sesudah", f"{len(df2):,}")
    m3.metric("Nilai kosong tersisa", f"{int(df2[fitur].isna().sum().sum()):,}")
    if info["sel_kosong"] == 0:
        st.success("Tidak ada nilai yang perlu ditangani. Data langsung dipakai.")
    elif pilih == "hapus":
        st.warning(f"{info['baris_dihapus']} siswa dihapus karena memiliki nilai kosong.")
    else:
        st.markdown("**Nilai pengganti per mata pelajaran**")
        pg = pd.DataFrame([(label.get(f, f), v, int(df[f].isna().sum())) for f, v in info["pengisi"].items()],
                          columns=["Mata Pelajaran", "Nilai pengganti", "Jumlah nilai diisi"])
        st.dataframe(pg, use_container_width=True, hide_index=True)
        m = df[fitur].isna()
        contoh = []
        for i in m.index[m.any(axis=1)][:30]:
            for f in fitur:
                if m.at[i, f]:
                    contoh.append((df.at[i, "nama_siswa"] if "nama_siswa" in df.columns else f"Siswa {i + 1}",
                                   label.get(f, f), "kosong", info["pengisi"].get(f)))
        st.markdown("**Contoh sebelum dan sesudah (maksimal 30 baris)**")
        st.dataframe(pd.DataFrame(contoh, columns=["Siswa", "Mata Pelajaran", "Sebelum", "Sesudah"]),
                     use_container_width=True, hide_index=True)
    if len(df2) < 4:
        st.error("Data tersisa kurang dari 4 siswa, klasterisasi tidak dapat dijalankan. Pilih cara penanganan lain.")
    tombol_lanjut()


# ============================================================
# HALAMAN: FEATURE ENGINEERING (UAT 1.4b)
# ============================================================
def halaman_fitur():
    kepala(4, "Feature Engineering", "UAT 1.4b",
           "Mengubah data mentah (nilai per semester) menjadi variabel input yang relevan untuk pemodelan.")
    panduan_pengguna(
        "Menunjukkan bagaimana kolom mentah pada file diubah menjadi 15 variabel input yang dipakai K-Means++ dan Hierarchical Ward.",
        "Tabel pemetaan kolom mentah ke variabel input, daftar kolom yang tidak dipakai, contoh satu siswa dari nilai mentah ke rata-rata, dan data variabel input yang siap dipakai.",
        "Setiap variabel input adalah nilai akhir satu mata pelajaran wajib, yaitu rata-rata nilai Semester 1 dan 2. NISN, nama, dan kelas hanya penanda siswa dan tidak ikut dihitung.",
        "Mata pelajaran pilihan, muatan lokal, serta kolom ringkasan (total, rata-rata, peringkat) dikeluarkan karena tidak dimiliki semua siswa atau merupakan turunan dari nilai lain. Contoh per siswa hanya tersedia bila data berasal dari satu file dengan kolom NISN."
    )
    akui, _, _ = butuh_data(catatan_kelas=False)
    df, fitur, label = akui.df, akui.fitur, akui.label

    bagian("Langkah 1: Dari kolom mentah ke variabel input", "Mata pelajaran wajib dipetakan dari kolom file lalu dirata-ratakan antar semester.")
    n_mentah = len(akui.tabel.columns) if getattr(akui, "tabel", None) is not None else None
    c1, c2 = st.columns(2)
    c1.metric("Kolom pada file mentah", f"{n_mentah}" if n_mentah is not None else "-")
    c2.metric("Variabel input", f"{len(fitur)}")
    st.dataframe(pd.DataFrame(akui.laporan), use_container_width=True, hide_index=True)
    lepas = kolom_tidak_dipakai(akui)
    if lepas:
        with st.expander(f"Kolom yang tidak dipakai sebagai variabel input ({len(lepas)})"):
            st.write(", ".join(lepas))
            st.caption("Berisi mata pelajaran pilihan, muatan lokal, atau kolom ringkasan seperti total, rata-rata, dan peringkat.")

    bagian("Langkah 2: Contoh satu siswa", "Nilai mentah per semester menjadi satu nilai variabel input.")
    nama_s = df["nama_siswa"].astype(str).tolist() if "nama_siswa" in df.columns else [f"Siswa {i + 1}" for i in range(len(df))]
    s = st.selectbox("Pilih siswa", range(len(df)), format_func=lambda i: nama_s[i], key="fe_siswa")
    nisn = df.at[s, "nisn"] if "nisn" in df.columns else None
    contoh = contoh_feature_engineering(akui, nisn)
    if contoh is None:
        st.info("Contoh per siswa tidak tersedia untuk sumber data ini (mis. database atau gabungan beberapa file).")
    else:
        st.dataframe(contoh, use_container_width=True, hide_index=True)
        st.caption("Nilai mentah ditulis per kolom sumber, dipisah tanda |. Variabel input adalah rata-rata nilai yang tersedia.")

    bagian("Langkah 3: Variabel input yang siap dipakai", "Data ini (setelah nilai kosong ditangani) menjadi masukan pemodelan.")
    ident = [c for c in ("nisn", "nama_siswa", "kelas") if c in df.columns]
    st.dataframe(df[ident + fitur].rename(columns=label).head(10), use_container_width=True, hide_index=True)
    st.caption(f"Menampilkan {min(10, len(df))} dari {len(df):,} siswa.")
    rendah, tinggi = float(df[fitur].min().min()), float(df[fitur].max().max())
    if rendah >= 0 and tinggi <= 100:
        st.success(f"Semua variabel input berada pada rentang {rendah:g} sampai {tinggi:g}, masih dalam skala nilai 0 sampai 100.")
    else:
        st.warning(f"Ada nilai di luar skala 0 sampai 100 ({rendah:g} sampai {tinggi:g}). Periksa data.")
    tombol_lanjut()


# ============================================================
# HALAMAN 3: REDUKSI DIMENSI PCA (UAT 1.4)  -- belum ada klaster
# ============================================================
def halaman_pca():
    kepala(4, "Normalization & Dimensionality Reduction (PCA)", "UAT 1.4",
           "Nilai dinormalisasi (MinMaxScaler) lalu direduksi menjadi 2 dimensi menggunakan PCA. "
           "Pengelompokan belum dilakukan pada tahap ini.")
    panduan_pengguna(
        "Menyamakan skala 15 mata pelajaran dan melihat sebaran siswa dalam dua dimensi.",
        "Contoh nilai sebelum dan sesudah Min-Max Scaling, tabel komponen PCA, persentase variasi PC1 dan PC2, serta grafik sebaran siswa pada dua dimensi tanpa warna klaster.",
        "Min-Max Scaling mengubah tiap mata pelajaran ke rentang 0 sampai 1 dengan rumus (X - Xmin) / (Xmax - Xmin). Nilai 0 berarti nilai terendah pada mata pelajaran itu, bukan data hilang. Baca persentase PC1 dan PC2, lalu jumlahkan untuk mengetahui variasi yang terlihat pada grafik.",
        "PCA hanya untuk visualisasi. Pengelompokan utama memakai seluruh 15 fitur ternormalisasi, dan PCA tidak dipakai sebagai ruang pengelompokan. Min-Max sensitif terhadap nilai ekstrem."
    )
    akui, _, _ = butuh_data()
    df_aktif, fitur, label = akui.df, akui.fitur, akui.label
    if len(fitur) < 2:
        st.error("Minimal 2 variabel nilai diperlukan untuk PCA.")
        st.stop()
    scaled, pca, data_pca = pca_saja(df_aktif, fitur)

    # --- Penjelasan MinMaxScaler ---
    bagian("Langkah 1: Normalisasi Data (MinMaxScaler)",
           "Mengubah skala seluruh nilai ke rentang [0,1] sebelum diproses lebih lanjut.")
    st.html("""
    <div class="explanation-box">
        <div class="explanation-title">Mengapa MinMaxScaler Digunakan?</div>
        <div class="explanation-text">
            Semua nilai berada pada skala yang sama (0-100), tetapi rentang dan sebaran tiap mata pelajaran berbeda.
            <b>MinMaxScaler</b> mentransformasi setiap nilai ke rentang [0, 1]
            menggunakan rumus:<br/><br/>
            <code style="background:#f1f5f9;padding:4px 8px;border-radius:4px;font-family:monospace">
            X_scaled = (X - X_min) / (X_max - X_min)
            </code><br/><br/>
            <b>Alasan penggunaannya:</b>
            <ul style="margin:6px 0 0 16px">
                <li><b>K-Means++</b> menghitung kemiripan siswa dengan jarak Euclidean ke centroid (meminimalkan jumlah kuadrat jarak).</li>
                <li><b>Hierarchical Ward</b> juga berbasis jarak Euclidean: Ward menggabungkan dua klaster yang paling kecil menambah jumlah kuadrat jarak di dalam klaster.</li>
                <li>Karena kedua algoritma berbasis jarak yang sama, mata pelajaran dengan rentang nilai lebih lebar akan lebih menentukan hasil. Dengan normalisasi, setiap mata pelajaran berada pada rentang 0-1 sehingga bobotnya setara untuk kedua algoritma.</li>
                <li>PCA berbasis variansi, sehingga tanpa normalisasi komponen utamanya akan didominasi mata pelajaran yang sebarannya besar.</li>
                <li>Catatan: Min-Max sensitif terhadap nilai ekstrem dan meregangkan mata pelajaran yang rentang nilainya sempit.</li>
            </ul>
        </div>
    </div>
    """)

    # Tampilkan sebelum & sesudah normalisasi
    with st.expander("Lihat contoh data sebelum & sesudah normalisasi (MinMaxScaler)", expanded=False):
        col_raw, col_scaled = st.columns(2)
        with col_raw:
            st.write("**Sebelum dinormalisasi (Nilai Asli):**")
            st.dataframe(
                df_aktif[fitur].rename(columns=label).head(10).round(2),
                use_container_width=True
            )
        with col_scaled:
            st.write("**Sesudah MinMaxScaler [0-1]:**")
            st.dataframe(
                pd.DataFrame(scaled, columns=[label[f] for f in fitur]).head(10).round(4),
                use_container_width=True
            )

    # --- Penjelasan PCA ---
    bagian("Langkah 2: Reduksi Dimensi (PCA)",
           "Mengompresi 15 variabel nilai menjadi 2 dimensi utama (Principal Component), terutama untuk visualisasi.")
    st.html("""
    <div class="explanation-box">
        <div class="explanation-title">Mengapa PCA Digunakan?</div>
        <div class="explanation-text">
            <b>PCA (Principal Component Analysis)</b> adalah teknik reduksi dimensi yang:
            <ul style="margin:6px 0 0 16px">
                <li>Mengubah 15 variabel nilai wajib semester 1 dan 2 menjadi <b>2 komponen utama</b> (Dimensi 1 & 2).</li>
                <li>Setiap komponen menangkap arah variansi terbesar dalam data.</li>
                <li><b>Tujuan 1 — Visualisasi:</b> 15 dimensi tidak dapat digambar langsung; PCA memungkinkan scatter plot 2D dan membaca arti tiap sumbu lewat loading.</li>
                <li><b>Tujuan 2 — Hanya visualisasi:</b> pengelompokan tetap dilakukan pada seluruh 15 fitur ternormalisasi. PCA 2D tidak dipakai sebagai ruang pengelompokan karena membuang sebagian informasi.</li>
                <li><b>Syarat:</b> Data harus dinormalisasi terlebih dahulu (MinMaxScaler) agar PCA tidak bias ke variabel berskala besar.</li>
            </ul>
        </div>
    </div>
    """)

    bagian("Variansi yang dijelaskan", "Seberapa banyak informasi nilai yang dipertahankan oleh 2 dimensi PCA.")
    vr = pca.explained_variance_ratio_
    a, b, c = st.columns(3)
    a.metric("Variansi Dimensi 1", f"{vr[0] * 100:.2f}%")
    b.metric("Variansi Dimensi 2", f"{vr[1] * 100:.2f}%")
    c.metric("Total Variansi", f"{vr.sum() * 100:.2f}%")
    st.caption(f"Dua dimensi hanya mempertahankan {vr.sum() * 100:.1f}% informasi, sehingga sekitar {100 - vr.sum() * 100:.1f}% tidak tergambar pada plot. "
               "Karena itu pengelompokan tidak dilakukan pada dua dimensi ini.")

    with st.expander("Lihat komponen utama PCA (loadings) & contoh data", expanded=False):
        st.caption("Setiap baris = satu komponen PCA. Nilai besar (positif/negatif) = kontribusi besar dari mata pelajaran tsb.")
        comp_df = pd.DataFrame(
            pca.components_,
            columns=[label.get(f, f) for f in fitur],
            index=[f"Komponen {i+1}" for i in range(pca.n_components_)]
        ).round(4)
        st.dataframe(comp_df, use_container_width=True)
        st.caption("Contoh 10 siswa setelah direduksi ke 2 dimensi:")
        st.dataframe(
            pd.DataFrame(data_pca, columns=["Dimensi 1", "Dimensi 2"]).head(10).round(4),
            use_container_width=True
        )

    with st.expander("Contoh perhitungan satu siswa (dari nilai ternormalisasi sampai koordinat PCA)", expanded=False):
        st.caption("Koordinat PCA = jumlah dari (nilai ternormalisasi - rata-rata mata pelajaran) x loading, untuk seluruh mata pelajaran.")
        if "nama_siswa" in df_aktif.columns:
            _nama = df_aktif["nama_siswa"].astype(str).tolist()
        else:
            _nama = [f"Siswa {i + 1}" for i in range(len(df_aktif))]
        _s = st.selectbox("Pilih siswa", range(len(df_aktif)), format_func=lambda i: _nama[i], key="pca_contoh_siswa")
        _dim = st.radio("Dimensi", ["Dimensi 1", "Dimensi 2"], horizontal=True, key="pca_contoh_dim")
        _j = 0 if _dim == "Dimensi 1" else 1
        _sel = scaled[_s] - pca.mean_
        _tab = pd.DataFrame({
            "Mata pelajaran": [label.get(f, f) for f in fitur],
            "Nilai ternormalisasi": scaled[_s],
            "Rata-rata mapel": pca.mean_,
            "Selisih": _sel,
            f"Loading {_dim}": pca.components_[_j],
            "Selisih x loading": _sel * pca.components_[_j],
        })
        st.dataframe(_tab.round(4), use_container_width=True, hide_index=True)
        m1, m2 = st.columns(2)
        m1.metric("Jumlah (Selisih x loading)", f"{_tab['Selisih x loading'].sum():.4f}")
        m2.metric(f"{_dim} pada tabel dan grafik", f"{data_pca[_s, _j]:.4f}")

    bagian("Sebaran Siswa pada Dua Dimensi PCA", "Setiap titik adalah satu siswa. Belum ada pewarnaan klaster.")
    fig, ax = plt.subplots(figsize=(10, 4.8))
    ax.scatter(data_pca[:, 0], data_pca[:, 1], s=50, alpha=0.75, color="#1f4e5f", edgecolors="white", linewidths=0.5)
    ax.set_xlabel("Dimensi 1 (Komponen Utama 1)"); ax.set_ylabel("Dimensi 2 (Komponen Utama 2)")
    ax.grid(linestyle="--", alpha=0.22); ax.spines[["top", "right"]].set_visible(False)
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)
    tombol_lanjut(3)


# ============================================================
# HALAMAN 4: PEMODELAN & EVALUASI (UAT 1.5 - 1.6)  -- klaster pertama kali muncul di sini
# ============================================================
def halaman_pemodelan():
    kepala(5, "Clustering Model", "UAT 1.5",
           "K-Means++ dan Hierarchical Clustering (Ward) dijalankan secara independen. K ditentukan dengan evaluasi metrik dan dendrogram.")
    panduan_pengguna(
        "Menentukan jumlah klaster (K), lalu menjalankan K-Means++ dan Hierarchical Ward secara terpisah pada data dan K yang sama.",
        "Dendrogram Ward, grafik Silhouette, DBI, dan CH untuk kedua algoritma pada K=2 sampai 8, grafik elbow dan lompatan dendrogram, tabel metrik per K (termasuk ukuran klaster terkecil) dan tabel suara indikator, kartu konfigurasi, visualisasi klaster pada PCA 2D, serta profil masing-masing algoritma.",
        "Saran K berasal dari suara delapan indikator (elbow, Silhouette, DBI, CH, dan lompatan dendrogram). Garis putus-putus pada dendrogram dan grafik menandai K yang sedang dipakai. K yang dipilih di sini dipakai oleh Model Evaluation, Replication per Class, dan Results & Export.",
        "K=2 adalah batas bawah rentang yang diuji, jadi tidak otomatis bukti adanya dua kelompok alami, dan indikatornya tidak sepenuhnya independen. Nomor klaster K-Means++ dan Ward tidak boleh dianggap sama hanya karena angkanya sama. PCA 2D hanya proyeksi."
    )
    akui, _, _ = butuh_data()
    df_aktif, fitur, label = akui.df, akui.fitur, akui.label
    if len(df_aktif) < 4 or len(fitur) < 2:
        st.error("Pemodelan membutuhkan minimal 4 siswa dan 2 variabel nilai.")
        st.stop()

    bagian("Pengaturan model", "Kedua algoritma menggunakan dataset dan ruang pengelompokan yang sama.")
    ruang = "penuh"
    st.info("Pengelompokan dijalankan pada seluruh fitur ternormalisasi (15 mata pelajaran). PCA hanya dipakai untuk visualisasi.")

    ev = evaluasi_k(df_aktif, fitur, ruang)
    tab, Z, k_rek = ev["tabel"], ev["Z"], ev["k_rekomendasi"]
    opsi_k = [int(x) for x in tab["K"]]
    bagian("Penentuan jumlah klaster (K)", "Gunakan metrik kedua algoritma dan dendrogram sebagai bahan penentuan K.", "UAT 1.5")
    if st.session_state.get("pilih_k") not in opsi_k:
        k_awal = st.session_state.get("K_dipakai")
        st.session_state["pilih_k"] = k_awal if k_awal in opsi_k else k_rek
    st.info(f"Saran awal sistem: K = {k_rek}. Saran K hanya bahan pertimbangan, dan K=2 adalah batas bawah rentang uji. Periksa juga profil dan ukuran tiap klaster sebelum menetapkan K.")
    kk1, kk2 = st.columns([4, 2])
    with kk1:
        k = st.radio("Jumlah klaster (K) yang digunakan", opsi_k, key="pilih_k", horizontal=True)
    with kk2:
        st.button(f"Gunakan K rekomendasi (K = {k_rek})", key="btn_k_rek",
                  on_click=lambda: st.session_state.update(pilih_k=k_rek))
    st.session_state["K_dipakai"] = k
    _kol_kecil = [x for x in ("Klaster Terkecil K-Means", "Klaster Terkecil Hierarchical") if x in tab.columns]
    if len(_kol_kecil) == 2:
        _baris_k = tab[tab["K"] == k].iloc[0]
        _kecil = int(min(_baris_k[x] for x in _kol_kecil))
        if _kecil <= 2:
            st.warning(f"Pada K = {k}, ada klaster yang hanya berisi {_kecil} siswa. Klaster sekecil itu sulit ditafsirkan.")
    else:
        st.warning("Kolom ukuran klaster terkecil belum tersedia. Pastikan core_sistem.py sudah diganti dengan versi terbaru, lalu restart Streamlit.")

    st.markdown("**a. Dendrogram Hierarchical Ward**")
    fig, ax = plt.subplots(figsize=(10, 3.8))
    dendrogram(Z, truncate_mode="lastp", p=min(30, len(df_aktif)), ax=ax, leaf_rotation=90,
               leaf_font_size=8, color_threshold=0, above_threshold_color="#64748b")
    if k >= 2 and len(Z) >= k:
        ax.axhline((Z[-k, 2] + Z[-(k - 1), 2]) / 2, color="#8b3a46", linestyle="--", linewidth=1.6)
    ax.set_xlabel("Siswa atau gabungan siswa (angka dalam kurung = jumlah anggota)")
    ax.set_ylabel("Jarak penggabungan (Ward)")
    ax.spines[["top", "right"]].set_visible(False)
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)

    st.markdown("**b. Perbandingan metrik untuk setiap K**")
    st.caption("Garis putus-putus menandai K yang sedang dipakai. Silhouette dan CH: makin tinggi makin baik. DBI: makin rendah makin baik.")
    fig, axes = plt.subplots(1, 3, figsize=(14, 3.8))
    for axx, (jdl, kol_km, kol_hc) in zip(axes, [
            ("Silhouette", "Silhouette K-Means", "Silhouette Hierarchical"),
            ("Davies-Bouldin (DBI)", "DBI K-Means", "DBI Hierarchical"),
            ("Calinski-Harabasz (CH)", "CH K-Means", "CH Hierarchical")]):
        axx.plot(tab["K"], tab[kol_km], marker="o", color="#1f4e5f", label="K-Means++")
        axx.plot(tab["K"], tab[kol_hc], marker="s", color="#8b3a46", label="Hierarchical Ward")
        axx.axvline(k, color="#64748b", linestyle="--", linewidth=1.2)
        axx.set_title(jdl, fontsize=10); axx.set_xlabel("K")
        axx.grid(linestyle="--", alpha=.22); axx.spines[["top", "right"]].set_visible(False)
        axx.legend(frameon=False, fontsize=8)
    plt.tight_layout()
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.4))
    for axx, (jdl, kol) in zip(axes, [("Elbow K-Means (Inertia)", "Inertia K-Means"),
                                      ("Lompatan jarak dendrogram Ward", "Lompatan Dendrogram")]):
        axx.plot(tab["K"], tab[kol], marker="o", color="#1f4e5f")
        axx.axvline(k, color="#64748b", linestyle="--", linewidth=1.2)
        axx.set_title(jdl, fontsize=10); axx.set_xlabel("K")
        axx.grid(linestyle="--", alpha=.22); axx.spines[["top", "right"]].set_visible(False)
    plt.tight_layout()
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)
    t1, t2 = st.columns([4, 2])
    with t1:
        tampil = tab.copy()
        tampil["Dipakai"] = np.where(tampil["K"] == k, "digunakan", "")
        st.dataframe(tampil, use_container_width=True, hide_index=True)
    with t2:
        st.dataframe(ev["suara"], use_container_width=True, hide_index=True)

    try:
        hasil = analisis(df_aktif, fitur, label, k, ruang, param_model()[1])
    except Exception as e:
        st.error(f"Pemodelan tidak dapat dijalankan: {e}")
        st.stop()
    bagian("Konfigurasi model", "Kedua algoritma dijalankan terpisah pada data aktif.")
    c1, c2, c3, c4 = st.columns(4)
    with c1: kartu("Total Siswa", f"{len(df_aktif):,}", "Data yang dikelompokkan")
    with c2: kartu("Algoritma", "2", "K-Means++ dan Hierarchical Ward")
    with c3: kartu("Jumlah Klaster (K)", str(k), "Per algoritma")
    with c4: kartu("Variabel", str(len(fitur)), "Mata pelajaran wajib")

    pca = hasil["pca"]
    var = pca.explained_variance_ratio_
    bagian("Visualisasi hasil clustering pada PCA 2D", f"PCA hanya untuk visualisasi. Dua dimensi mewakili {var.sum()*100:.1f}% variasi data, sehingga klaster yang tampak tumpang tindih tetap bisa terpisah pada 15 fitur.")
    dp = hasil["data_pca"]
    kiri, kanan = st.columns(2)
    for col, key, nama in [(kiri, "lab_kmeans", "K-Means++"), (kanan, "lab_hierarchical", "Hierarchical Ward")]:
        with col:
            lab = hasil[key]
            fig, ax = plt.subplots(figsize=(6, 4.3))
            for i in range(k):
                m = lab == i
                warna = WARNA_KLASTER[i % len(WARNA_KLASTER)]
                ax.scatter(dp[m, 0], dp[m, 1], s=48, alpha=.8, color=warna, label=f"Klaster {i} ({int(m.sum())} siswa)")
            for i in range(k):
                m = lab == i
                if not m.any():
                    continue
                warna = WARNA_KLASTER[i % len(WARNA_KLASTER)]
                cx, cy = dp[m, 0].mean(), dp[m, 1].mean()
                ax.scatter(cx, cy, marker="X", s=230, color=warna, edgecolors="black", linewidths=1.6, zorder=5)
                ax.annotate(f"P{i}", (cx, cy), textcoords="offset points", xytext=(9, 9), fontsize=9, fontweight="bold", zorder=6)
            ax.scatter([], [], marker="X", s=90, color="white", edgecolors="black", linewidths=1.2, label="Pusat klaster (P)")
            ax.set_title(nama)
            ax.set_xlabel(f"Dimensi 1 ({var[0]*100:.1f}%)")
            ax.set_ylabel(f"Dimensi 2 ({var[1]*100:.1f}%)")
            ax.grid(linestyle="--", alpha=.22)
            ax.spines[["top", "right"]].set_visible(False)
            ax.legend(frameon=False, fontsize=8)
            st.pyplot(fig, use_container_width=True)
            plt.close(fig)
    st.caption("Tanda X berlabel P adalah pusat klaster, yaitu rata-rata posisi seluruh anggota klaster tersebut. "
               "Pada K-Means++ ini adalah centroid. Hierarchical Ward tidak memiliki centroid saat proses, sehingga pusatnya dihitung dari rata-rata anggota hasil klasternya. "
               "Posisi pusat pada grafik adalah proyeksi dari pusat klaster di 15 fitur.")
    bagian("Profil klaster K-Means++", "Rata-rata 15 mata pelajaran dan jumlah siswa berdasarkan label K-Means++.")
    st.dataframe(hasil["profil"].reset_index().rename(columns={"Klaster_ID": "Klaster"}), use_container_width=True, hide_index=True)
    with st.expander("Profil relatif K-Means++"):
        st.caption("Selisih rata-rata nilai klaster terhadap rata-rata seluruh siswa. Nilai positif berarti di atas rata-rata keseluruhan.")
        st.dataframe(hasil["profil_relatif"].reset_index().rename(columns={"Klaster_ID": "Klaster"}), use_container_width=True, hide_index=True)

    bagian("Profil klaster Hierarchical Ward", "Profil dihitung terpisah berdasarkan anggota yang dihasilkan Hierarchical Ward.")
    st.dataframe(hasil["profil_hierarchical"].reset_index().rename(columns={"_klaster": "Klaster", "index": "Klaster"}), use_container_width=True, hide_index=True)
    with st.expander("Profil relatif Hierarchical Ward"):
        st.caption("Selisih rata-rata nilai setiap klaster Ward terhadap rata-rata seluruh siswa.")
        st.dataframe(hasil["profil_hierarchical_relatif"].reset_index().rename(columns={"_klaster": "Klaster", "index": "Klaster"}), use_container_width=True, hide_index=True)
    tombol_lanjut()


def halaman_evaluasi():
    kepala(0, "Model Evaluation", "UAT 1.6",
           "Perbandingan K-Means++ dan Hierarchical Ward menggunakan Silhouette, Davies-Bouldin, dan Calinski-Harabasz pada K yang sama.")
    panduan_pengguna(
        "Membandingkan kualitas klaster K-Means++ dan Hierarchical Ward pada K yang dipilih di Clustering Model.",
        "Tabel Silhouette, Davies-Bouldin, dan Calinski-Harabasz, Adjusted Rand Index, rincian perhitungan Silhouette (a, b, s per siswa) untuk kedua algoritma, grafik Silhouette per siswa, serta tombol unduh hasil evaluasi (Excel) yang memuat tabel per K.",
        "Silhouette dan CH makin tinggi makin baik, DBI makin rendah makin baik. Silhouette sampai 0,25 berarti struktur klaster belum berarti menurut acuan Kaufman dan Rousseeuw. ARI mengukur kesamaan pembagian anggota kedua algoritma, bukan kualitas klaster. Angka untuk laporan diambil dari file Excel yang diunduh.",
        "Nilai metrik yang rendah atau tidak sejalan dilaporkan apa adanya. Silhouette rendah tidak berarti sistem gagal, yang lemah adalah pemisahan pada datanya. Evaluasi internal tidak membuktikan minat atau bakat siswa."
    )
    akui, nama_ds, _ = butuh_data()
    df_aktif, fitur, label = akui.df, akui.fitur, akui.label
    k = st.session_state.get("K_dipakai", 2)
    ruang, ambang_p = param_model()
    try:
        hasil = analisis(df_aktif, fitur, label, k, ruang, ambang_p)
    except Exception as e:
        st.error(f"Evaluasi tidak dapat dijalankan: {e}. Selesaikan halaman Clustering Model terlebih dahulu.")
        st.stop()
    st.html(f'<div class="chip">Ruang: {RUANG[ruang]} &nbsp;·&nbsp; Jumlah klaster (K) = {k}</div>')
    bagian("Evaluasi dan perbandingan algoritma", "Nilai Silhouette dan Calinski-Harabasz lebih tinggi lebih baik. Davies-Bouldin lebih rendah lebih baik.", "UAT 1.6")
    mk, mh = hasil["metrik_kmeans"], hasil["metrik_hierarchical"]
    tabel_metrik = pd.DataFrame([
        {"Algoritma": nama, "Silhouette": mm["silhouette"], "Davies-Bouldin": mm["davies_bouldin"],
         "Calinski-Harabasz": mm["calinski_harabasz"]}
        for nama, mm in [("K-Means++", mk), ("Hierarchical Ward", mh)]])
    st.dataframe(tabel_metrik.round(4), use_container_width=True, hide_index=True)

    ari = hasil["kesepakatan"]["ari_kmeans_hierarchical"]
    a1, a2 = st.columns([1, 3])
    a1.metric("Adjusted Rand Index (ARI)", f"{ari:.3f}",
              help="Kesamaan pembagian anggota antara K-Means++ dan Hierarchical Ward pada K yang sama.")
    a2.caption("ARI mengukur seberapa mirip pembagian anggota klaster dari kedua algoritma. Nilai 1 berarti pembagian "
               "identik, nilai sekitar 0 berarti kesepakatan setara kebetulan, dan nilai negatif berarti lebih buruk dari "
               "kebetulan. ARI bukan ukuran kualitas klaster.")


    bagian("Cara Silhouette dihitung", "Rumus yang sama dipakai untuk kedua algoritma. Hanya pembagian klasternya yang berbeda.")
    st.markdown(
        "Untuk setiap siswa **i**:\n\n"
        "- **a(i)** = rata-rata jarak ke siswa lain di klaster yang sama (makin kecil makin rapat).\n"
        "- **b(i)** = rata-rata jarak ke klaster lain yang terdekat (makin besar makin terpisah).\n"
        "- **s(i) = (b − a) / max(a, b)**, nilainya antara −1 dan 1.\n\n"
        "Silhouette Score adalah rata-rata s(i) seluruh siswa. Jarak yang dipakai adalah jarak Euclidean pada 15 fitur ternormalisasi.")
    Xk = hasil["data_klaster"]
    if "nama_siswa" in df_aktif.columns:
        nama_siswa = df_aktif["nama_siswa"].astype(str).fillna("").tolist()
    else:
        nama_siswa = [f"Siswa {i + 1}" for i in range(len(df_aktif))]
    tab_km, tab_hc = st.tabs(["K-Means++", "Hierarchical Ward"])
    for tab_w, lab_w, nama_a, sil_lib, kunci in [
            (tab_km, hasil["lab_kmeans"], "K-Means++", mk["silhouette"], "km"),
            (tab_hc, hasil["lab_hierarchical"], "Hierarchical Ward", mh["silhouette"], "hc")]:
        with tab_w:
            rinci = rincian_silhouette(Xk, lab_w)
            rinci["Siswa"] = [nama_siswa[i] for i in rinci["idx"]]
            pilih = st.selectbox("Pilih satu siswa untuk contoh hitungan", range(len(rinci)),
                                 format_func=lambda i: f"{rinci.loc[i, 'Siswa']} (klaster {rinci.loc[i, 'klaster']})",
                                 key=f"sil_contoh_{kunci}")
            r = rinci.loc[pilih]
            st.markdown(
                f"**Contoh hitungan untuk {r['Siswa']} ({nama_a})**\n\n"
                f"1. Siswa berada di klaster {int(r['klaster'])}. Rata-rata jaraknya ke siswa lain di klaster itu: **a = {r['a']:.4f}**\n"
                f"2. Klaster lain terdekat adalah klaster {int(r['klaster_tetangga'])}. Rata-rata jaraknya ke klaster itu: **b = {r['b']:.4f}**\n"
                f"3. s = (b − a) / max(a, b) = ({r['b']:.4f} − {r['a']:.4f}) / {max(r['a'], r['b']):.4f} = **{r['s']:.4f}**")
            st.markdown("**Hasil per siswa**")
            tampil = rinci[["Siswa", "klaster", "a", "klaster_tetangga", "b", "s"]].rename(columns={
                "klaster": "Klaster", "a": "a(i)", "klaster_tetangga": "Klaster tetangga", "b": "b(i)", "s": "s(i)"})
            st.dataframe(tampil.round(4), use_container_width=True, hide_index=True)
            per_klaster = rinci.groupby("klaster")["s"].agg(["count", "mean"]).reset_index()
            per_klaster.columns = ["Klaster", "Jumlah siswa", "Rata-rata s(i)"]
            st.dataframe(per_klaster.round(4), use_container_width=True, hide_index=True)
            hitung = float(rinci["s"].mean())
            m1, m2 = st.columns(2)
            m1.metric("Rata-rata s(i) hitungan di atas", f"{hitung:.4f}")
            m2.metric("Silhouette Score di tabel evaluasi", f"{sil_lib:.4f}")
            if abs(hitung - sil_lib) < 1e-9:
                st.caption("Kedua angka sama, artinya tabel evaluasi memang rata-rata dari s(i) seluruh siswa.")
            else:
                st.warning("Kedua angka berbeda. Periksa data sebelum angka dipakai untuk laporan.")

    st.markdown("**Silhouette per siswa**")
    kiri, kanan = st.columns(2)
    for kol, lab, sil, nama, rata_sil in [
            (kiri, hasil["lab_kmeans"], hasil["sil_sampel"], "K-Means++", mk["silhouette"]),
            (kanan, hasil["lab_hierarchical"], hasil["sil_sampel_hier"], "Hierarchical Ward", mh["silhouette"])]:
        with kol:
            fig, ax = plt.subplots(figsize=(6, 4.2))
            y0 = 10
            for i in range(k):
                v = np.sort(sil[lab == i])
                y1 = y0 + len(v)
                ax.fill_betweenx(np.arange(y0, y1), 0, v, facecolor=WARNA_KLASTER[i % len(WARNA_KLASTER)],
                                 edgecolor=WARNA_KLASTER[i % len(WARNA_KLASTER)], alpha=.85)
                ax.text(-.05, y0 + .5 * len(v), f"Klaster {i}", fontsize=9)
                y0 = y1 + 10
            ax.axvline(rata_sil, color="#8b3a46", linestyle="--", linewidth=1.8, label=f"Rata-rata: {rata_sil:.3f}")
            ax.set_title(nama)
            ax.set_yticks([])
            ax.set_xlabel("Koefisien Silhouette")
            ax.spines[["top", "right", "left"]].set_visible(False)
            ax.legend(frameon=False, fontsize=9)
            st.pyplot(fig, use_container_width=True)
            plt.close(fig)

    saran = hasil["saran_k"]
    info_run = pd.DataFrame([
        ("Dataset", nama_ds),
        ("Jumlah siswa", len(df_aktif)),
        ("Jumlah fitur (mata pelajaran)", len(fitur)),
        ("Kelas pada data", ", ".join(sorted(df_aktif["kelas"].dropna().astype(str).unique())) if "kelas" in df_aktif.columns else "-"),
        ("Semester dipakai", ", ".join(map(str, akui.meta.get("semester", []))) or "-"),
        ("Ruang pengelompokan", RUANG[ruang]),
        ("Jumlah klaster (K) dipakai", k),
        ("K saran sistem", hasil["k_rekomendasi"]),
        ("Adjusted Rand Index", round(ari, 4)),
        ("Waktu ekspor", datetime.now().strftime("%Y-%m-%d %H:%M")),
    ], columns=["Parameter", "Nilai"]).astype(str)
    st.download_button(
        "Unduh Hasil Evaluasi (.xlsx)",
        data=ke_excel(**{
            "Info_Run": info_run,
            "Perbandingan_K_dipakai": tabel_metrik.round(4),
            "KMeans_per_K": saran[["K", "Silhouette K-Means", "DBI K-Means", "CH K-Means", "Inertia K-Means"]],
            "Hierarchical_per_K": saran[["K", "Silhouette Hierarchical", "DBI Hierarchical", "CH Hierarchical", "Lompatan Dendrogram"]],
            "Evaluasi_per_K_lengkap": saran,
            "Suara_K": hasil["suara_k"]}),
        file_name="Evaluasi_Klaster_SMAN3.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    tombol_lanjut()


# ============================================================
# HALAMAN 5: HASIL & EKSPOR (UAT 2.1 - 2.5)
# ============================================================
def halaman_hasil():
    kepala(7, "Results & Export", "UAT 2.1 - 2.5",
           "Profil klaster dan anggota tiap klaster dari kedua algoritma disajikan sebagai informasi pendukung "
           "yang dapat ditinjau guru atau wali kelas. Hasil ini bukan keputusan akhir.")
    panduan_pengguna(
        "Menyajikan profil klaster dan anggota tiap klaster dari kedua algoritma sebagai informasi pendukung bagi guru atau wali kelas.",
        "Profil rata-rata 15 mata pelajaran per klaster, radar chart, tabel anggota per siswa (label klaster kedua algoritma serta mata pelajaran relatif tinggi dan rendah), sebaran klaster per kelas bila data memuat lebih dari satu kelas, serta unduhan Excel dan CSV.",
        "Mata pelajaran relatif tinggi atau rendah membandingkan klaster, atau siswa, dengan rata-rata seluruh siswa pada dataset aktif, dalam satuan simpangan baku (SD). Ambang bawaan 0,5 SD. Ubah ambang sebelum melihat hasil, karena ambang hanya memengaruhi kolom deskripsi dan bukan pembentukan klaster. Tingkat klaster mengikuti masing-masing algoritma.",
        "Hasil hanya menggambarkan kemiripan pola nilai. Hasil ini bukan minat, bakat, atau kemampuan siswa, dan perlu ditinjau bersama informasi lain oleh guru."
    )
    akui, _, _ = butuh_data()
    df_aktif, fitur, label = akui.df, akui.fitur, akui.label
    k = st.session_state.get("K_dipakai", 2)
    _rg, _ambang0 = param_model()
    if "ambang_ui" not in st.session_state:
        st.session_state["ambang_ui"] = _ambang0
    ambang = st.number_input(
        "Ambang mapel relatif tinggi / rendah (satuan SD)", min_value=0.0, max_value=2.0, step=0.25, key="ambang_ui",
        help="Sebuah mapel disebut 'relatif tinggi' bila nilai rata-ratanya minimal sekian simpangan baku di atas rata-rata "
             "seluruh siswa, dan 'relatif rendah' bila sebesar itu di bawahnya. Ambang hanya memengaruhi kolom deskripsi, "
             "bukan pembentukan klaster. Tetapkan sebelum melihat hasil.")
    st.session_state["P_ambang"] = float(ambang)
    try:
        hasil = analisis(df_aktif, fitur, label, k, _rg, float(ambang))
    except Exception as e:
        st.error(f"Pemodelan tidak dapat dijalankan: {e}")
        st.stop()
    st.html(f'<div class="chip">Algoritma: K-Means++ dan Hierarchical Ward &nbsp;·&nbsp; Ruang: {RUANG[_rg]} &nbsp;·&nbsp; '
            f'Jumlah klaster (K) = {k} &nbsp;·&nbsp; Ambang = {ambang:g} SD</div>')

    bagian("Profil klaster K-Means++", "Rata-rata 15 mata pelajaran wajib berdasarkan anggota K-Means++.")
    st.dataframe(hasil["profil"].reset_index(), use_container_width=True, hide_index=True)
    bagian("Profil klaster Hierarchical Ward", "Rata-rata 15 mata pelajaran wajib berdasarkan anggota Hierarchical Ward.")
    st.dataframe(hasil["profil_hierarchical"].reset_index(), use_container_width=True, hide_index=True)
    h = hasil["hasil"]
    r1, r2, r3 = st.columns(3)
    with r1: kartu("Jumlah siswa", f"{len(h):,}", "Data yang dianalisis")
    with r2: kartu("Variabel", f"{len(fitur)}", "Mata pelajaran wajib")
    with r3: kartu("Klaster", f"{h['Klaster_ID'].nunique()}", "Kelompok hasil analisis")

    # --- Radar Chart Profil Kedua Algoritma ---
    bagian("Radar Chart Profil Klaster", "Bandingkan pola rata-rata 15 mata pelajaran pada setiap algoritma.")
    cats = [label.get(f, f) for f in fitur]
    radar_cols = st.tabs(["K-Means++", "Hierarchical Ward"])
    for tab_radar, key_profil, key_label, nama_alg in [
        (radar_cols[0], "profil", "lab_kmeans", "K-Means++"),
        (radar_cols[1], "profil_hierarchical", "lab_hierarchical", "Hierarchical Ward")
    ]:
        with tab_radar:
            ptab = hasil[key_profil]
            ids_r = sorted(ptab.index)
            vals_list = ptab[cats].loc[ids_r].values.tolist()
            lbl_radar = [f"Klaster {cid} ({int((hasil[key_label] == cid).sum())} siswa)" for cid in ids_r]
            clr_radar = [WARNA_KLASTER[i % len(WARNA_KLASTER)] for i in range(len(vals_list))]
            fig_r, ax_r = plt.subplots(figsize=(6, 6), subplot_kw=dict(polar=True))
            buat_radar_chart(ax_r, cats, vals_list, lbl_radar, clr_radar)
            leg_patches = [plt.Line2D([0], [0], color=clr, linewidth=2.5, label=lbl)
                           for clr, lbl in zip(clr_radar, lbl_radar)]
            ax_r.legend(handles=leg_patches, loc='upper right', bbox_to_anchor=(1.35, 1.15),
                        frameon=False, fontsize=9)
            st.pyplot(fig_r, use_container_width=True)
            plt.close(fig_r)

    bagian("Anggota klaster per siswa", "Setiap siswa beserta label klaster dari kedua algoritma dan mapel yang relatif tinggi atau rendah.")
    ident = [c for c in ("nisn", "nama_siswa", "kelas") if c in h.columns]
    kolom_hasil = ["Klaster_KMeans", "Klaster_Hierarchical", "Tingkat_Klaster_KMeans", "Tingkat_Klaster_Hierarchical",
                   "Mapel_Relatif_Tinggi_Siswa", "Mapel_Relatif_Rendah_Siswa", "Catatan_Interpretasi"]
    tabel_hasil = h[ident + kolom_hasil + fitur].rename(columns=label)

    cari = st.text_input("Cari siswa (nama/NISN):", placeholder="Ketik nama atau NISN...", key="cari_siswa")
    df_tampil = tabel_hasil.copy()
    if cari.strip():
        mask = df_tampil.apply(
            lambda row: row.astype(str).str.contains(cari.strip(), case=False, regex=False).any(), axis=1)
        df_tampil = df_tampil[mask]
        st.caption(f"Ditemukan {len(df_tampil)} siswa yang cocok dengan '{cari}'.")
    st.dataframe(df_tampil, use_container_width=True, hide_index=True)
    st.caption("Cara membaca: skor SD = selisih nilai terhadap rata-rata seluruh siswa dibagi simpangan baku mapel itu, "
               "sehingga mapel dengan sebaran berbeda dapat dibandingkan. Mapel disebut relatif tinggi atau rendah bila "
               "selisihnya minimal sebesar ambang; bila tidak ada, kolom berisi '-'. Kolom per siswa dihitung dari nilai "
               "siswa itu sendiri. Hasil ini menggambarkan pola nilai, bukan minat atau bakat.")

    # --- Sebaran klaster per kelas (bila data memuat lebih dari satu kelas) ---
    if "kelas" in h.columns and h["kelas"].nunique() > 1:
        with st.expander("Sebaran klaster per kelas", expanded=False):
            tab_a, tab_b = st.tabs(["K-Means++", "Hierarchical Ward"])
            for tab_x, kol in [(tab_a, "Klaster_KMeans"), (tab_b, "Klaster_Hierarchical")]:
                with tab_x:
                    ct = pd.crosstab(h["kelas"], h[kol])
                    ct.columns = [f"Klaster {c}" for c in ct.columns]
                    ct["Total"] = ct.sum(axis=1)
                    st.dataframe(ct, use_container_width=True)

    col_xlsx, col_csv = st.columns(2)
    with col_xlsx:
        st.download_button("Unduh Laporan Excel (.xlsx)",
                           data=ke_excel(**{"Hasil": tabel_hasil,
                                            "Profil_KMeans": hasil["profil"].reset_index(),
                                            "Profil_Hierarchical": hasil["profil_hierarchical"].reset_index(),
                                            "Profil_Relatif_KMeans": hasil["profil_relatif"].reset_index(),
                                            "Profil_Relatif_Hier": hasil["profil_hierarchical_relatif"].reset_index()}),
                           file_name="Hasil_Klasterisasi_SMAN3.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                           use_container_width=True)
    with col_csv:
        st.download_button("Unduh Label Klaster (.csv)",
                           data=tabel_hasil.to_csv(index=False).encode("utf-8-sig"),
                           file_name="Label_Klaster_KMeans_Hierarchical_SMAN3.csv",
                           mime="text/csv", use_container_width=True)
    tombol_lanjut()


# UAT Summary dihapus dari aplikasi. Pengujian UAT dikelola pada dokumen terpisah.

def halaman_business_understanding():
    panduan_pengguna(
        "Memperkenalkan konteks masalah, tujuan penelitian, dan batas penggunaan hasil sistem sebelum masuk ke analisis data.",
        "Latar belakang, permasalahan, tujuan pembangunan sistem, dan hipotesis awal penelitian.",
        "Ikuti urutan menu di sidebar: Data Acquisition, Data Exploration, Normalization & PCA, Clustering Model, Model Evaluation, Replication per Class, lalu Results & Export. Analisis utama dijalankan pada satu kelas (XII A), sedangkan kelas lain dipakai pada Replication per Class.",
        "Sistem mengelompokkan kemiripan pola nilai akademik. Sistem tidak mengukur minat, bakat, atau menentukan pilihan mata pelajaran secara otomatis."
    )
    kepala(0, "Business Understanding", "CRISP-DM Phase 1",
           "Memahami konteks permasalahan, tujuan pembangunan sistem, dan pendekatan penyelesaian "
           "sebelum masuk ke tahapan analisis data.")

    st.html("""
    <div class="bu-desc-box">
        Tahap ini menjelaskan <b>konteks akademik</b> SMAN 3 Bontang,
        <b>permasalahan</b> dalam membaca pola nilai siswa pada banyak mata pelajaran, serta
        <b>tujuan penelitian</b> yang ingin dicapai melalui klasterisasi berbasis data nilai CBT.
    </div>""")

    # ── Latar Belakang ──────────────────────────────────────
    st.html("""
    <div class="bu-section-title">Latar Belakang
    </div>""")

    lbg_items = [
        ("SMAN 3 Bontang — Konteks Sekolah",
         "SMAN 3 Bontang menyelenggarakan pembelajaran dengan 15 mata pelajaran wajib. "
         "Pola nilai pada mata pelajaran tersebut dapat dikelompokkan untuk memberi gambaran kemiripan "
         "capaian akademik antarsiswa."),
        ("Sistem CBT — Sumber Data Nilai",
         "Sekolah menggunakan sistem Computer Based Test (CBT) untuk pelaksanaan evaluasi akademik. "
         "Analisis menggunakan 15 mata pelajaran wajib dari semester 1 dan 2. Nilai kedua semester "
         "dirata-ratakan menjadi 15 variabel clustering; kolom rekap dan mata pelajaran pilihan tidak digunakan."),
        ("Kebutuhan Analisis Data",
         "Data nilai CBT memuat capaian siswa pada beberapa mata pelajaran wajib. Analisis terstruktur "
         "diperlukan untuk melihat kemiripan pola nilai antarsiswa, bukan hanya membandingkan satu mata pelajaran."),
        ("Batas Penggunaan Hasil",
         "Hasil klasterisasi merupakan informasi pendukung untuk memahami pola nilai. Hasil ini bukan "
         "penetapan minat, bakat, atau kemampuan siswa, dan tidak menggantikan pertimbangan wali kelas dan guru."),
    ]
    for judul, isi in lbg_items:
        with st.expander(judul, expanded=False):
            st.markdown(isi)

    # ── Permasalahan ─────────────────────────────────────────
    st.html("""
    <div class="bu-section-title">Permasalahan
    </div>""")

    masalah_list = [
        "Pola nilai siswa pada 15 mata pelajaran wajib perlu dianalisis secara menyeluruh untuk melihat kemiripan capaian akademik.",
        "Belum tersedia perbandingan terstruktur antara hasil K-Means++ dan Hierarchical Ward pada data dan jumlah klaster yang sama.",
        "Hasil pengelompokan perlu disajikan dalam bentuk profil klaster yang dapat dibaca dan ditinjau oleh operator serta wali kelas.",
    ]
    for i, txt in enumerate(masalah_list, 1):
        st.html(f"""
        <div class="masalah-card">
            <div class="masalah-num">{i}</div>
            <div class="masalah-text">{txt}</div>
        </div>""")

    # ── Tujuan Pembangunan Sistem ─────────────────────────────
    st.html("""
    <div class="bu-section-title">Tujuan Pembangunan Sistem
    </div>""")

    tujuan_list = [
        ("Pemetaan Kecenderungan Akademik",
         "Menganalisis 15 variabel nilai wajib hasil rata-rata semester 1 dan 2 untuk melihat pola capaian akademik siswa."),
        ("Perbandingan Dua Algoritma",
         "Menerapkan K-Means++ dan Hierarchical Clustering dengan linkage Ward secara independen pada data dan jumlah klaster yang sama."),
        ("Uji Konsistensi Antar Kelas",
         "Menjalankan prosedur yang sama pada kelas lain untuk melihat apakah pola pada kelas utama "
         "juga muncul di kelas lain, tanpa menyetel ulang jumlah klaster."),
        ("Informasi Pendukung Wali Kelas dan Guru BK",
         "Menyajikan profil klaster yang dapat ditinjau wali kelas atau guru BK sebagai bahan diskusi, "
         "bukan pengganti pertimbangan profesional."),
    ]
    for no_t, (judul, deskripsi) in enumerate(tujuan_list, 1):
        st.html(f"""
        <div class="tujuan-card">
            <div class="tujuan-check">{no_t}</div>
            <div>
                <div class="tujuan-title">{judul}</div>
                <div class="tujuan-desc">{deskripsi}</div>
            </div>
        </div>""")

    # ── Hipotesis Awal ────────────────────────────────────────
    st.html("""
    <div class="bu-section-title">Hipotesis Awal — Pola Capaian Akademik
    </div>
    <div class="bu-desc-box">
        Diduga terdapat kelompok siswa dengan pola capaian nilai yang berbeda pada 15 mata pelajaran wajib.
        Pengelompokan diuji secara terpisah menggunakan K-Means++ dan Hierarchical Ward, kemudian hasil keduanya
        dibandingkan pada jumlah klaster yang sama. Profil relatif tiap klaster digunakan untuk menggambarkan mata pelajaran
        yang relatif tinggi dan relatif rendah pada tiap kelompok, bukan penetapan minat atau bakat.
    </div>""")

    # ── Data yang Digunakan ───────────────────────────────────
    st.html("""
    <div class="bu-section-title">Data yang Digunakan
    </div>""")
    data_info = [(nama, kode, "Rata-rata nilai semester 1 dan 2", "Mata pelajaran wajib")
                 for kode, (nama, _) in MAPEL.items()]
    df_var = pd.DataFrame(data_info,
        columns=["Mata Pelajaran", "Kode Variabel", "Pengolahan", "Kategori"])
    st.dataframe(df_var, use_container_width=True, hide_index=True,
        column_config={
            "Kategori": st.column_config.TextColumn(width="small"),
            "Kode Variabel":      st.column_config.TextColumn(width="small"),
        })
    st.caption("Setiap fitur merupakan rata-rata nilai semester 1 dan 2. Kolom Mulok, nilai ijazah, rata-rata rapor, "
               "nilai agregat, dan kolom mapel pilihan tidak dimasukkan ke proses klasterisasi.")
    tombol_lanjut(0)

# ============================================================
# HALAMAN REPLIKASI PER KELAS (UJI KONSISTENSI ANTAR KELAS)
# ============================================================
@st.cache_data(show_spinner=False)
def replikasi(df, fitur, k, ruang="penuh"):
    return replikasi_per_kelas(df, fitur, k, "kelas", ruang)


def halaman_replikasi():
    kepala(0, "Replication per Class", "UAT 1.7",
           "Menjalankan pipeline yang sama pada tiap kelas secara terpisah, untuk melihat apakah pola yang ditemukan "
           "pada kelas utama juga muncul di kelas lain.")
    panduan_pengguna(
        "Menguji apakah pola pada kelas utama juga muncul di kelas lain dengan prosedur yang sama.",
        "Pilihan kelas utama (bawaan XII A), tabel perbandingan per kelas dan gabungan, grafik Silhouette per kelas dan per K, tabel keterkaitan klaster dengan kelas, serta unduhan Excel.",
        "Tiap kelas dinormalisasi dan diklasterkan sendiri dengan pengaturan sama, termasuk K dari Clustering Model. Baris Gabungan memakai normalisasi seluruh siswa. Kolom metrik yang dimenangkan K-Means++ dihitung dari tiga metrik. ARI dan NMI terhadap kelas yang mendekati 0 berarti klaster tidak sekadar mengikuti pembagian kelas. Halaman ini selalu memakai semua kelas dan tidak terpengaruh Filter Kelas di sidebar.",
        "Kelas lain hanya pembanding konsistensi dan tidak dipakai untuk menyetel K. Tiap kelas hanya berisi puluhan siswa, sehingga perbedaan kecil tidak perlu dibaca terlalu jauh. Halaman ini memerlukan data lebih dari satu kelas."
    )
    akui, _, _ = butuh_data(catatan_kelas=False)
    penuh = st.session_state.get("_akui_penuh")
    akui = terapkan_penanganan(penuh) if penuh is not None else akui
    df_all, fitur = akui.df, akui.fitur
    if "kelas" not in df_all.columns or df_all["kelas"].dropna().nunique() < 2:
        st.info("Data aktif hanya memuat satu kelas. Unggah beberapa file (satu per kelas) pada Data Acquisition untuk memakai halaman ini.")
        return
    k = st.session_state.get("K_dipakai", 2)
    ruang, _ = param_model()
    daftar = sorted(df_all["kelas"].dropna().astype(str).unique())
    utama = st.selectbox("Kelas utama penelitian", daftar,
                         index=daftar.index("XII A") if "XII A" in daftar else 0, key="kelas_utama")
    st.html(f'<div class="chip">Jumlah klaster (K) = {k} &nbsp;·&nbsp; Ruang: {RUANG[ruang]} &nbsp;·&nbsp; '
            f'{len(daftar)} kelas, {len(df_all):,} siswa</div>')
    st.caption("Halaman ini selalu memakai semua kelas dan tidak terpengaruh Filter Kelas di sidebar.")
    try:
        hasil = replikasi(df_all, fitur, k, ruang)
    except Exception as e:
        st.error(f"Replikasi tidak dapat dijalankan: {e}")
        return
    tabel = hasil["tabel"].copy()
    if hasil["dilewati"]:
        st.warning("Dilewati karena siswa terlalu sedikit untuk K ini: " + ", ".join(hasil["dilewati"]))
    tabel.insert(1, "Peran", ["Gabungan" if x.startswith("Gabungan") else ("Utama" if x == utama else "Pembanding")
                              for x in tabel["Kelompok"]])

    bagian("Perbandingan per kelas", "Pengaturan sama untuk semua baris. Baris gabungan memakai normalisasi dari seluruh siswa.")
    st.dataframe(tabel, use_container_width=True, hide_index=True)

    per_kelas = tabel[tabel["Peran"] != "Gabungan"]
    if len(per_kelas) > 1:
        sk, sw = per_kelas["Silhouette K-Means++"], per_kelas["Silhouette Ward"]
        unggul = int((per_kelas["Metrik dimenangkan K-Means++ (dari 3)"] >= 2).sum())
        st.markdown(
            f"**Ringkasan.** Silhouette K-Means++ antarkelas berkisar {sk.min():.3f} sampai {sk.max():.3f}, "
            f"dan Ward {sw.min():.3f} sampai {sw.max():.3f}. K-Means++ unggul pada minimal 2 dari 3 metrik di "
            f"{unggul} dari {len(per_kelas)} kelas.")

    bagian("Silhouette per kelas", "Garis putus-putus menandai 0,25, batas yang dipakai Kaufman dan Rousseeuw untuk struktur klaster yang belum berarti.")
    fig, ax = plt.subplots(figsize=(8, 3.6))
    x = np.arange(len(tabel)); w = 0.36
    ax.bar(x - w / 2, tabel["Silhouette K-Means++"], w, label="K-Means++", color=WARNA_KLASTER[0])
    ax.bar(x + w / 2, tabel["Silhouette Ward"], w, label="Hierarchical Ward", color=WARNA_KLASTER[1])
    ax.axhline(0.25, color="#8b3a46", linestyle="--", linewidth=1.2)
    ax.set_xticks(x); ax.set_xticklabels([f"{a}\n({n} siswa)" for a, n in zip(tabel["Kelompok"], tabel["Siswa"])], fontsize=8.5)
    ax.set_ylabel("Silhouette"); ax.set_ylim(0, max(0.35, float(tabel[["Silhouette K-Means++", "Silhouette Ward"]].max().max()) + 0.05))
    ax.spines[["top", "right"]].set_visible(False); ax.legend(frameon=False)
    st.pyplot(fig, use_container_width=True); plt.close(fig)

    bagian("Silhouette K-Means++ pada berbagai K", "Dipakai untuk melihat apakah kelas lain juga memilih K yang sama.")
    fig2, ax2 = plt.subplots(figsize=(8, 3.6))
    for i, (nama, tk) in enumerate(hasil["per_k"].items()):
        ax2.plot(tk["K"], tk["Silhouette K-Means"], marker="o", linewidth=1.8,
                 color=WARNA_KLASTER[i % len(WARNA_KLASTER)], label=nama)
    ax2.axhline(0.25, color="#8b3a46", linestyle="--", linewidth=1.0)
    ax2.set_xlabel("Jumlah klaster (K)"); ax2.set_ylabel("Silhouette")
    ax2.spines[["top", "right"]].set_visible(False); ax2.legend(frameon=False, fontsize=8)
    st.pyplot(fig2, use_container_width=True); plt.close(fig2)

    if hasil["keterkaitan"] is not None:
        bagian("Keterkaitan klaster dengan kelas (data gabungan)", "Memeriksa apakah klaster hanya mengikuti pembagian kelas.")
        st.dataframe(hasil["keterkaitan"], use_container_width=True, hide_index=True)
        st.caption("ARI dan NMI mendekati 0 berarti klaster tidak mengikuti pembagian kelas. Nilai tinggi berarti klaster "
                   "banyak mencerminkan perbedaan antarkelas, misalnya karena standar penilaian guru yang berbeda, "
                   "sehingga menggabungkan kelas perlu hati-hati.")

    nama_sheet = lambda t: "".join(c for c in t if c not in "[]:*?/\\")[:31]
    sheets = {"Replikasi": tabel}
    if hasil["keterkaitan"] is not None:
        sheets["Keterkaitan_Kelas"] = hasil["keterkaitan"]
    for nama, tk in hasil["per_k"].items():
        sheets[nama_sheet("PerK_" + nama)] = tk
    st.download_button("Unduh Hasil Replikasi (.xlsx)", data=ke_excel(**sheets),
                       file_name="Replikasi_per_Kelas_SMAN3.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    tombol_lanjut()


# ============================================================
# ROUTER
# ============================================================
{
    "Background & Objectives": halaman_business_understanding,   # Business Understanding
    "Data Acquisition": halaman_akuisisi,                    # Data Understanding
    "Data Exploration": halaman_eksplorasi,                  # Data Understanding
    "Handling Missing Value": halaman_missing,               # Data Preparation
    "Feature Engineering": halaman_fitur,                   # Data Preparation
    "Normalization & PCA": halaman_pca,                      # Data Preparation
    "Clustering Model": halaman_pemodelan,                   # Modeling
    "Model Evaluation": halaman_evaluasi,                    # Evaluation
    "Replication per Class": halaman_replikasi,              # Evaluation
    "Results & Export": halaman_hasil,               # Deployment
}[halaman]()

st.html('<div class="footer">Capstone Project 2026 · Sistem Klasterisasi Pola Nilai Akademik · SMAN 3 Bontang</div>')