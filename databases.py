import mysql.connector
import numpy as np
import pandas as pd
import random

# 1. KONEKSI KE XAMPP (Default bawaan XAMPP: user 'root', password kosong)
conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password=""
)
cursor = conn.cursor()

# 2. MEMBUAT DATABASE & TABEL
cursor.execute("CREATE DATABASE IF NOT EXISTS db_cbt_sman3")
cursor.execute("USE db_cbt_sman3")

# Hapus tabel jika sudah ada (biar bisa di-run berulang kali tanpa error)
cursor.execute("DROP TABLE IF EXISTS nilai_historis")

# Membuat struktur tabel dengan 21 Kolom Nilai + Identitas
tabel_query = """
CREATE TABLE nilai_historis (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nis VARCHAR(10),
    nama_siswa VARCHAR(100),
    tugas_mat_wajib INT, uts_mat_wajib INT, uas_mat_wajib INT,
    tugas_mat_minat INT, uts_mat_minat INT, uas_mat_minat INT,
    tugas_fisika INT, uts_fisika INT, uas_fisika INT,
    tugas_kimia INT, uts_kimia INT, uas_kimia INT,
    tugas_biologi INT, uts_biologi INT, uas_biologi INT,
    tugas_bindo INT, uts_bindo INT, uas_bindo INT,
    tugas_bing INT, uts_bing INT, uas_bing INT
)
"""
cursor.execute(tabel_query)

# 3. GENERATE DATA DUMMY 700 SISWA
np.random.seed(42)
n_students = 700
data_insert = []

for i in range(1, n_students + 1):
    nis = str(26000 + i)
    nama = f"Siswa {i}"
    
    # Fungsi kecil untuk membuat nilai Tugas, UTS, UAS agar natural (ada variasi naik/turun)
    def gen_nilai(base_score):
        tugas = int(np.clip(np.random.normal(base_score + 5, 5), 50, 100)) # Tugas biasanya lebih tinggi
        uts = int(np.clip(np.random.normal(base_score, 8), 40, 100))
        uas = int(np.clip(np.random.normal(base_score - 2, 10), 30, 100)) # UAS biasanya lebih susah
        return tugas, uts, uas

    # Acak base score (Eksakta vs Bahasa vs Campuran) agar klasterisasi nanti tetap bekerja
    if i <= 280: # Anak condong Eksakta
        m_w = gen_nilai(85); m_m = gen_nilai(85); fis = gen_nilai(85); kim = gen_nilai(82); bio = gen_nilai(80)
        bin = gen_nilai(70); big = gen_nilai(70)
    elif i <= 490: # Anak condong Bahasa
        m_w = gen_nilai(70); m_m = gen_nilai(65); fis = gen_nilai(65); kim = gen_nilai(65); bio = gen_nilai(70)
        bin = gen_nilai(88); big = gen_nilai(88)
    else: # Campuran
        m_w = gen_nilai(78); m_m = gen_nilai(78); fis = gen_nilai(78); kim = gen_nilai(78); bio = gen_nilai(78)
        bin = gen_nilai(78); big = gen_nilai(78)

    row = (nis, nama, 
           m_w[0], m_w[1], m_w[2], m_m[0], m_m[1], m_m[2], 
           fis[0], fis[1], fis[2], kim[0], kim[1], kim[2], 
           bio[0], bio[1], bio[2], bin[0], bin[1], bin[2], 
           big[0], big[1], big[2])
    data_insert.append(row)

# 4. MEMASUKKAN DATA KE DATABASE XAMPP
insert_query = """
INSERT INTO nilai_historis (
    nis, nama_siswa, 
    tugas_mat_wajib, uts_mat_wajib, uas_mat_wajib,
    tugas_mat_minat, uts_mat_minat, uas_mat_minat,
    tugas_fisika, uts_fisika, uas_fisika,
    tugas_kimia, uts_kimia, uas_kimia,
    tugas_biologi, uts_biologi, uas_biologi,
    tugas_bindo, uts_bindo, uas_bindo,
    tugas_bing, uts_bing, uas_bing
) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
"""
cursor.executemany(insert_query, data_insert)
conn.commit()

print(f"Sukses! {cursor.rowcount} data siswa berhasil dimasukkan ke database XAMPP 'db_cbt_sman3'.")

cursor.close()
conn.close()