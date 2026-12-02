"""core_sistem.py
Logika inti DSS Pemetaan Minat Siswa - SMAN 3 Bontang

File ini TIDAK mengandung kode Streamlit.
Import file ini dari app_tampilan.py:
    from core_sistem import *

Dependensi:
    pip install pandas numpy scikit-learn matplotlib openpyxl xlrd mysql-connector-python
"""
from __future__ import annotations

import csv
import difflib
import io
import os
import re
from types import SimpleNamespace

from collections import Counter

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.decomposition import PCA
from scipy.cluster.hierarchy import linkage
from sklearn.metrics import (adjusted_rand_score, calinski_harabasz_score, davies_bouldin_score,
                             normalized_mutual_info_score, silhouette_samples, silhouette_score)
from sklearn.preprocessing import MinMaxScaler

try:
    import mysql.connector
    _MYSQL_OK = True
except ImportError:
    _MYSQL_OK = False


# BAGIAN 1: AKUISISI DATA OTOMATIS
# ============================================================
# ------------------------------------------------------------------
# DEFINISI MATA PELAJARAN
# ------------------------------------------------------------------
MAPEL = {
    "na_agama": ("Pendidikan Agama dan Budi Pekerti", ["agama", "budi", "pekerti"]),
    "na_pancasila": ("Pendidikan Pancasila", ["pancasila"]),
    "na_indo": ("Bahasa Indonesia", ["indonesia", "bindo", "bindonesia"]),
    "na_ing": ("Bahasa Inggris", ["inggris", "english", "binggris"]),
    "na_mat": ("Matematika", ["matematika", "mtk", "math", "maths"]),
    "na_bio": ("Biologi", ["biologi", "biology"]),
    "na_fis": ("Fisika", ["fisika", "physics"]),
    "na_kim": ("Kimia", ["kimia", "chemistry"]),
    "na_geo": ("Geografi", ["geografi", "geography"]),
    "na_sej": ("Sejarah", ["sejarah", "history"]),
    "na_sos": ("Sosiologi", ["sosiologi", "sociology"]),
    "na_eko": ("Ekonomi", ["ekonomi", "economics", "economy"]),
    "na_pjok": ("Pendidikan Jasmani Olahraga dan Kesehatan", ["jasmani", "olahraga", "pjok"]),
    "na_seni": ("Seni Budaya dan Prakarya", ["seni", "budaya", "prakarya"]),
    "na_info": ("Informatika", ["informatika", "informatik"]),
}
JUMLAH_MAPEL = len(MAPEL)        # penelitian memakai 15 mata pelajaran wajib
SEMESTER_BAWAAN = (1, 2)         # nilai akhir fitur = rata-rata Semester 1 dan 2


# kata yang dibuang sebelum mencocokkan nama kolom
_STOP = {
    "nilai", "na", "akhir", "rapor", "raport", "nr", "sem", "semester",
    "ganjil", "genap", "smt", "kelas", "x", "xi", "xii", "mapel", "mata",
    "pelajaran", "pel", "bahasa", "b", "ujian", "pengetahuan",
    "keterampilan", "kkm",
}
_AGREGAT = {
    "rata", "ratarata", "jumlah", "total", "ranking", "rank", "peringkat",
    "predikat", "keterangan", "no", "nomor", "absen", "urut", "max", "min",
    "maksimum", "minimum",
}
_FOOTER = ("rata", "jumlah", "total", "maksimum", "minimum", "tertinggi",
           "terendah", "keterangan")


# ------------------------------------------------------------------
# HASIL AKUISISI
# ------------------------------------------------------------------
def AkuisisiResult(df, fitur, label, mode, laporan=None, peringatan=None, meta=None, tabel=None):
    """Hasil akuisisi. Memakai SimpleNamespace (bukan dataclass) agar aman di-cache
    Streamlit pada skrip tunggal: df, fitur, label, mode, laporan, peringatan, meta, tabel."""
    return SimpleNamespace(df=df, fitur=fitur, label=label, mode=mode,
                           laporan=laporan or [], peringatan=peringatan or [],
                           meta=meta or {}, tabel=tabel)


# ------------------------------------------------------------------
# UTILITAS TEKS
# ------------------------------------------------------------------
def _norm(x) -> str:
    return " ".join(re.sub(r"[^a-z0-9]+", " ", str(x).lower()).split())


def _tokens(x) -> list:
    return _norm(x).split()


def _core(tokens) -> list:
    return [t for t in tokens if t not in _STOP and not t.isdigit()]


def _cocok_mapel(tokens):
    core = _core(tokens)
    for key, (_, kw) in MAPEL.items():
        if any(t in kw for t in core):
            return key
    for key, (_, kw) in MAPEL.items():          # salah ketik ringan
        panjang = [w for w in kw if len(w) >= 5]
        for t in core:
            if len(t) >= 5 and difflib.get_close_matches(t, panjang, n=1, cutoff=0.82):
                return key
    return None


def _kode_langsung(nama_kolom):
    """Kolom yang sudah memakai kode baku (mis. 'na_mat' dari tabel MySQL) dipetakan langsung,
    tanpa pencocokan teks, supaya data hasil simpan ke database terbaca utuh 15 mata pelajaran."""
    k = re.sub(r"\s+", "", str(nama_kolom).strip().lower())
    return k if k in MAPEL else None


def _is_nisn(tokens) -> bool:
    return ("nisn" in tokens or "nis" in tokens
            or ("nomor" in tokens and "induk" in tokens))


def _is_agregat(tokens) -> bool:
    return any(t in _AGREGAT for t in tokens)


def _unikkan(nama) -> list:
    hitung, hasil = {}, []
    for n in nama:
        hitung[n] = hitung.get(n, 0) + 1
        hasil.append(n if hitung[n] == 1 else f"{n}_{hitung[n]}")
    return hasil


# ------------------------------------------------------------------
# UTILITAS ANGKA
# ------------------------------------------------------------------
def _bersih(s: pd.Series) -> pd.Series:
    if pd.api.types.is_numeric_dtype(s):
        return s
    return s.astype(object).where(s.notna(), np.nan).replace(r"^\s*$", np.nan, regex=True)


def _ke_angka(s: pd.Series) -> pd.Series:
    s = _bersih(s)
    if pd.api.types.is_numeric_dtype(s):
        return pd.to_numeric(s, errors="coerce")
    t = s.astype(str).str.replace(r"\s+", "", regex=True).str.replace("%", "", regex=False)
    t = t.str.replace(",", ".", regex=False)
    return pd.to_numeric(t, errors="coerce")


def _rasio_angka(s: pd.Series) -> float:
    s = _bersih(s)
    nn = int(s.notna().sum())
    if nn == 0:
        return 0.0
    return float(_ke_angka(s).notna().sum()) / nn


def _mirip_nomor_urut(angka: pd.Series) -> bool:
    v = angka.dropna()
    return len(v) > 2 and float((v.diff().dropna() == 1).mean()) > 0.95


