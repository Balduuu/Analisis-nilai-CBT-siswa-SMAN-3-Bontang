"""
analisis_kelas.py
-----------------
Aplikasi Streamlit MANDIRI untuk:
  - Membaca file Excel/CSV nilai siswa
  - Menghitung rata-rata nilai per mata pelajaran tiap kelas
  - Menentukan mata pelajaran tertinggi per kelas
  - Mengelompokkan kelas dengan Hybrid K-Means
    (Hierarchical Ward → centroid awal → K-Means++)
  - Visualisasi: bar chart, heatmap, dendrogram, radar chart

Cara menjalankan:
    streamlit run analisis_kelas.py

Tidak memerlukan core_sistem.py maupun app_tampilan.py.
"""
from __future__ import annotations

import difflib
import io
import re

import matplotlib.pyplot as plt
import matplotlib.cm as mcm
import numpy as np
import pandas as pd
import streamlit as st
# Kompatibilitas: fallback st.html untuk Streamlit < 1.31
if not hasattr(st, 'html'):
    st.html = lambda content, **kw: st.markdown(str(content), unsafe_allow_html=True)
from scipy.cluster.hierarchy import dendrogram, linkage
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.preprocessing import MinMaxScaler

# ============================================================
# KONFIGURASI MAPEL
# ============================================================
MAPEL_INFO = {
    "na_mat":  {"label": "Matematika",   "ikon": "📐", "grup": "MIPA"},
    "na_fis":  {"label": "Fisika",        "ikon": "⚡",     "grup": "MIPA"},
    "na_kim":  {"label": "Kimia",         "ikon": "🧪",   "grup": "MIPA"},
    "na_bio":  {"label": "Biologi",       "ikon": "🌿",   "grup": "MIPA"},
    "na_indo": {"label": "B. Indonesia",  "ikon": "📖",   "grup": "Sosial"},
    "na_ing":  {"label": "B. Inggris",    "ikon": "🌐",   "grup": "Sosial"},
    "na_sos":  {"label": "Sosiologi",     "ikon": "🤝",   "grup": "Sosial"},
    "na_eko":  {"label": "Ekonomi",       "ikon": "💰",   "grup": "Sosial"},
}
FITUR      = list(MAPEL_INFO.keys())
FITUR_MIPA   = [f for f in FITUR if MAPEL_INFO[f]["grup"] == "MIPA"]
FITUR_SOSIAL = [f for f in FITUR if MAPEL_INFO[f]["grup"] == "Sosial"]
LABEL      = {k: v["label"]  for k, v in MAPEL_INFO.items()}
IKON       = {k: v["ikon"]   for k, v in MAPEL_INFO.items()}
MARGIN     = 1.5   # selisih min MIPA vs Sosial untuk dinyatakan condong

WARNA_KLASTER = ["#2563eb","#f59e0b","#10b981","#ef4444","#8b5cf6"]

# ============================================================
# DETEKSI KOLOM OTOMATIS
# ============================================================
KANDIDAT_MAPEL = {
    "na_mat":  ["matematika","math","mtk","mat"],
    "na_fis":  ["fisika","fis","phy","physics"],
    "na_kim":  ["kimia","kim","chem","chemistry"],
    "na_bio":  ["biologi","bio","biology"],
    "na_indo": ["indonesia","indo","bindo","b.indo","b_indo","bind"],
    "na_ing":  ["inggris","ing","english","bing","b.ing","b_ing"],
    "na_sos":  ["sosiologi","sos","sosiolog","sosial"],
    "na_eko":  ["ekonomi","eko","ekon","economy"],
}
KANDIDAT_KELAS = ["kelas","class","rombel","rombongan"]
KANDIDAT_NAMA  = ["nama","name","nama_siswa","siswa"]

def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]","", s.lower().strip())

def _closest(kata: str, pilihan: list[str], cutoff: float = 0.75) -> str | None:
    normed = [_norm(p) for p in pilihan]
    m = difflib.get_close_matches(_norm(kata), normed, n=1, cutoff=cutoff)
    if m:
        return pilihan[normed.index(m[0])]
    return None

