---
name: messaging-dashboard
description: Tarik data Superset bisnis Messaging ke CSV, hitung KPI, kelola target sales, dan tulis insight. Pakai untuk refresh data, laporan revenue, OS invoice, number of account, actual vs target.
version: 0.1.0
author: wade
license: proprietary
platforms: [windows]
required_environment_variables:
  - name: SUPERSET_URL
    prompt: "URL Superset"
  - name: SUPERSET_USER
    prompt: "User akun layanan Superset"
  - name: SUPERSET_PASSWORD
    prompt: "Password akun layanan Superset"
  - name: DASH_DATA_DIR
    prompt: "Folder data CSV, contoh D:\\MagangHub\\Agent\\dashboard-agent\\data"
metadata:
  hermes:
    tags: [aptana, dashboard, superset, csv]
---

# Messaging Dashboard

## When to Use
Permintaan soal data bisnis Messaging: refresh data, revenue, invoice, OS invoice, jumlah akun, actual vs target, target sales, atau laporan.

## Quick Reference
Jalankan perintah di bawah apa adanya. Jangan memakai python bawaan sistem.

1. Refresh semua dataset:
   D:/MagangHub/Agent/dashboard-agent/.venv/Scripts/python.exe ${HERMES_SKILL_DIR}/scripts/sync.py
2. Refresh satu dataset (revenue_invoice, os_invoice, atau client_account):
   D:/MagangHub/Agent/dashboard-agent/.venv/Scripts/python.exe ${HERMES_SKILL_DIR}/scripts/sync.py revenue_invoice
3. KPI dalam JSON (bulan format YYYY-MM, sales opsional):
   D:/MagangHub/Agent/dashboard-agent/.venv/Scripts/python.exe ${HERMES_SKILL_DIR}/scripts/metrics.py --month 2026-12
4. Lihat target:
   D:/MagangHub/Agent/dashboard-agent/.venv/Scripts/python.exe ${HERMES_SKILL_DIR}/scripts/target.py list --month 2026-12
5. Ubah target (hanya setelah user membalas ya):
   D:/MagangHub/Agent/dashboard-agent/.venv/Scripts/python.exe ${HERMES_SKILL_DIR}/scripts/target.py set --month 2026-12 --sales Lenny --target 150000000 --by <nama pengirim>

## Procedure
Laporan atau pertanyaan angka:
1. Kalau user minta data terbaru, jalankan sync dulu.
2. Jalankan metrics.py untuk bulan yang diminta (default bulan berjalan).
3. Jawab hanya dari JSON hasil metrics.py.
4. Insight maksimal 5 poin: perubahan revenue vs bulan lalu, sales dengan progress di bawah 70%, OS invoice overdue lebih dari 30 hari terbesar, akun baru atau hilang, dan isi "warnings".
5. Format rupiah: 1,2 M untuk miliar, 350 jt untuk juta.

Ubah target:
1. Jalankan target.py list untuk bulan itu.
2. Tampilkan nilai lama dan nilai baru, tunggu user membalas "ya".
3. Baru jalankan target.py set.

## Pitfalls
1. Jangan menghitung, menjumlah, atau membulatkan ulang angka sendiri. Semua angka dari output script.
2. Jangan membaca, menampilkan, atau menulis isi file .env atau kredensial apa pun.
3. Jangan mengedit file di DASH_DATA_DIR secara langsung, termasuk dengan Excel atau perintah terminal.
4. Kalau sync gagal, laporkan pesan error apa adanya. Ulangi paling banyak satu kali.
5. target_source selain "manual" berarti target mengikuti bulan sebelumnya. Sebutkan ini di laporan.

## Verification
Setelah sync, pastikan JSON output berstatus "success" untuk setiap dataset sebelum melanjutkan ke laporan.