def _baris_penomoran(row) -> bool:
    """True bila baris hanya berisi angka bulat yang naik terus (penomoran kolom template)."""
    nilai = []
    for v in row:
        if v is None or (isinstance(v, float) and np.isnan(v)):
            continue
        if isinstance(v, str) and not v.strip():
            continue
        a = pd.to_numeric(str(v).strip().replace(",", "."), errors="coerce")
        if pd.isna(a):
            return False
        nilai.append(float(a))
    if len(nilai) < 6:
        return False
    return bool((np.diff(nilai) > 0).all() and all(x.is_integer() for x in nilai))


def _teks(s: pd.Series) -> pd.Series:
    """Teks bersih; nilai kosong menjadi NaN (bukan None / 'nan')."""
    def f(v):
        if pd.isna(v):
            return np.nan
        t = str(v).strip()
        return t if t else np.nan
    return s.map(f)


# ------------------------------------------------------------------
# INTI: TABEL (SUDAH BER-HEADER) -> DATA STANDAR
# ------------------------------------------------------------------
def proses_tabel(df: pd.DataFrame, sumber: str = "file", tambahan: dict | None = None,
                 semester=None):
    df = df.copy()
    kolom = [str(c).strip() if str(c).strip().lower() not in ("", "nan", "none")
             else f"kolom_{i}" for i, c in enumerate(df.columns)]
    df.columns = _unikkan(kolom)
    df = df.apply(_bersih)
    df = df.dropna(axis=0, how="all").dropna(axis=1, how="all").reset_index(drop=True)
    if df.empty:
        raise ValueError("Tabel kosong: tidak ada baris data yang terbaca.")

    peringatan, laporan = [], []
    n_awal = len(df)

    # baris penomoran kolom pada template (1,2,3,... / nomor kolom) bukan data siswa
    mask_no = df.apply(_baris_penomoran, axis=1)
    n_no = int(mask_no.sum())
    if n_no:
        df = df[~mask_no].reset_index(drop=True)
        peringatan.append(f"{n_no} baris penomoran kolom pada template dibuang (bukan data siswa).")

    # --- identitas -------------------------------------------------
    kol_nisn = kol_nama = kol_kelas = None
    for c in df.columns:
        t = _tokens(c)
        if kol_nisn is None and _is_nisn(t):
            kol_nisn = c
        elif kol_nama is None and "nama" in t:
            kol_nama = c
        elif (kol_kelas is None and any(x in t for x in ("kelas", "class", "rombel", "cls", "ruang"))
              and _rasio_angka(df[c]) < 0.5):
            kol_kelas = c

    # --- mata pelajaran --------------------------------------------
    kandidat = {}
    for c in df.columns:
        if c in (kol_nisn, kol_nama):
            continue
        tok = _tokens(c)
        if set(tok) & _EXCL_KOLOM or "pilihan" in tok or "mulok" in tok:
            continue
        key = _kode_langsung(c) or _cocok_mapel(tok)
        if key and _rasio_angka(df[c]) >= 0.5:
            kandidat.setdefault(key, []).append(c)

    # filter semester (hanya bila nama kolom memuat penanda semester)
    sem_dipilih = sorted({int(s) for s in semester}) if semester else list(SEMESTER_BAWAAN)
    if sem_dipilih and kandidat:
        ada_tag = any(_sem_dari_tokens(_tokens(c)) is not None for cs in kandidat.values() for c in cs)
        if ada_tag:
            baru = {}
            for key, cs in kandidat.items():
                pilih = [c for c in cs if _sem_dari_tokens(_tokens(c)) in sem_dipilih]
                # Jika sumber bukan template semester, pertahankan kolom tanpa tag semester.
                if not pilih:
                    pilih = [c for c in cs if _sem_dari_tokens(_tokens(c)) is None]
                if pilih:
                    baru[key] = pilih
            if not baru:
                raise ValueError("Tidak ada kolom nilai untuk semester "
                                 + ", ".join(map(str, sem_dipilih)) + ". Pilih semester lain.")
            kandidat = baru
            ada_di_file = {_sem_dari_tokens(_tokens(c)) for cs in baru.values() for c in cs} - {None}
            tidak_ada = [x for x in sem_dipilih if x not in ada_di_file]
            if tidak_ada:
                peringatan.append("Semester " + ", ".join(map(str, tidak_ada))
                                  + " dipilih tetapi tidak ditemukan pada file; nilai memakai semester "
                                  + ", ".join(map(str, sorted(ada_di_file))) + " saja.")
        else:
            peringatan.append("Nama kolom tidak memuat penanda semester, sehingga pilihan semester tidak berlaku. "
                              "Kolom yang cocok dirata-ratakan apa adanya.")

    dipilih_manual = set()
    for key, cols in (tambahan or {}).items():       # koreksi manual opsional dari pengguna
        cols = [c for c in cols if c in df.columns and c not in (kol_nisn, kol_nama)]
        if key in MAPEL and cols:
            kandidat[key] = cols
            dipilih_manual.add(key)

    sumber_kolom = {}
    if len(kandidat) >= 2:
        mode = "mapel"
        fitur = [k for k in MAPEL if k in kandidat]
        label = {k: MAPEL[k][0] for k in fitur}
        sumber_kolom = {k: kandidat[k] for k in fitur}
        hilang = [MAPEL[k][0] for k in MAPEL if k not in kandidat]
        if hilang:
            peringatan.append(
                "Mata pelajaran tidak ditemukan: " + ", ".join(hilang)
                + f". Analisis memakai {len(fitur)} mata pelajaran yang tersedia."
            )
            for nama in hilang:
                laporan.append({"Mata Pelajaran": nama, "Kolom Sumber": "-",
                                "Perlakuan": "Tidak ditemukan di file"})
    else:
        mode = "generik"
        fitur, label = [], {}
        for c in df.columns:
            if c in (kol_nisn, kol_nama):
                continue
            if _is_agregat(_tokens(c)) or _rasio_angka(df[c]) < 0.8:
                continue
            if _mirip_nomor_urut(_ke_angka(df[c])):
                continue
            key = f"f{len(fitur) + 1}"
            fitur.append(key)
            label[key] = str(c)
            sumber_kolom[key] = [c]
        if len(fitur) < 2:
            raise ValueError(
                "Tidak ditemukan kolom nilai. Pastikan file memiliki minimal 2 "
                "kolom angka (nilai mata pelajaran)."
            )
        peringatan.append(
            "Nama kolom mata pelajaran tidak dikenali, sistem memakai semua "
            f"kolom angka ({len(fitur)} kolom) dalam mode generik."
        )

    # --- bangun fitur (rata-rata bila kolom ganda, mis. Sem 1 & 2) ---
    std = pd.DataFrame(index=df.index)
    total_parsial = 0
    for key in fitur:
        cols = sumber_kolom[key]
        num = pd.concat([_ke_angka(df[c]) for c in cols], axis=1)
        if len(cols) > 1:
            parsial = int(((num.notna().sum(axis=1) < len(cols)) & (num.notna().sum(axis=1) > 0)).sum())
            total_parsial += parsial
            if parsial:
                peringatan.append(f"{label[key]}: {parsial} siswa hanya punya sebagian nilai semester; "
                                  "rata-rata dihitung dari nilai yang tersedia.")
        std[key] = num.mean(axis=1, skipna=True).round(2)
        laporan.append({
            "Mata Pelajaran": label[key],
            "Kolom Sumber": ", ".join(map(str, cols)),
            "Perlakuan": ("Dipilih manual; " if key in dipilih_manual else "")
                         + (f"Rata-rata {len(cols)} kolom" if len(cols) > 1 else "Dipakai langsung"),
        })

    luar = (std < 0) | (std > 100)
    n_luar = int(luar.sum().sum())
    if n_luar:
        peringatan.append(f"{n_luar} nilai di luar rentang 0-100 dianggap kosong.")
        std = std.mask(luar)

    # --- identitas ---------------------------------------------------
    ident = pd.DataFrame(index=df.index)
    if kol_nisn:
        ident["nisn"] = _teks(df[kol_nisn]).map(
            lambda v: v if pd.isna(v) else re.sub(r"\.0$", "", v))
    if kol_nama:
        ident["nama_siswa"] = _teks(df[kol_nama])
    if kol_kelas:
        ident["kelas"] = _teks(df[kol_kelas])
    hasil = pd.concat([ident, std], axis=1)

    # --- bersihkan baris --------------------------------------------
    n_rekap = 0
    if kol_nama:
        mask = hasil["nama_siswa"].fillna("").str.lower().map(
            lambda v: any(w in v for w in _FOOTER))
        n_rekap = int(mask.sum())
        hasil = hasil[~mask]
    if n_rekap:
        peringatan.append(f"{n_rekap} baris rekap (rata-rata/jumlah) dibuang.")

    n0 = len(hasil)
    hasil = hasil.dropna(subset=fitur, how="all")
    hasil = hasil[hasil[fitur].isna().mean(axis=1) <= 0.5]
    n_dibuang = n_awal - n_no - len(hasil) - n_rekap
    if n_dibuang > 0:
        peringatan.append(f"{n_dibuang} baris dibuang karena nilai kosong/tidak lengkap.")

    n_kosong = int(hasil[fitur].isna().sum().sum())
    if n_kosong:
        peringatan.append(f"{n_kosong} nilai kosong dipertahankan apa adanya. Cara penanganannya dipilih pada "
                          "Data Preparation (Handling Missing Value).")

    if "nisn" in hasil.columns:
        dup = int(hasil["nisn"].notna().mul(hasil["nisn"].duplicated()).sum())
        if dup:
            hasil = hasil[~(hasil["nisn"].notna() & hasil["nisn"].duplicated())]
            peringatan.append(f"{dup} baris duplikat NISN dibuang.")

    hasil = hasil.reset_index(drop=True)
    if "nama_siswa" not in hasil.columns:
        hasil.insert(0, "nama_siswa", [f"Siswa {i + 1:03d}" for i in range(len(hasil))])
        peringatan.append("Kolom nama tidak ditemukan, siswa diberi nomor urut.")
    else:
        kosong = hasil["nama_siswa"].isna()
        hasil.loc[kosong, "nama_siswa"] = [f"Siswa {i + 1:03d}" for i in hasil.index[kosong]]

    if len(hasil) < 3:
        raise ValueError("Data valid kurang dari 3 baris, analisis klaster tidak dapat dijalankan.")

    meta = {"sumber": sumber, "mode": mode, "baris_awal": n_awal,
            "baris_akhir": len(hasil), "nilai_kosong": n_kosong,
            "anomali_rentang": n_luar, "semester_parsial": total_parsial,
            "baris_hampir_kosong_dibuang": max(n_dibuang, 0),
            "sumber_kolom": {label[k]: [str(x) for x in sumber_kolom[k]] for k in fitur},
            "kolom_nisn": kol_nisn, "kolom_nama": kol_nama,
            "semester": sem_dipilih, "baris_penomoran_dibuang": n_no,
            "lengkap": bool(mode == "mapel" and len(fitur) == JUMLAH_MAPEL)}
    return AkuisisiResult(hasil, fitur, label, mode, laporan, peringatan, meta, tabel=df)