def deteksi_kolom(cols: list[str]) -> dict:
    """Petakan nama kolom asli → kunci standar."""
    peta: dict = {}
    sisa = list(cols)

    def cari(kunci_target: str, kandidat: list[str]) -> str | None:
        for col in sisa:
            n = _norm(col)
            if any(n == _norm(k) or _norm(k) in n for k in kandidat):
                return col
        for col in sisa:
            m = _closest(col, kandidat)
            if m:
                return col
        return None

    # Kelas
    kol_kelas = cari("kelas", KANDIDAT_KELAS)
    if kol_kelas:
        peta["kelas"] = kol_kelas
        sisa.remove(kol_kelas)

    # Nama siswa (opsional)
    kol_nama = cari("nama", KANDIDAT_NAMA)
    if kol_nama:
        peta["nama_siswa"] = kol_nama
        sisa.remove(kol_nama)

    # Mapel
    for kunci, kandidat in KANDIDAT_MAPEL.items():
        kol = cari(kunci, kandidat)
        if kol:
            peta[kunci] = kol
            sisa.remove(kol)

    return peta

# ============================================================
# BACA FILE
# ============================================================
def baca_file(file) -> pd.DataFrame | None:
    """Baca Excel/CSV, coba semua sheet, kembalikan DataFrame terbaik."""
    nama = file.name.lower()
    errs = []

    if nama.endswith(".csv"):
        try:
            return pd.read_csv(file)
        except Exception as e:
            st.error(f"Gagal baca CSV: {e}")
            return None

    # Excel: coba setiap sheet
    try:
        xf = pd.ExcelFile(file, engine="openpyxl")
    except Exception:
        try:
            xf = pd.ExcelFile(file, engine="xlrd")
        except Exception as e:
            st.error(f"Gagal buka Excel: {e}")
            return None

    best: pd.DataFrame | None = None
    best_score = -1
    for sh in xf.sheet_names:
        try:
            df = xf.parse(sh, header=None)
            # Cari baris header: baris pertama yang punya banyak teks
            for hi in range(min(10, len(df))):
                row = df.iloc[hi].astype(str)
                if row.str.contains(r"[a-zA-Z]", regex=True).sum() >= 3:
                    df = xf.parse(sh, header=hi)
                    df.columns = [str(c).strip() for c in df.columns]
                    df = df.dropna(how="all")
                    peta = deteksi_kolom(list(df.columns))
                    skor = sum(1 for k in FITUR if k in peta)
                    if skor > best_score:
                        best_score = skor
                        best = df.rename(columns={v: k for k, v in peta.items()})
                    break
        except Exception as e:
            errs.append(f"{sh}: {e}")

    if best is None or best_score == 0:
        st.error("Tidak ada kolom nilai mapel yang dikenali. " +
                 (" | ".join(errs) if errs else ""))
        return None
    return best

# ============================================================
# BERSIHKAN DATA
# ============================================================
def bersihkan(df: pd.DataFrame) -> pd.DataFrame:
    """Konversi kolom nilai ke numerik dan hapus baris kosong."""
    fitur_ada = [f for f in FITUR if f in df.columns]
    for f in fitur_ada:
        df[f] = pd.to_numeric(df[f], errors="coerce")
    df = df.dropna(subset=fitur_ada, how="all")
    # Filter baris yang kemungkinan adalah header duplikat
    mask = df[fitur_ada].apply(
        lambda col: col.astype(str).str.match(r'^\d+(\.\d+)?$')
    ).any(axis=1)
    df = df[mask].reset_index(drop=True)
    return df

