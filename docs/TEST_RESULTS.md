# Hasil Pengujian

Tanggal: 30 November – 1 Desember 2026. Scope kumulatif: factory, konfigurasi,
lifecycle SQLite, startup lokal, skema database dan model OOP. Belum mencakup
service, CRUD/API inventaris, UI atau Docker.

## Phase 2 — Setup aplikasi

Scope: factory, konfigurasi, lifecycle SQLite dan startup lokal. Belum
mencakup tabel bisnis, CRUD/API inventaris, UI atau Docker.

## Environment

Windows, Python 3.12.4, Flask 3.1.2, pytest 8.4.2, virtualenv `.venv`.
Dependency langsung dipin pada requirements.txt. `pip check`: No broken
requirements found. Database test menggunakan tmp_path, bukan data pengguna.

## Perintah yang dijalankan

```powershell
py -0p
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest tests/test_setup.py -v
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m pip check
```

RED sebelum implementasi: 4 failed, 5 errors, karena modul app/run belum ada.
pytest berhasil mengumpulkan sembilan kasus; ini bukan kegagalan instalasi.
GREEN setelah implementasi: **9 passed in 2.50s**, exit code 0, tanpa warning.

| Kasus | Expected | Actual | Status |
|---|---|---|---|
| Override config sebelum init | Hanya path test dibuat; nested parent terbentuk | Sesuai; SELECT 1 dan row bernama terbaca | PASS |
| Environment per factory | Masing-masing path environment dipakai, debug off | Sesuai pada dua factory | PASS |
| Teardown normal | Koneksi tidak dapat digunakan setelah context | ProgrammingError closed | PASS |
| Teardown exception | Koneksi tetap ditutup | ProgrammingError closed | PASS |
| Dua aplikasi | Koneksi/file/data terisolasi | Marker app pertama tidak ada di app kedua | PASS |
| Init berulang | Data commit tidak hilang | Marker42 terbaca pada koneksi baru | PASS |
| Foreign key tiap koneksi | Orphan insert ditolak | IntegrityError pada dua koneksi baru | PASS |
| Transaksi belum commit | Teardown tidak menyimpan write | Count marker0 pada koneksi baru | PASS |
| Import run.py | Tidak membuat database atau menjalankan server | Subprocess selesai; direktori database tidak dibuat | PASS |

## Smoke HTTP nyata

Skrip Python melalui PowerShell membuka subprocess `[sys.executable, 'run.py']`
dengan INVENTORY_DATABASE ke TemporaryDirectory di
`%LOCALAPPDATA%/Temp/opencode`. Sebelum start, port 5000 diperiksa dapat dibind.
Skrip menunggu HTTP dengan deadline 15 detik dan timeout request 1 detik.

Hasil aktual:
- Flask mendengarkan `http://127.0.0.1:5000`, debug off.
- GET / menghasilkan HTTP 404, sesuai karena belum ada route halaman.
- File SQLite sementara terbentuk.
- Proses server milik smoke dihentikan dalam finally; database sementara dibersihkan.

HTTP 404 ini membuktikan startup server, bukan keberhasilan UI/API inventaris.

## Review dan keterbatasan

Review independen dicoba kembali, tetapi tool subagent mengembalikan
`Permission denied: subagent`. Review akhir dilakukan sendiri oleh implementer
berdasarkan template requesting-code-review: scope, konfigurasi sebelum I/O,
ownership koneksi, mode transaksi eksplisit, teardown tanpa commit, serta test
riil tanpa mock. Tidak ditemukan blocker pada scope Phase 2. Ini bukan review
independen, dan keterbatasan tersebut telah disetujui untuk eksekusi oleh pengguna.

Repository Git diinisialisasi setelah verifikasi Phase 2. Tiga commit milestone
dibuat sesuai urutan pengerjaan nyata, lalu dipush ke
`https://github.com/maudiaputri15-droid/kompre-inventory.git` pada 1 Desember 2026:

- `9f997f9` — chore: inisialisasi struktur proyek
- `20f6224` — docs: tambahkan analisis dan perencanaan Phase 1
- `4a30ddb` — feat: siapkan fondasi aplikasi Flask dan koneksi SQLite

Push diverifikasi melalui GitHub API: ketiga commit tampil dengan author
`maudiaputri15-droid`. Commit berikutnya dibuat setiap phase selesai dan
diverifikasi. Docker belum diperiksa.