# ------------------------------------------------------------------
# FILE MENTAH -> TABEL BER-HEADER
# ------------------------------------------------------------------
_SEM_TOK = re.compile(r"^(?:sem|semester|smt)(\d+)$")
_KATA_SEM = ("sem", "semester", "smt")
# kolom ringkasan yang bukan nilai per semester (rata-rata, nilai ijazah, dll.)
_EXCL_KOLOM = {"rt", "ijazah", "rata", "ratarata", "skl", "tna"}


def _sem_dari_tokens(tokens):
    """['sem','1'] / ['sem1'] -> 1, selain itu None."""
    for i, t in enumerate(tokens):
        m = _SEM_TOK.match(t)
        if m:
            return int(m.group(1))
        if t in _KATA_SEM and i + 1 < len(tokens) and tokens[i + 1].isdigit():
            return int(tokens[i + 1])
    return None


def _sem_label(v):
    """Sel label semester murni ('SEM 1', 'Semester 2') -> nomor; selain itu None."""
    if not isinstance(v, str):
        return None
    t = _tokens(v)
    return _sem_dari_tokens(t) if len(t) in (1, 2) else None


def _siapkan_header(raw: pd.DataFrame):
    raw = raw.dropna(how="all").dropna(axis=1, how="all").reset_index(drop=True)
    if raw.empty:
        raise ValueError("Sheet kosong.")
    best_i, best_s = 0, -1
    for i in range(min(25, len(raw))):
        s = 0
        for v in raw.iloc[i]:
            if isinstance(v, str):
                t = _tokens(v)
                if _cocok_mapel(t) or _is_nisn(t) or "nama" in t:
                    s += 1
        if s > best_s:
            best_i, best_s = i, s
    h = best_i if best_s > 0 else 0

    cur = [v if isinstance(v, str) and v.strip() else None for v in raw.iloc[h]]

    # Kolom identitas (NAMA/NISN/KELAS) sering berada di baris judul yang lebih atas
    # (sel digabung vertikal); ambil dari baris di atas header terdekat.
    for i in range(h - 1, max(-1, h - 5), -1):
        for c, v in enumerate(raw.iloc[i]):
            if cur[c] is None and isinstance(v, str) and v.strip():
                t = _tokens(v)
                if _is_nisn(t) or "nama" in t or any(x in t for x in ("kelas", "class", "rombel", "cls")):
                    cur[c] = v

    mulai = h + 1
    ada_sem_bawah = False
    # Template 2 baris: baris mapel (sel digabung) lalu baris label SEM 1..SEM 6 di bawahnya
    if h + 1 < len(raw):
        bawah = list(raw.iloc[h + 1])
        sem_bawah = [_sem_label(v) for v in bawah]
        if sum(s is not None for s in sem_bawah) >= 2:
            ada_sem_bawah = True
            last, isi = None, []
            for v in cur:
                last = v if v else last
                isi.append(last)
            nama = []
            for i, (s, b) in enumerate(zip(sem_bawah, bawah)):
                teks_b = b.strip() if isinstance(b, str) and b.strip() else None
                if s is not None and isi[i]:
                    nama.append(f"{isi[i]} SEM {s}")
                elif cur[i] is None and teks_b and isi[i]:
                    nama.append(f"{isi[i]} {teks_b}")          # mis. 'IPA Biologi RT'
                else:
                    nama.append(cur[i] or f"kolom_{i}")
            mulai = h + 2

    # Header dua tingkat, mis. baris atas "SEM 1" / "SEM 2" (semester di atas mapel)
    if not ada_sem_bawah:
        if h > 0:
            prev = [v if isinstance(v, str) and v.strip() else None for v in raw.iloc[h - 1]]
            uniq = {v for v in prev if v}
            if len(uniq) >= 2 and any(
                {"sem", "semester", "ganjil", "genap", "smt"} & set(_tokens(v)) for v in uniq
            ):
                last, isi = None, []
                for v in prev:
                    last = v if v else last
                    isi.append(last)
                cur = [f"{p} {c}" if (p and c) else c for p, c in zip(isi, cur)]
        nama = [c if c else f"kolom_{i}" for i, c in enumerate(cur)]

    tabel = raw.iloc[mulai:].reset_index(drop=True)
    tabel.columns = _unikkan(nama)
    return tabel, h