# ============================================================
# RADAR CHART
# ============================================================
def radar_chart(ax, kategori: list, data: list[list], labels: list, warna: list):
    N = len(kategori)
    angles = [n / float(N) * 2 * np.pi for n in range(N)] + [0]
    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(kategori, size=8)
    ax.set_ylim(0, 100)
    ax.set_yticks([20, 40, 60, 80, 100])
    ax.set_yticklabels(["20","40","60","80","100"], size=7, color="#94a3b8")
    ax.grid(color="#e2e8f0", linewidth=0.8)
    for vals, lbl, clr in zip(data, labels, warna):
        v = list(vals) + [vals[0]]
        ax.plot(angles, v, color=clr, linewidth=2, label=lbl)
        ax.fill(angles, v, color=clr, alpha=0.12)
    ax.legend(loc="upper right", bbox_to_anchor=(1.35, 1.15),
              frameon=False, fontsize=8)

# ============================================================
# CSS
# ============================================================
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
.blok-judul {
    background: linear-gradient(135deg, #1e40af 0%, #3b82f6 100%);
    color: white; border-radius: 12px; padding: 1.4rem 1.6rem 1rem;
    margin-bottom: 1.2rem;
}
.blok-judul h2 { margin: 0; font-size: 1.25rem; font-weight: 700; }
.blok-judul p  { margin: .3rem 0 0; font-size: .85rem; opacity: .85; }
.kartu-info {
    background: #f8fafc; border: 1px solid #e2e8f0;
    border-radius: 10px; padding: 1rem 1.2rem; margin-bottom: 1rem;
}
.kartu-kelas {
    display: inline-flex; align-items: center; gap: .5rem;
    background: #eff6ff; border: 1px solid #bfdbfe;
    border-radius: 8px; padding: .4rem .8rem; margin: .2rem;
    font-size: .85rem; font-weight: 500; color: #1e40af;
}
.badge-mipa   { background:#dbeafe; color:#1e40af; border-radius:6px; padding:2px 8px; font-size:.8rem; }
.badge-sosial { background:#fef3c7; color:#92400e; border-radius:6px; padding:2px 8px; font-size:.8rem; }
.badge-imb    { background:#d1fae5; color:#065f46; border-radius:6px; padding:2px 8px; font-size:.8rem; }
</style>
"""

# ============================================================
# HELPER UI
# ============================================================
def bagian(judul: str, deskripsi: str = ""):
    html = f'<div class="blok-judul"><h2>{judul}</h2>'
    if deskripsi:
        html += f'<p>{deskripsi}</p>'
    html += '</div>'
    st.markdown(html, unsafe_allow_html=True)

def ke_excel(**sheets) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        for nama_sh, df in sheets.items():
            df.to_excel(w, sheet_name=nama_sh[:31], index=False)
    return buf.getvalue()

# ============================================================
# MAIN APP
# ============================================================
def main():
    st.set_page_config(
        page_title="Analisis Mapel Tertinggi per Kelas",
        page_icon="🏫",
        layout="wide"
    )
    st.markdown(CSS, unsafe_allow_html=True)

    st.markdown("## 🏫 Analisis Nilai Mapel Tertinggi per Kelas")
    st.markdown(
        "Upload file Excel nilai siswa → sistem otomatis menghitung "
        "**mata pelajaran tertinggi per kelas** dan mengelompokkan kelas "
        "menggunakan **Hybrid K-Means (Hierarchical Ward + K-Means++)**."
    )
    st.divider()

    # ────────────────────────────────
    # 1. UPLOAD FILE
    # ────────────────────────────────
    bagian("📤 Upload File Nilai Siswa",
           "Format: Excel (.xlsx/.xls) atau CSV. Harus mengandung kolom kelas dan nilai 8 mapel.")

    file = st.file_uploader(
        "Pilih file nilai siswa:",
        type=["xlsx","xls","csv"],
        key="upload_kelas"
    )
    if file is None:
        st.info("⚠️ Unggah file Excel atau CSV nilai siswa terlebih dahulu.")
        return

    df_raw = baca_file(file)
    if df_raw is None:
        return

    df = bersihkan(df_raw.copy())
    fitur_ada = [f for f in FITUR if f in df.columns]

    if not fitur_ada:
        st.error("🚫 Tidak ada kolom nilai mapel yang berhasil dideteksi. "
                 "Pastikan file mengandung nama kolom seperti: "
                 "Matematika, Fisika, Kimia, Biologi, B.Indonesia, B.Inggris, Sosiologi, Ekonomi.")
        return

    if "kelas" not in df.columns:
        st.error("🚫 Kolom 'Kelas' tidak ditemukan. "
                 "Pastikan ada kolom dengan nama kelas/rombel.")
        return

    df["kelas"] = df["kelas"].astype(str).str.strip()
    kelas_unik = sorted(df["kelas"].unique())
    n_kelas = len(kelas_unik)

    # Info sukses
    col_i1, col_i2, col_i3 = st.columns(3)
    col_i1.metric("👥 Total Siswa", len(df))
    col_i2.metric("🏫 Jumlah Kelas", n_kelas)
    col_i3.metric("📚 Mapel Terdeteksi", len(fitur_ada))

    mapel_tidak_ada = [LABEL[f] for f in FITUR if f not in fitur_ada]
    if mapel_tidak_ada:
        st.warning(f"⚠️ Mapel tidak terdeteksi: {', '.join(mapel_tidak_ada)} — "
                   "analisis hanya pakai mapel yang ditemukan.")

    with st.expander("🔍 Preview data (10 baris pertama)", expanded=False):
        tampil_col = [c for c in (["kelas","nama_siswa"] + fitur_ada) if c in df.columns]
        st.dataframe(df[tampil_col].head(10), use_container_width=True, hide_index=True)

    st.divider()

    # ────────────────────────────────
    # 2. PROFIL RATA-RATA PER KELAS
    # ────────────────────────────────
    prof = df.groupby("kelas")[fitur_ada].mean().round(2)

    bagian("📋 Mata Pelajaran Tertinggi per Kelas",
           "Ranking rata-rata nilai tiap mapel per kelas. "
           "Mapel #1 = nilai tertinggi di kelas tersebut.")

    ringkasan = []
    for kls in kelas_unik:
        row      = prof.loc[kls]
        rank_ser = row.sort_values(ascending=False)
        top_f    = list(rank_ser.index)
        jml      = int((df["kelas"] == kls).sum())
        avg_mipa   = row[[f for f in fitur_ada if f in FITUR_MIPA]].mean()   if any(f in fitur_ada for f in FITUR_MIPA)   else 0
        avg_sosial = row[[f for f in fitur_ada if f in FITUR_SOSIAL]].mean() if any(f in fitur_ada for f in FITUR_SOSIAL) else 0
        sel = avg_mipa - avg_sosial
        if   sel >  MARGIN: kecenderungan = "🔬 MIPA / Eksakta"
        elif sel < -MARGIN: kecenderungan = "📚 Sosial / Bahasa"
        else:               kecenderungan = "⚖️  Berimbang"

        d = {
            "Kelas":            kls,
            "Jml Siswa":        jml,
            "Rata-rata MIPA":   round(avg_mipa, 2),
            "Rata-rata Sosial": round(avg_sosial, 2),
            "Kecenderungan":    kecenderungan,
        }
        for i, f in enumerate(top_f[:5], start=1):
            ikon = MAPEL_INFO[f]["ikon"]
            nm   = MAPEL_INFO[f]["label"]
            d[f"Mapel #{i}"] = f"{ikon} {nm}"
            d[f"Nilai #{i}"] = round(rank_ser[f], 2)
        ringkasan.append(d)

    df_ring = pd.DataFrame(ringkasan)
    st.dataframe(df_ring, use_container_width=True, hide_index=True)
    st.divider()

    # ────────────────────────────────
    # 3. VISUALISASI BAR CHART GROUPED
    # ────────────────────────────────
    bagian("📈 Grafik Nilai Rata-rata per Mapel (Semua Kelas)",
           "Setiap kelompok batang = 1 mata pelajaran. "
           "Garis putus-putus = batas MIPA vs Sosial/Bahasa.")

    mapel_labels = [f"{MAPEL_INFO[f]['ikon']} {MAPEL_INFO[f]['label']}" for f in fitur_ada]
    WARNA9 = ["#2563eb","#f59e0b","#10b981","#ef4444",
              "#8b5cf6","#ec4899","#06b6d4","#84cc16","#f97316"]
    x      = np.arange(len(fitur_ada))
    lebar  = 0.8 / max(n_kelas, 1)
    offset = -(n_kelas - 1) / 2 * lebar

    fig_gb, ax_gb = plt.subplots(figsize=(13, 4.8))
    for i, kls in enumerate(kelas_unik):
        vals = [float(prof.loc[kls, f]) for f in fitur_ada]
        ax_gb.bar(x + offset + i * lebar, vals,
                  width=lebar * 0.88, label=kls,
                  color=WARNA9[i % 9], alpha=0.88)

    # Garis pemisah MIPA vs Sosial
    mipa_idx   = [fitur_ada.index(f) for f in fitur_ada if f in FITUR_MIPA]
    sosial_idx = [fitur_ada.index(f) for f in fitur_ada if f in FITUR_SOSIAL]
    if mipa_idx and sosial_idx:
        split_x = max(mipa_idx) + 0.5
        ax_gb.axvline(split_x, color="#94a3b8", linewidth=1.5, linestyle="--")
        ax_gb.text(split_x - 0.15, prof.values.min() - 2,
                   "MIPA ←", fontsize=8, color="#64748b", ha="right")
        ax_gb.text(split_x + 0.15, prof.values.min() - 2,
                   "→ Sosial", fontsize=8, color="#64748b", ha="left")

    ax_gb.set_xticks(x)
    ax_gb.set_xticklabels(mapel_labels, fontsize=9, rotation=15, ha="right")
    ax_gb.set_ylabel("Rata-rata Nilai")
    rng = prof.values
    ax_gb.set_ylim(max(0, rng.min() - 8), min(100, rng.max() + 6))
    ax_gb.legend(frameon=False, fontsize=9, ncol=min(n_kelas, 5))
    ax_gb.spines[["top","right"]].set_visible(False)
    ax_gb.grid(axis="y", linestyle="--", alpha=0.2)
    fig_gb.tight_layout()
    st.pyplot(fig_gb, use_container_width=True)
    plt.close(fig_gb)
    st.divider()

    # ────────────────────────────────
    # 4. HEATMAP PROFIL KELAS
    # ────────────────────────────────
    bagian("🔥 Heatmap Profil Nilai per Kelas",
           "Warna lebih gelap = nilai lebih tinggi. "
           "Mudah melihat pola kekuatan mapel per kelas.")

    fig_hm, ax_hm = plt.subplots(
        figsize=(max(8, len(fitur_ada) * 1.1), max(3, n_kelas * 0.7)))
    mat = prof[fitur_ada].values
    im  = ax_hm.imshow(mat, cmap="YlOrRd", aspect="auto",
                       vmin=mat.min() - 2, vmax=mat.max() + 2)
    ax_hm.set_xticks(range(len(fitur_ada)))
    ax_hm.set_xticklabels(mapel_labels, rotation=25, ha="right", fontsize=9)
    ax_hm.set_yticks(range(n_kelas))
    ax_hm.set_yticklabels(kelas_unik, fontsize=10)
    for r in range(n_kelas):
        for c in range(len(fitur_ada)):
            v = mat[r, c]
            clr = "white" if v > (mat.max() + mat.min()) / 2 else "#0f172a"
            ax_hm.text(c, r, f"{v:.1f}", ha="center", va="center",
                       fontsize=8, color=clr, fontweight="bold")
    plt.colorbar(im, ax=ax_hm, label="Rata-rata Nilai", shrink=0.8)
    ax_hm.set_title("Heatmap Rata-rata Nilai Tiap Mapel per Kelas",
                    fontweight="bold", fontsize=11, color="#0f172a")
    fig_hm.tight_layout()
    st.pyplot(fig_hm, use_container_width=True)
    plt.close(fig_hm)
    st.divider()

    # ────────────────────────────────
    # 5. HYBRID K-MEANS PADA PROFIL KELAS
    # ────────────────────────────────
    bagian("🤖 Hybrid K-Means — Pengelompokan Profil Kelas",
           "Setiap kelas = 1 data point (vektor rata-rata nilai 8 mapel). "
           "Langkah 1: Hierarchical Clustering (Ward) tentukan centroid awal. "
           "Langkah 2: K-Means++ sempurnakan pengelompokan.")

    if n_kelas < 3:
        st.warning("Minimal 3 kelas untuk Hybrid K-Means. "
                   f"Saat ini hanya ada {n_kelas} kelas.")
        return

    # Normalisasi
    prof_arr    = prof[fitur_ada].values          # (n_kelas, n_fitur)
    scaler      = MinMaxScaler()
    prof_scaled = scaler.fit_transform(prof_arr)

    col_k, _ = st.columns([1, 2])
    with col_k:
        k = st.slider("Jumlah klaster kelas (k):",
                      min_value=2,
                      max_value=min(5, n_kelas - 1),
                      value=min(3, n_kelas - 1),
                      key="k_slider")

    # — Hierarchical → centroid awal
    hc       = AgglomerativeClustering(n_clusters=k, linkage="ward")
    lab_hc   = hc.fit_predict(prof_scaled)
    centroid0 = np.array([
        prof_scaled[lab_hc == ki].mean(axis=0) for ki in range(k)
    ])

    # — K-Means++ dengan centroid dari Hierarchical
    km     = KMeans(n_clusters=k, init=centroid0, n_init=1,
                    random_state=42, max_iter=300)
    lab_km = km.fit_predict(prof_scaled)

    # Tentukan karakter tiap klaster
    klaster_kar = {}
    for ki in range(k):
        idx_ki   = [i for i, l in enumerate(lab_km) if l == ki]
        avg_real = prof_arr[idx_ki].mean(axis=0)
        mipa_f   = [fitur_ada.index(f) for f in fitur_ada if f in FITUR_MIPA]
        sos_f    = [fitur_ada.index(f) for f in fitur_ada if f in FITUR_SOSIAL]
        avg_mipa_k   = avg_real[mipa_f].mean()   if mipa_f   else 0
        avg_sosial_k = avg_real[sos_f].mean()    if sos_f    else 0
        sel = avg_mipa_k - avg_sosial_k
        if   sel >  MARGIN: klaster_kar[ki] = ("🔬 MIPA / Eksakta",   "badge-mipa")
        elif sel < -MARGIN: klaster_kar[ki] = ("📚 Sosial / Bahasa", "badge-sosial")
        else:               klaster_kar[ki] = ("⚖️  Berimbang",       "badge-imb")

    # — Tabel hasil klaster
    hasil_kelas = []
    for i, kls in enumerate(kelas_unik):
        ki  = lab_km[i]
        kar = klaster_kar[ki][0]
        hasil_kelas.append({
            "Kelas":              kls,
            "Klaster":            f"Klaster {ki+1}",
            "Kecenderungan":      kar,
            **{MAPEL_INFO[f]['label']: round(prof.loc[kls, f], 2)
               for f in fitur_ada},
        })
    df_hasil = pd.DataFrame(hasil_kelas)
    st.dataframe(df_hasil, use_container_width=True, hide_index=True)
    st.caption(
        f"ℹ️ Hybrid K-Means (k={k}): Hierarchical Ward → centroid awal → K-Means++. "
        "Setiap baris = profil satu kelas."
    )
    st.divider()

    # ────────────────────────────────
    # 6. DENDROGRAM
    # ────────────────────────────────
    bagian("🌳 Dendrogram Hierarchical Clustering (Ward)",
           "Tahap 1 dari Hybrid K-Means. Kelas yang bergabung lebih rendah = "
           "profil nilai lebih mirip. Garis merah = batas pemisah klaster.")

    Z_kelas    = linkage(prof_scaled, method="ward")
    clr_thresh = 0.7 * float(Z_kelas[:, 2].max())

    fig_d, ax_d = plt.subplots(figsize=(max(8, n_kelas * 1.5), 5))
    dendrogram(Z_kelas, labels=kelas_unik, ax=ax_d,
               leaf_rotation=0, leaf_font_size=11,
               color_threshold=clr_thresh,
               above_threshold_color="#94a3b8")
    ax_d.axhline(clr_thresh, color="#ef4444", linewidth=1.2,
                 linestyle="--", label="Batas klaster (threshold)")
    ax_d.set_title(
        "Hierarchical Clustering (Ward) — Profil Rata-rata Nilai Antar Kelas",
        fontweight="bold", fontsize=11, color="#0f172a")
    ax_d.set_ylabel("Jarak Ward (perbedaan profil nilai)")
    ax_d.legend(frameon=False, fontsize=9)
    ax_d.spines[["top","right"]].set_visible(False)
    fig_d.tight_layout()
    st.pyplot(fig_d, use_container_width=True)
    plt.close(fig_d)
    st.caption(
        "Kelas yang berada dalam satu cabang di bawah garis merah "
        "memiliki profil mata pelajaran yang serupa dan dikelompokkan dalam klaster yang sama."
    )
    st.divider()

    # ────────────────────────────────
    # 7. RADAR CHART PER KLASTER
    # ────────────────────────────────
    bagian("🕸️ Radar Chart: Profil Mapel per Klaster Kelas",
           "Perbandingan kekuatan tiap mata pelajaran antar klaster kelas.")

    cats_r = [f"{MAPEL_INFO[f]['ikon']} {MAPEL_INFO[f]['label']}" for f in fitur_ada]
    vals_klaster, lbl_klaster, clr_klaster = [], [], []
    for ki in range(k):
        idx_ki   = [i for i, l in enumerate(lab_km) if l == ki]
        avg_r    = prof_arr[idx_ki].mean(axis=0).tolist()
        kelas_in = ", ".join(kelas_unik[i] for i in idx_ki)
        kar, _   = klaster_kar[ki]
        vals_klaster.append(avg_r)
        lbl_klaster.append(f"Klaster {ki+1} ({kelas_in}): {kar}")
        clr_klaster.append(WARNA_KLASTER[ki % len(WARNA_KLASTER)])

    col_r, col_leg = st.columns([2, 1])
    with col_r:
        fig_r, ax_r = plt.subplots(figsize=(6, 6), subplot_kw=dict(polar=True))
        radar_chart(ax_r, cats_r, vals_klaster, lbl_klaster, clr_klaster)
        st.pyplot(fig_r, use_container_width=True)
        plt.close(fig_r)
    with col_leg:
        st.markdown("**Kelas per Klaster:**")
        for ki in range(k):
            idx_ki   = [i for i, l in enumerate(lab_km) if l == ki]
            kelas_in = ", ".join(kelas_unik[i] for i in idx_ki)
            kar, badge = klaster_kar[ki]
            st.markdown(f"""
            <div style="margin-bottom:.7rem">
              <span style="display:inline-block;width:12px;height:12px;
                border-radius:50%;background:{clr_klaster[ki]};
                margin-right:.4rem"></span>
              <strong>Klaster {ki+1}</strong><br>
              <span style="font-size:.85rem;color:#475569">{kelas_in}</span><br>
              <span class="{badge}">{kar}</span>
            </div>""", unsafe_allow_html=True)
    st.divider()

    # ────────────────────────────────
    # 8. DOWNLOAD EXCEL
    # ────────────────────────────────
    bagian("📥 Download Hasil Analisis")

    st.download_button(
        "⬇️ Unduh Hasil Analisis (Excel)",
        data=ke_excel(**{
            "Mapel Tertinggi per Kelas": df_ring,
            "Klaster Kelas":            df_hasil,
            "Profil Rata-rata Kelas":   prof.reset_index(),
        }),
        file_name="Analisis_Mapel_Kelas.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True
    )


if __name__ == "__main__":
    main()