## Phase 3 — Skema database

Implementasi: `SCHEMA` di `app/database/db.py`, dijalankan idempoten oleh
`init_db()`. Tabel `items` dan `transactions` beserta NOT NULL, CHECK tipe/rentang,
nama non-kosong, panjang teks, FK `ON DELETE RESTRICT`, dan index item_id.

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_database.py -v
.\.venv\Scripts\python.exe -m pytest -q
```

RED: **37 failed** karena `items`/`transactions` belum ada (`no such table`),
bukan karena error tooling. GREEN setelah implementasi: seluruh suite
**46 passed in 3.76s**, exit code 0.

| Kasus | Expected | Actual | Status |
|---|---|---|---|
| Tabel, kolom, index | items/transactions lengkap; index item_id ada | Sesuai | PASS |
| Round-trip valid | Nilai tersimpan dengan tipe benar | Sesuai | PASS |
| Default field opsional | description/category `''`, stok/minimum `0` | Sesuai | PASS |
| Item tidak valid (19 kasus) | IntegrityError; tidak ada row | Sesuai | PASS |
| Transaksi tidak valid (11 kasus) | IntegrityError; tidak ada row | Sesuai | PASS |
| Item tidak ada pada FK | IntegrityError | Sesuai | PASS |
| Hapus item ber-riwayat | IntegrityError; item/riwayat utuh | Sesuai | PASS |
| Hapus item tanpa riwayat | Sukses | Sesuai | PASS |
| Init ulang | Data inventaris tidak hilang | Sesuai | PASS |

Keterbatasan: belum ada mekanisme migrasi versi skema; `IF NOT EXISTS` hanya
aman untuk database baru. Validasi aplikasi tetap wajib menolak boolean,
string angka, dan float sebelum binding—CHECK database tidak membedakan
boolean dari integer. Kode status HTTP dan API menjadi scope Phase 6.

## Phase 4 — Model OOP

Implementasi: `Barang` (validasi, stok read-only, `tambah_stok`,
`kurangi_stok`, `is_low_stock`, `to_dict`), `Transaksi` beserta
`TransaksiMasuk`/`TransaksiKeluar`, helper validasi dan exception domain.

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_models.py -q
.\.venv\Scripts\python.exe -m pytest -q
```

RED: **62 failed** karena modul `app.models` belum ada. GREEN: **62 passed**;
seluruh suite **108 passed in 4.38s**, exit code 0.

| Kasus | Expected | Actual | Status |
|---|---|---|---|
| Normalisasi nama/kategori | Trim spasi tepi | Sesuai | PASS |
| Default field opsional | Deskripsi/kategori `''`, stok 0, id None | Sesuai | PASS |
| Data barang tidak valid (27 kasus) | ValidationError dengan field tepat | Sesuai | PASS |
| Stok read-only | Assignment dari luar gagal | AttributeError | PASS |
| Tambah/kurangi stok | Nilai berubah sesuai operasi | Sesuai | PASS |
| Batas stok | 1.000.000 diterima; lebih ditolak | Sesuai | PASS |
| Stok tidak cukup | InsufficientStockError; stok tetap | Sesuai | PASS |
| Low stock | `<=` termasuk 0/0 | Sesuai | PASS |
| `to_dict` | Schema API; tidak membocorkan `_stock` | Sesuai | PASS |
| Base `proses()` | NotImplementedError | Sesuai | PASS |
| IN/OUT polymorphic | Satu loop, efek berbeda | Sesuai | PASS |
| Quantity/notes transaksi tidak valid | ValidationError; stok tetap | Sesuai | PASS |

Keterbatasan: model belum terhubung ke database atau service; pemetaan exception
ke HTTP dan transaksi database menjadi Phase 5–6.

## Menjalankan setup lokal

```powershell
.\.venv\Scripts\python.exe run.py
```

Default membuat `data/inventory.db`. Untuk lokasi lain, sebelum menjalankan:

```powershell
$env:INVENTORY_DATABASE = "C:\lokasi\inventory.db"
```

Gunakan path absolut untuk lokasi yang tidak bergantung working directory.
Server tetap berjalan sampai Ctrl+C; halaman / masih 404 pada fase ini.
Untuk menjalankan test ulang: `.\.venv\Scripts\python.exe -m pytest -v`.