def _baca_csv(data: bytes) -> pd.DataFrame:
    txt = None
    for enc in ("utf-8-sig", "latin-1"):
        try:
            txt = data.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    try:
        dialect = csv.Sniffer().sniff(txt[:4096], delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    rows = list(csv.reader(io.StringIO(txt), dialect))
    if not rows:
        raise ValueError("File CSV kosong.")
    lebar = max(len(r) for r in rows)
    rows = [r + [None] * (lebar - len(r)) for r in rows]
    return pd.DataFrame(rows, dtype=object)


def akuisisi_file(data: bytes, nama: str, semester=None) -> AkuisisiResult:
    ext = nama.lower().rsplit(".", 1)[-1] if "." in nama else ""
    if ext == "csv":
        mentah = {"csv": _baca_csv(data)}
    elif ext in ("xlsx", "xlsm", "xls"):
        mentah = pd.read_excel(io.BytesIO(data), sheet_name=None, header=None, dtype=object)
    else:
        raise ValueError("Format file tidak didukung. Gunakan .xlsx, .xls, atau .csv.")

    terbaik, galat = None, []
    for nm, raw in mentah.items():
        try:
            tabel, h = _siapkan_header(raw)
            res = proses_tabel(tabel, f"file:{nama}", semester=semester)
            res.meta["sheet"] = str(nm)
            res.meta["baris_header"] = h + 1
        except Exception as e:                      # sheet ini tidak layak
            galat.append(f"{nm}: {e}")
            continue
        skor = (res.mode == "mapel", len(res.fitur), len(res.df))
        if terbaik is None or skor > terbaik[0]:
            terbaik = (skor, res)
    if terbaik is None:
        raise ValueError("Tidak ada sheet yang dapat dibaca. " + " | ".join(galat))
    return terbaik[1]


def akuisisi_dataframe(df: pd.DataFrame, sumber: str = "database") -> AkuisisiResult:
    return proses_tabel(df, sumber)


# ------------------------------------------------------------------
# BANYAK FILE (satu file per kelas/rombel) -> satu dataset gabungan
# ------------------------------------------------------------------
def tebak_kelas(nama_file: str) -> str:
    """Tebak label kelas dari nama file, mis. 'nilai_XII_A.xlsx' -> 'XII A'; bila gagal pakai nama file."""
    dasar = re.sub(r"\.[A-Za-z0-9]+$", "", str(nama_file)).upper()
    m = re.search(r"(?<![A-Z])(XII|XI|X)[\s_\-]*([A-Z]+[\s_\-]*\d*|\d+)", dasar)
    if m:
        return re.sub(r"[\s_\-]+", " ", m.group(0)).strip()
    return re.sub(r"[_\-]+", " ", str(nama_file)).strip()


def akuisisi_banyak_file(data_list: list, nama_list: list, semester=SEMESTER_BAWAAN) -> AkuisisiResult:
    """Baca beberapa file (satu per kelas), beri label kelas, lalu gabungkan.
    Hanya mata pelajaran yang ada di SEMUA file yang dipakai, supaya kolom tiap kelas setara."""
    daftar, nama_ok, gagal = [], [], []
    for data, nama in zip(data_list, nama_list):
        try:
            res = akuisisi_file(data, nama, semester)
        except Exception as e:
            gagal.append(f"{nama}: {e}")
            continue
        if res.mode != "mapel":
            gagal.append(f"{nama}: nama mata pelajaran tidak dikenali (mode generik tidak dipakai untuk penggabungan).")
            continue
        tebakan = tebak_kelas(nama)
        if "kelas" not in res.df.columns:
            res.df["kelas"] = tebakan
        else:
            res.df["kelas"] = res.df["kelas"].fillna(tebakan)
        daftar.append(res)
        nama_ok.append(nama)
    if not daftar:
        raise ValueError("Tidak ada file yang berhasil dibaca. " + " | ".join(gagal))

    bersama = [k for k in MAPEL if all(k in r.fitur for r in daftar)]
    peringatan = [f"File gagal dibaca: {g}" for g in gagal]
    ringkasan = []
    for res, nama in zip(daftar, nama_ok):
        kurang = [MAPEL[k][0] for k in MAPEL if k not in res.fitur]
        if kurang:
            peringatan.append(f"{nama}: mata pelajaran tidak ditemukan ({', '.join(kurang)}); "
                              "dikeluarkan dari data gabungan untuk semua kelas.")
        peringatan += [f"{nama}: {p}" for p in res.peringatan]
        ringkasan.append({"File": nama, "Kelas": ", ".join(sorted(res.df["kelas"].dropna().astype(str).unique())),
                          "Siswa valid": len(res.df), "Baris awal": res.meta.get("baris_awal"),
                          "Mapel terdeteksi": len(res.fitur)})
    kelas_file = [r["Kelas"] for r in ringkasan]
    kembar = sorted({k for k in kelas_file if kelas_file.count(k) > 1})
    if kembar:
        peringatan.append("Label kelas sama pada lebih dari satu file: " + ", ".join(kembar)
                          + ". Ubah nama file agar tiap kelas terbedakan.")

    ident = [c for c in ("nisn", "nama_siswa", "kelas") if any(c in r.df.columns for r in daftar)]
    gabung = pd.concat([r.df.reindex(columns=ident + bersama) for r in daftar], ignore_index=True)
    if "nisn" in gabung.columns:
        dup = gabung["nisn"].notna() & gabung["nisn"].duplicated()
        if dup.any():
            peringatan.append(f"{int(dup.sum())} baris dengan NISN yang sama pada file berbeda dibuang (dipakai yang pertama).")
            gabung = gabung[~dup].reset_index(drop=True)
    label = {k: MAPEL[k][0] for k in bersama}
    sem = sorted({int(x) for x in semester}) if semester else list(SEMESTER_BAWAAN)
    laporan = [{"Mata Pelajaran": label[k], "Kolom Sumber": f"{len(daftar)} file",
                "Perlakuan": "Rata-rata semester " + ", ".join(map(str, sem))} for k in bersama]
    peringatan.append(f"{len(daftar)} file digabung: {len(gabung)} siswa dari {len(set(gabung['kelas']))} kelas.")
    meta = {"sumber": "gabungan " + str(len(daftar)) + " file", "mode": "mapel",
            "baris_awal": int(sum(r.meta.get("baris_awal", 0) for r in daftar)), "baris_akhir": len(gabung),
            "nilai_kosong": int(sum(r.meta.get("nilai_kosong", 0) for r in daftar)),
            "anomali_rentang": int(sum(r.meta.get("anomali_rentang", 0) for r in daftar)),
            "semester_parsial": int(sum(r.meta.get("semester_parsial", 0) for r in daftar)),
            "baris_hampir_kosong_dibuang": int(sum(r.meta.get("baris_hampir_kosong_dibuang", 0) for r in daftar)),
            "semester": sem, "lengkap": len(bersama) == JUMLAH_MAPEL, "per_file": ringkasan,
            "sheet": "-", "baris_header": "-"}
    return AkuisisiResult(gabung, bersama, label, "mapel", laporan, peringatan, meta, tabel=daftar[0].tabel)


# ------------------------------------------------------------------
# NILAI KOSONG (Handling Missing Value) DAN CONTOH FEATURE ENGINEERING
# ------------------------------------------------------------------
METODE_KOSONG = ("rata-rata", "median", "hapus")


def ringkas_kosong(df: pd.DataFrame, fitur: list, label: dict) -> pd.DataFrame:
    """Jumlah dan persentase nilai kosong per mata pelajaran."""
    n = max(len(df), 1)
    jml = df[fitur].isna().sum()
    return pd.DataFrame({"Mata Pelajaran": [label.get(f, f) for f in fitur],
                         "Jumlah Kosong": jml.values.astype(int),
                         "Persen Kosong": (jml.values / n * 100).round(1)})


def siswa_kosong(df: pd.DataFrame, fitur: list, label: dict) -> pd.DataFrame:
    """Daftar siswa yang punya nilai kosong beserta mata pelajarannya."""
    m = df[fitur].isna()
    baris = []
    for i in m.index[m.any(axis=1)]:
        baris.append({
            "Siswa": df.at[i, "nama_siswa"] if "nama_siswa" in df.columns else f"Siswa {i + 1}",
            "Kelas": df.at[i, "kelas"] if "kelas" in df.columns else "-",
            "Mata Pelajaran Kosong": ", ".join(label.get(f, f) for f in fitur if m.at[i, f]),
        })
    return pd.DataFrame(baris, columns=["Siswa", "Kelas", "Mata Pelajaran Kosong"])


def tangani_nilai_kosong(df: pd.DataFrame, fitur: list, metode: str = "rata-rata"):
    """
    Menangani nilai kosong pada kolom fitur.
      rata-rata : isi dengan rata-rata mata pelajaran (bawaan)
      median    : isi dengan median mata pelajaran
      hapus     : buang siswa yang punya nilai kosong
    Kembali (data_baru, info). Rata-rata dan median dihitung dari data yang diberikan.
    """
    if metode not in METODE_KOSONG:
        raise ValueError(f"Metode penanganan tidak dikenal: {metode}")
    d = df.copy()
    kosong = d[fitur].isna()
    baris_kosong = kosong.any(axis=1)
    info = {"metode": metode, "sel_kosong": int(kosong.sum().sum()),
            "baris_terdampak": int(baris_kosong.sum()), "baris_dihapus": 0, "pengisi": {}}
    if info["sel_kosong"] == 0:
        return d.reset_index(drop=True), info
    if metode == "hapus":
        d = d[~baris_kosong]
        info["baris_dihapus"] = int(baris_kosong.sum())
    else:
        pengisi = (d[fitur].mean() if metode == "rata-rata" else d[fitur].median()).round(2)
        info["pengisi"] = {k: float(v) for k, v in pengisi.items() if kosong[k].any() and pd.notna(v)}
        d[fitur] = d[fitur].fillna(pengisi)
        sisa = d[fitur].isna().any(axis=1)      # kolom yang seluruhnya kosong tidak bisa diisi
        if sisa.any():
            info["baris_dihapus"] = int(sisa.sum())
            d = d[~sisa]
    return d.reset_index(drop=True), info


def contoh_feature_engineering(akui, nisn):
    """Satu siswa: nilai mentah per semester -> rata-rata (variabel input). None bila tidak tersedia."""
    tabel = getattr(akui, "tabel", None)
    sumber = akui.meta.get("sumber_kolom")
    kn = akui.meta.get("kolom_nisn")
    if tabel is None or not sumber or not kn or kn not in tabel.columns or not nisn:
        return None
    kunci = _teks(tabel[kn]).map(lambda v: v if pd.isna(v) else re.sub(r"\.0$", "", v))
    cocok = tabel[kunci == str(nisn)]
    if cocok.empty:
        return None
    r = cocok.iloc[0]
    baris = []
    for lab, cols in sumber.items():
        nilai = [_ke_angka(pd.Series([r[c]])).iloc[0] if c in tabel.columns else np.nan for c in cols]
        ada = [v for v in nilai if pd.notna(v)]
        baris.append({"Mata Pelajaran": lab,
                      "Kolom Sumber": ", ".join(cols),
                      "Nilai Mentah": " | ".join("kosong" if pd.isna(v) else f"{v:g}" for v in nilai),
                      "Variabel Input (rata-rata)": round(float(np.mean(ada)), 2) if ada else np.nan})
    return pd.DataFrame(baris)


def kolom_tidak_dipakai(akui) -> list:
    """Kolom pada tabel mentah yang tidak menjadi variabel input maupun identitas."""
    tabel = getattr(akui, "tabel", None)
    sumber = akui.meta.get("sumber_kolom")
    if tabel is None or not sumber:
        return []
    dipakai = {c for cols in sumber.values() for c in cols}
    identitas = {akui.meta.get("kolom_nisn"), akui.meta.get("kolom_nama")}
    return [str(c) for c in tabel.columns if c not in dipakai and c not in identitas]


# ------------------------------------------------------------------
# MYSQL (XAMPP)
# ------------------------------------------------------------------
def muat_dari_mysql():
    """Kembalikan (DataFrame, None) bila sukses atau (None, pesan_error)."""
    conn = None
    try:
        import mysql.connector
        conn = mysql.connector.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", ""),
            database=os.getenv("DB_NAME", "db_cbt_sman3"),
        )
        tabel = os.getenv("DB_TABLE", "nilai_kelas_10")
        cur = conn.cursor()
        cur.execute(f"SELECT * FROM `{tabel}`")
        kolom = [d[0] for d in cur.description]
        df = pd.DataFrame(cur.fetchall(), columns=kolom)
        return df, None
    except Exception as e:
        return None, str(e)
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


# ============================================================
# BAGIAN 2: PIPELINE ANALISIS & TABEL UAT
# ============================================================
K_MAKS = 8
RUANG = {
    "penuh": "Seluruh fitur ternormalisasi",
    "pca": "PCA 2 dimensi",
}


def _urutkan_label(lab: np.ndarray, rata: np.ndarray) -> np.ndarray:
    """Urutkan label berdasarkan rerata nilai klaster agar konsisten dibaca."""
    ids = list(np.unique(lab))
    urut = sorted(ids, key=lambda c: -float(rata[lab == c].mean()))
    peta = {c: i for i, c in enumerate(urut)}
    return np.array([peta[x] for x in lab])


def _metrik_h(X: np.ndarray, lab: np.ndarray) -> dict:
    n_k = len(set(lab))
    if n_k < 2 or n_k >= len(X):
        return {"silhouette": np.nan, "davies_bouldin": np.nan, "calinski_harabasz": np.nan}
    return {
        "silhouette": float(silhouette_score(X, lab)),
        "davies_bouldin": float(davies_bouldin_score(X, lab)),
        "calinski_harabasz": float(calinski_harabasz_score(X, lab)),
    }


def rincian_silhouette(X: np.ndarray, lab: np.ndarray) -> pd.DataFrame:
    """
    Silhouette dihitung langkah demi langkah (tanpa sklearn) agar bisa ditunjukkan di aplikasi.
    Untuk tiap siswa i:
      a(i) = rata-rata jarak Euclidean ke siswa lain di klaster yang sama
      b(i) = rata-rata jarak ke klaster lain terdekat (nilai terkecil dari semua klaster lain)
      s(i) = (b - a) / max(a, b)      ; s = 0 bila klaster hanya berisi satu siswa
    Silhouette Score = rata-rata s(i) semua siswa.
    """
    X = np.asarray(X, dtype=float)
    lab = np.asarray(lab)
    D = np.sqrt(((X[:, None, :] - X[None, :, :]) ** 2).sum(axis=2))
    ids = list(np.unique(lab))
    baris = []
    for i in range(len(X)):
        sendiri = lab[i]
        sama = (lab == sendiri)
        sama[i] = False
        a = float(D[i, sama].mean()) if sama.any() else 0.0
        rata_lain = {c: float(D[i, lab == c].mean()) for c in ids if c != sendiri}
        c_dekat = min(rata_lain, key=rata_lain.get)
        b = rata_lain[c_dekat]
        s = 0.0 if not sama.any() else (b - a) / max(a, b)
        baris.append({"idx": i, "klaster": int(sendiri), "a": a, "klaster_tetangga": int(c_dekat), "b": b, "s": s})
    return pd.DataFrame(baris)


def _wcss(X: np.ndarray, lab: np.ndarray) -> float:
    return float(sum(((X[lab == c] - X[lab == c].mean(axis=0)) ** 2).sum() for c in np.unique(lab)))


def _titik_siku(ks, ys) -> int:
    ks, ys = np.asarray(ks, float), np.asarray(ys, float)
    if len(ks) < 3:
        return int(ks[0])
    x = (ks - ks[0]) / (ks[-1] - ks[0])
    y = (ys - ys.min()) / (ys.max() - ys.min() + 1e-12)
    garis = y[0] + (y[-1] - y[0]) * x
    return int(ks[int(np.argmax(garis - y))])


def _siapkan_ruang(df: pd.DataFrame, fitur: list, ruang: str):
    scaled = MinMaxScaler().fit_transform(df[fitur].astype(float))
    pca = PCA(n_components=2, random_state=42)
    data_pca = pca.fit_transform(scaled)
    return scaled, pca, data_pca, (scaled if ruang == "penuh" else data_pca)


def _label_dua_algoritma(data: np.ndarray, k: int, rata: np.ndarray):
    """K-Means++ dan Hierarchical Ward dijalankan terpisah, tanpa pertukaran centroid."""
    lab_km = KMeans(n_clusters=k, init="k-means++", n_init=10, random_state=42).fit_predict(data)
    lab_hc = AgglomerativeClustering(n_clusters=k, linkage="ward").fit_predict(data)
    return _urutkan_label(lab_km, rata), _urutkan_label(lab_hc, rata)


# ------------------------------------------------------------------
# SOROTAN DESKRIPTIF: mapel yang relatif tinggi / rendah terhadap rata-rata seluruh siswa
# ------------------------------------------------------------------
AMBANG_Z = 0.5              # mapel dianggap relatif tinggi/rendah bila selisihnya >= 0,5 simpangan baku (SD)
TOP_SOROTAN = 3             # jumlah mapel relatif tinggi / rendah yang ditampilkan


def _skor_z(rata: pd.Series, pop_mean: pd.Series, pop_std: pd.Series) -> pd.Series:
    """Selisih terhadap rata-rata seluruh siswa dalam satuan SD, supaya mapel dengan sebaran berbeda sebanding."""
    sd = pop_std.replace(0, np.nan)
    return ((rata - pop_mean) / sd).fillna(0.0)


def _sorotan_dari_z(z: pd.Series, ambang: float = AMBANG_Z):
    """Skor-z per mapel -> (mapel relatif tinggi, mapel relatif rendah). Murni deskripsi pola nilai."""
    tinggi = list(z[z >= ambang].sort_values(ascending=False).index[:TOP_SOROTAN])
    rendah = list(z[z <= -ambang].sort_values().index[:TOP_SOROTAN])
    return tinggi, rendah


def evaluasi_rentang_k(df: pd.DataFrame, fitur: list, ruang: str = "penuh", k_maks: int = K_MAKS) -> dict:
    """Evaluasi K untuk K-Means++ dan Ward secara independen."""
    n = len(df)
    if n < 3:
        raise ValueError("Minimal 3 siswa diperlukan.")
    scaled, _, _, data = _siapkan_ruang(df, fitur, ruang)
    rata = df[fitur].astype(float).mean(axis=1).values
    Z = linkage(data, method="ward")
    baris = []
    for kk in range(2, min(k_maks, n - 1) + 1):
        km, hc = _label_dua_algoritma(data, kk, rata)
        mk, mh = _metrik_h(data, km), _metrik_h(data, hc)
        baris.append({
            "K": kk,
            "Silhouette K-Means": round(mk["silhouette"], 4),
            "DBI K-Means": round(mk["davies_bouldin"], 4),
            "CH K-Means": round(mk["calinski_harabasz"], 2),
            "Inertia K-Means": round(_wcss(data, km), 4),
            "Silhouette Hierarchical": round(mh["silhouette"], 4),
            "DBI Hierarchical": round(mh["davies_bouldin"], 4),
            "CH Hierarchical": round(mh["calinski_harabasz"], 2),
            "Lompatan Dendrogram": round(float(Z[-(kk - 1), 2] - Z[-kk, 2]), 4),
            "Klaster Terkecil K-Means": int(np.bincount(km).min()),
            "Klaster Terkecil Hierarchical": int(np.bincount(hc).min()),
        })
    tab = pd.DataFrame(baris)
    suara = {
        "Elbow K-Means (Inertia)": _titik_siku(tab["K"], tab["Inertia K-Means"]),
        "Silhouette K-Means": int(tab.loc[tab["Silhouette K-Means"].idxmax(), "K"]),
        "DBI K-Means": int(tab.loc[tab["DBI K-Means"].idxmin(), "K"]),
        "CH K-Means": int(tab.loc[tab["CH K-Means"].idxmax(), "K"]),
        "Silhouette Hierarchical": int(tab.loc[tab["Silhouette Hierarchical"].idxmax(), "K"]),
        "DBI Hierarchical": int(tab.loc[tab["DBI Hierarchical"].idxmin(), "K"]),
        "CH Hierarchical": int(tab.loc[tab["CH Hierarchical"].idxmax(), "K"]),
        "Dendrogram Ward": int(tab.loc[tab["Lompatan Dendrogram"].idxmax(), "K"]),
    }
    hitung = Counter(suara.values())
    puncak = max(hitung.values())
    seri = [kk for kk, v in hitung.items() if v == puncak]
    sil_k = tab.set_index("K")["Silhouette K-Means"]
    k_rek = int(sorted(seri, key=lambda kk: (-sil_k[kk], kk))[0])
    return {"tabel": tab, "Z": Z, "k_rekomendasi": k_rek,
            "suara": pd.DataFrame({"Metode": list(suara), "K terbaik": list(suara.values())})}


def jalankan_analisis(df: pd.DataFrame, fitur: list, label: dict, k: int,
                      ruang: str = "penuh", ambang: float = AMBANG_Z) -> dict:
    """
    K-Means++ dan Hierarchical Ward dijalankan terpisah (tanpa pertukaran centroid), lalu dibandingkan.
    ambang : batas skor-z (satuan SD) agar sebuah mapel disebut 'relatif tinggi / rendah' dibanding seluruh siswa.
    """
    n = len(df)
    if len(fitur) < 2:
        raise ValueError("Minimal 2 variabel nilai diperlukan.")
    if n <= k:
        raise ValueError(f"Jumlah siswa ({n}) harus lebih besar dari jumlah klaster K ({k}).")
    X = df[fitur].astype(float)
    rata = X.mean(axis=1).values
    scaled, pca, data_pca, data = _siapkan_ruang(df, fitur, ruang)
    lab_km, lab_hc = _label_dua_algoritma(data, k, rata)
    if len(set(lab_km)) < 2 or len(set(lab_hc)) < 2:
        raise ValueError("Salah satu algoritma hanya menghasilkan satu klaster.")

    mk, mh = _metrik_h(data, lab_km), _metrik_h(data, lab_hc)
    mkp, mhp = _metrik_h(scaled, lab_km), _metrik_h(scaled, lab_hc)
    mk_pca, mh_pca = _metrik_h(data_pca, lab_km), _metrik_h(data_pca, lab_hc)
    metrik = {
        "sil_kmeans": mk["silhouette"], "dbi_kmeans": mk["davies_bouldin"], "ch_kmeans": mk["calinski_harabasz"],
        "sil_hier": mh["silhouette"], "dbi_hier": mh["davies_bouldin"], "ch_hier": mh["calinski_harabasz"],
    }
    bandingan = pd.DataFrame([
        {"Metode": "K-Means++", "Silhouette": mk["silhouette"], "Davies-Bouldin": mk["davies_bouldin"],
         "Calinski-Harabasz": mk["calinski_harabasz"], "Silhouette (fitur penuh)": mkp["silhouette"],
         "Davies-Bouldin (fitur penuh)": mkp["davies_bouldin"]},
        {"Metode": "Hierarchical (Ward)", "Silhouette": mh["silhouette"], "Davies-Bouldin": mh["davies_bouldin"],
         "Calinski-Harabasz": mh["calinski_harabasz"], "Silhouette (fitur penuh)": mhp["silhouette"],
         "Davies-Bouldin (fitur penuh)": mhp["davies_bouldin"]},
    ])
    kesepakatan = {"ari_kmeans_hierarchical": float(adjusted_rand_score(lab_km, lab_hc))}

    hasil = df.copy()
    hasil["Klaster_ID"] = lab_km          # kolom utama merujuk K-Means++
    hasil["Klaster_KMeans"] = lab_km
    hasil["Klaster_Hierarchical"] = lab_hc
    pop_mean, pop_std = X.mean(), X.std(ddof=0)

    def nama_z(z, kodes):
        return ", ".join(f"{label[c]} ({z[c]:+.1f} SD)" for c in kodes)

    def bangun_profil(label_anggota):
        """Profil dihitung per algoritma karena anggota klasternya dapat berbeda."""
        rata_klaster = df.assign(_klaster=label_anggota).groupby("_klaster")[fitur].mean()
        rata_klaster.index.name = "Klaster"
        profil = rata_klaster.round(2)
        profil.columns = [label[c] for c in fitur]
        ids = sorted(rata_klaster.index)
        urut_tingkat = rata_klaster.mean(axis=1).sort_values(ascending=False).index.tolist()
        tingkat = {cid: ("Relatif tinggi" if i == 0 else ("Relatif rendah" if i == len(ids) - 1 else "Menengah"))
                   for i, cid in enumerate(urut_tingkat)}
        ciri_tinggi, ciri_rendah = {}, {}
        for cid, baris in rata_klaster.iterrows():
            z = _skor_z(baris, pop_mean, pop_std)
            tinggi, rendah = _sorotan_dari_z(z, ambang)
            ciri_tinggi[cid] = nama_z(z, tinggi) if tinggi else "-"
            ciri_rendah[cid] = nama_z(z, rendah) if rendah else "-"
        profil.insert(0, "Mapel Relatif Tinggi", [ciri_tinggi[x] for x in profil.index])
        profil.insert(1, "Mapel Relatif Rendah", [ciri_rendah[x] for x in profil.index])
        profil.insert(2, "Tingkat Capaian", [tingkat[x] for x in profil.index])
        profil.insert(3, "Jumlah Siswa", pd.Series(label_anggota).value_counts().reindex(profil.index).values)
        profil_rel = ((rata_klaster - pop_mean) / pop_std.replace(0, np.nan)).round(2).fillna(0.0)
        profil_rel.columns = [label[c] for c in fitur]
        return profil, profil_rel, tingkat, ciri_tinggi

    profil, profil_rel, tingkat, ciri_km = bangun_profil(lab_km)
    profil_hier, profil_hier_rel, tingkat_hier, ciri_hc = bangun_profil(lab_hc)
    hasil["Tingkat_Klaster_KMeans"] = hasil["Klaster_KMeans"].map(tingkat)
    hasil["Tingkat_Klaster_Hierarchical"] = hasil["Klaster_Hierarchical"].map(tingkat_hier)

    # Sorotan per siswa: skor-z tiap mapel terhadap rata-rata seluruh siswa (deskriptif)
    Zs = ((X - pop_mean) / pop_std.replace(0, np.nan)).fillna(0.0)
    sor = [_sorotan_dari_z(Zs.iloc[i], ambang) for i in range(n)]
    hasil["Mapel_Relatif_Tinggi_Siswa"] = [nama_z(Zs.iloc[i], r[0]) or "-" for i, r in enumerate(sor)]
    hasil["Mapel_Relatif_Rendah_Siswa"] = [nama_z(Zs.iloc[i], r[1]) or "-" for i, r in enumerate(sor)]
    hasil["Catatan_Interpretasi"] = ("Label klaster menggambarkan kemiripan pola nilai dalam data yang dianalisis; "
                                     "bukan penetapan minat, bakat, atau kemampuan siswa.")

    ev = evaluasi_rentang_k(df, fitur, ruang=ruang)
    sil_sampel = silhouette_samples(data, lab_km)
    sil_sampel_hier = silhouette_samples(data, lab_hc)

    return {
        "k": k, "fitur": fitur, "label": label, "n": n, "ruang": ruang, "ambang": ambang,
        "data_pca": data_pca, "pca": pca,
        "lab_kmeans": lab_km, "lab_hierarchical": lab_hc,
        "metrik": metrik, "metrik_kmeans": mk, "metrik_hierarchical": mh,
        "metrik_penuh": {"sil_kmeans": mkp["silhouette"], "dbi_kmeans": mkp["davies_bouldin"],
                         "sil_hierarchical": mhp["silhouette"], "dbi_hierarchical": mhp["davies_bouldin"]},
        "metrik_pca": {"sil_kmeans": mk_pca["silhouette"], "dbi_kmeans": mk_pca["davies_bouldin"],
                       "sil_hierarchical": mh_pca["silhouette"], "dbi_hierarchical": mh_pca["davies_bouldin"]},
        "bandingan": bandingan, "kesepakatan": kesepakatan,
        "sil_sampel": sil_sampel, "sil_sampel_hier": sil_sampel_hier, "data_klaster": data,
        "saran_k": ev["tabel"], "suara_k": ev["suara"],
        "k_rekomendasi": ev["k_rekomendasi"], "Z": ev["Z"],
        "profil": profil, "profil_relatif": profil_rel,
        "profil_hierarchical": profil_hier, "profil_hierarchical_relatif": profil_hier_rel,
        "hasil": hasil,
    }


def hitung_pca(df: pd.DataFrame, fitur: list):
    """Normalisasi MinMax + PCA 2 dimensi (tahap Reduksi Dimensi, belum ada klaster)."""
    scaled = MinMaxScaler().fit_transform(df[fitur].astype(float))
    pca = PCA(n_components=2, random_state=42)
    return scaled, pca, pca.fit_transform(scaled)


# ------------------------------------------------------------------
# REPLIKASI PER KELAS
# ------------------------------------------------------------------
def replikasi_per_kelas(df: pd.DataFrame, fitur: list, k: int, kolom_kelas: str = "kelas",
                        ruang: str = "penuh") -> dict:
    """Jalankan pipeline yang SAMA (Min-Max, K-Means++, Ward, metrik) pada tiap kelas secara terpisah,
    lalu pada gabungan seluruh kelas. Kelas lain hanya pembanding konsistensi pola; K tidak disetel ulang.

    Kembali: {'tabel': ringkasan per kelas, 'per_k': {kelas: tabel metrik per K},
              'keterkaitan': kedekatan klaster dengan label kelas pada data gabungan}"""
    if kolom_kelas not in df.columns:
        raise ValueError("Data tidak memiliki kolom kelas.")
    kelompok = [(str(nm), g.reset_index(drop=True)) for nm, g in df.groupby(kolom_kelas, sort=True)]
    baris, per_k, dilewati = [], {}, []
    gabungan = [("Gabungan semua kelas", df.reset_index(drop=True))] if len(kelompok) > 1 else []
    for nama, g in kelompok + gabungan:
        n = len(g)
        if n <= k or n < 4:
            dilewati.append(f"{nama} ({n} siswa)")
            continue
        _, _, _, data = _siapkan_ruang(g, fitur, ruang)
        rata = g[fitur].astype(float).mean(axis=1).values
        lab_km, lab_hc = _label_dua_algoritma(data, k, rata)
        mk, mh = _metrik_h(data, lab_km), _metrik_h(data, lab_hc)
        ev = evaluasi_rentang_k(g, fitur, ruang=ruang)
        per_k[nama] = ev["tabel"]
        menang = int(mk["silhouette"] > mh["silhouette"]) + int(mk["davies_bouldin"] < mh["davies_bouldin"]) \
            + int(mk["calinski_harabasz"] > mh["calinski_harabasz"])
        tk = ev["tabel"].set_index("K")
        baris.append({
            "Kelompok": nama, "Siswa": n,
            "Silhouette K-Means++": round(mk["silhouette"], 4), "Silhouette Ward": round(mh["silhouette"], 4),
            "DBI K-Means++": round(mk["davies_bouldin"], 4), "DBI Ward": round(mh["davies_bouldin"], 4),
            "CH K-Means++": round(mk["calinski_harabasz"], 2), "CH Ward": round(mh["calinski_harabasz"], 2),
            "ARI K-Means++ vs Ward": round(float(adjusted_rand_score(lab_km, lab_hc)), 4),
            "Metrik dimenangkan K-Means++ (dari 3)": menang,
            "K Silhouette tertinggi (K-Means++)": int(tk["Silhouette K-Means"].idxmax()),
            "K saran sistem": int(ev["k_rekomendasi"]),
        })
    if not baris:
        raise ValueError("Tidak ada kelas dengan jumlah siswa cukup untuk dijalankan pada K = " + str(k)
                         + (". Dilewati: " + ", ".join(dilewati) if dilewati else "."))

    keterkaitan = None
    if len(kelompok) > 1 and len(df) > k:
        g = df.reset_index(drop=True)
        _, _, _, data = _siapkan_ruang(g, fitur, ruang)
        lab_km, lab_hc = _label_dua_algoritma(data, k, g[fitur].astype(float).mean(axis=1).values)
        kls = g[kolom_kelas].astype(str).values
        keterkaitan = pd.DataFrame([
            {"Algoritma": nm, "ARI terhadap label kelas": round(float(adjusted_rand_score(kls, lb)), 4),
             "NMI terhadap label kelas": round(float(normalized_mutual_info_score(kls, lb)), 4)}
            for nm, lb in [("K-Means++", lab_km), ("Hierarchical Ward", lab_hc)]])
    return {"tabel": pd.DataFrame(baris), "per_k": per_k, "keterkaitan": keterkaitan, "dilewati": dilewati}
