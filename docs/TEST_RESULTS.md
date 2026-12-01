# Hasil Pengujian

Tanggal: 30 November – 1 Desember 2026. Scope kumulatif: factory, konfigurasi,
lifecycle SQLite, startup lokal, skema database, model OOP, service inventaris,
REST API JSON, frontend Fetch API, penanganan error, pengujian lengkap, serta
Docker dengan persistensi SQLite.

## Phase 2 — Setup aplikasi

Scope: factory, konfigurasi, lifecycle SQLite dan startup lokal. Belum
mencakup tabel bisnis, CRUD/API inventaris, UI atau Docker.

## Environment

Windows, Python 3.12.4, Flask 3.1.2, pytest 8.4.2, virtualenv `.venv`,
Docker CLI 29.7.2 dengan engine Linux, dan Docker Compose v5.4.0. Dependency
langsung dipin pada requirements.txt. `pip check`: No broken requirements found.
Database test menggunakan tmp_path, bukan data pengguna.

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
diverifikasi. Docker diperiksa dan diverifikasi pada Phase 10 (lihat bagian di
bawah).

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

Keterbatasan: model belum terhubung ke database; pemetaan exception ke HTTP
menjadi Phase 6.

## Phase 5 — Service inventaris

Implementasi: `InventoryService` di `app/services/inventory_service.py` dengan
CRUD barang, stok IN/OUT, riwayat, dashboard, low-stock, validasi payload, dan
`BEGIN IMMEDIATE` untuk setiap write. `connect_database()` dipisahkan dari
`get_db()` agar worker konkurensi memakai konfigurasi koneksi yang sama.

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_services.py -q
.\.venv\Scripts\python.exe -m pytest -q
```

RED: **61 errors** karena modul `app.services` belum ada, bukan kegagalan
tooling. GREEN: **61 passed in 3.30s**; seluruh suite **169 passed in 6.69s**,
exit code 0. Test konkurensi dijalankan ulang tiga kali dan lulus setiap kali.

| Kasus | Expected | Actual | Status |
|---|---|---|---|
| Create stok 0 | Tersimpan; tanpa transaksi nol | Sesuai | PASS |
| Create stok awal 5 | Stok 5; tepat satu IN(5) `Stok awal` | Sesuai | PASS |
| Default metadata | Deskripsi/kategori `''`, stok/minimum 0 | Sesuai | PASS |
| Create tidak valid (12 kasus) | ValidationError field tepat; tanpa write | Sesuai | PASS |
| Stok awal maksimum | 1.000.000 diterima; IN 1.000.000 | Sesuai | PASS |
| List/detail | Urut id; detail sesuai; kosong `[]` | Sesuai | PASS |
| ID tidak valid (7 kasus) | ValidationError field id | Sesuai | PASS |
| ID tidak ada | NotFoundError | Sesuai | PASS |
| Update metadata | Nama/harga/min berubah; stok/riwayat/created_at tetap | Sesuai | PASS |
| Update berisi stock/field asing/kurang | Ditolak; tanpa perubahan parsial | Sesuai | PASS |
| Update ID tidak ada | NotFoundError setelah validasi payload | Sesuai | PASS |
| Rename | Riwayat memakai nama terkini | Sesuai | PASS |
| Delete tanpa riwayat | Sukses; get berikutnya NotFoundError | Sesuai | PASS |
| Delete dengan riwayat | Conflict; barang/riwayat utuh | Sesuai | PASS |
| IN/OUT sukses | Stok dan satu riwayat baru konsisten | Sesuai | PASS |
| OUT seluruh stok | Stok 0, sukses, low-stock true | Sesuai | PASS |
| OUT melebihi stok | InsufficientStockError; stok/updated_at/riwayat tetap | Sesuai | PASS |
| IN melebihi batas stok | ValidationError; state tetap | Sesuai | PASS |
| Payload transaksi tidak valid (11 kasus) | ValidationError sebelum lookup; tanpa write | Sesuai | PASS |
| Insert opening history gagal | Tidak ada barang/riwayat tersisa; retry berhasil | Sesuai | PASS |
| Insert IN/OUT history gagal | Stock/updated_at/history rollback seluruhnya | Sesuai | PASS |
| Riwayat | Terbaru dulu; tie-break id DESC | Sesuai | PASS |
| Dashboard kosong | Nol, array kosong, `"0"` | Sesuai | PASS |
| Dashboard agregat | Items 3, stock 5, low 2, nilai `"1300"` | Sesuai | PASS |
| Dashboard recent | Maksimal 5, urutan terbaru | Sesuai | PASS |
| Nilai inventaris besar | `"1000000000000000"` eksak | Sesuai | PASS |
| Dua OUT4 dari stok5 | Satu sukses, satu insufficient; final 1 | Sesuai | PASS |

Keterbatasan: service belum dipanggil melalui HTTP. Pemetaan NotFound/Conflict/
Validation ke status API, penanganan JSON/media type, 500/503 dan lock timeout
masih menjadi scope Phase 6 dan 8. Review independen tetap terblokir
(`Permission denied: subagent`); review dilakukan sendiri terhadap atomicity,
parameterized SQL, ownership transaksi dan hasil test riil.

## Phase 6 — REST API

Implementasi: blueprint `items`, `transactions`, `dashboard`; envelope sukses/
gagal konsisten; validasi media type dan body JSON; error handler untuk
ValidationError, InsufficientStockError, NotFoundError, ConflictError,
HTTPException, SQLite lock/timeout, dan exception tak terduga. Service tetap
memegang validasi domain dan transaksi database.

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_api.py -q
.\.venv\Scripts\python.exe -m pytest -q
```

RED: **68 failed** karena seluruh route API belum terdaftar (request menerima
404, bukan envelope). GREEN: **68 passed in 4.39s**; seluruh suite
**237 passed in 10.48s**, exit code 0.

| Kasus | Expected | Actual | Status |
|---|---|---|---|
| GET items kosong/berisi | 200 envelope, urut id | Sesuai | PASS |
| POST item + stok awal | 201; IN `Stok awal`; GET detail/riwayat konsisten | Sesuai | PASS |
| POST item default | Metadata default dan tanpa riwayat | Sesuai | PASS |
| CRUD tanpa riwayat | GET/PUT/DELETE 200; detail berikutnya 404 | Sesuai | PASS |
| Delete ber-riwayat | 409; barang/riwayat utuh | Sesuai | PASS |
| Path ID | 0/negatif/>max 400; teks/desimal 404; hilang 404 | Sesuai | PASS |
| Create validation (13 kasus) | 400 errors field; tanpa write | Sesuai | PASS |
| Update validation (5 kasus) | 400; metadata/stok/riwayat tetap | Sesuai | PASS |
| Update tidak lengkap/missing ID | 400 field; missing ID valid → 404 | Sesuai | PASS |
| Validasi sebelum lookup | Payload invalid + ID hilang → 400 | Sesuai | PASS |
| IN/OUT sukses | 201; stok dan riwayat baru konsisten | Sesuai | PASS |
| OUT insufficient/stok nol | 400 quantity; state tetap | Sesuai | PASS |
| IN melebihi batas | 400 quantity; stok tetap | Sesuai | PASS |
| Transaksi missing item | 404; tanpa riwayat | Sesuai | PASS |
| Transaksi validation (12 kasus) | 400 errors field; tanpa write | Sesuai | PASS |
| Dashboard kosong/agregat | Nol, low-stock, nilai `"1300"` | Sesuai | PASS |
| Dashboard recent/large value | Maks 5; nilai `"1000000000000000"` | Sesuai | PASS |
| Media type | JSON/+json diterima; text/missing 415 | Sesuai | PASS |
| Body kosong/malformed/non-object | 400 errors body | Sesuai | PASS |
| Unknown route/method | JSON 404/405 | Sesuai | PASS |
| Unexpected exception | 500 aman, tanpa detail internal | Sesuai | PASS |
| Database locked | 503 pesan sibuk | Sesuai | PASS |

Keterbatasan: UI/fetch frontend belum ada. 503 diuji dengan
`sqlite3.OperationalError("database is locked")` yang disuntikkan, bukan lock
timeout nyata dengan dua proses; skenario lock nyata menjadi bagian Phase 8–9.
Review independen tetap terblokir; review dilakukan sendiri terhadap kontrak
status/envelope, validasi sebelum lookup, sanitasi error dan hasil test riil.

## Phase 7 — Frontend

Implementasi: route `/` menyajikan `app/templates/index.html`; CSS responsif dan
JavaScript vanilla mengambil seluruh data melalui Fetch API. UI menyediakan
dashboard, inventaris (cari/detail/tambah/edit/hapus), transaksi masuk/keluar,
riwayat dengan filter, dialog native, toast sukses/gagal, loading bar, empty
state dan error banner dengan tombol coba lagi.

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_frontend.py -q
node --check app\static\js\app.js
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pip check
```

RED: **4 failed** karena `/` masih mengembalikan JSON 404 dan aset belum ada.
GREEN: **4 passed in 1.10s**; `node --check` exit code 0 tanpa output; seluruh
suite **241 passed in 11.15s**, exit code 0; `pip check` tidak menemukan
dependency rusak.

Pemeriksaan browser nyata memakai Google Chrome 158 headless melalui DevTools
Protocol, server Flask pada database sementara yang di-seed lima barang,
bukan `data/inventory.db`. Tidak ada Playwright atau dependency UI tambahan.

| Kasus browser | Expected | Actual | Status |
|---|---|---|---|
| Dashboard | Total stok 136, 5 barang, 3 low-stock, nilai `Rp 4.430.000`, recent 5 | Sesuai | PASS |
| Tambah barang + stok awal 7 | Dialog tertutup; barang muncul; riwayat IN `Stok awal` | Sesuai | PASS |
| Stok keluar 3 | Total dashboard 140; stok barang 4; toast sukses | Sesuai | PASS |
| Detail barang | Nama, kategori, status, harga, stok/minimum, waktu, deskripsi tampil | Sesuai | PASS |
| Edit harga/minimum | Harga menjadi Rp 26.000; minimum 3; tanpa mengubah stok | Sesuai | PASS |
| Form barang kosong/harga negatif | Dialog tetap terbuka; error nama dan harga tampil | Sesuai | PASS |
| Stok keluar melebihi stok | 400 field quantity; pesan `Stok tidak mencukupi. Tersedia 2`; stok tetap 2 | Sesuai | PASS |
| Pencarian `Tinta` | Tersisa satu baris yang cocok | Sesuai | PASS |
| Filter riwayat `Masuk` | 6 baris IN, 0 badge OUT; `Semua` memulihkan daftar | Sesuai | PASS |
| Hapus barang ber-riwayat | 409; item tetap ada; pesan error tampil | Sesuai | PASS |
| Hapus barang tanpa riwayat | Baris hilang dari tabel dan data | Sesuai | PASS |
| Desktop 1440 px | `scrollWidth == viewport`, tidak ada elemen keluar | Sesuai; 1425/1425 | PASS |
| Mobile 390 px (emulasi) | `scrollWidth == viewport`, tabel/form responsif | Sesuai; 390/390 | PASS |

Saat pemeriksaan mobile ditemukan search field setinggi 300 px karena
`flex-basis: 300px` terbawa ke sumbu kolom. Diperbaiki menjadi `flex: 0 0 auto`
pada breakpoint sempit; tangkapan layar ulang menunjukkan field normal dan
tidak ada overflow. Pemeriksaan visual juga mencakup dialog tambah/detail/hapus
serta tampilan transaksi dan riwayat.

Keterbatasan: skrip browser berada di direktori sementara, bukan dependency
aplikasi; hasilnya dicatat di sini tetapi tidak dijalankan ulang oleh pytest
biasa. Review independen tetap terblokir (`Permission denied: subagent`);
review dilakukan sendiri terhadap sanitasi HTML, state error/sukses, dan
hasil browser riil. Docker menjadi scope Phase 10.

## Phase 8 — Error handling

Implementasi: tidak ada perubahan kode aplikasi karena handler dan validasi
Phase 6 sudah mencakup seluruh skenario. Phase 8 menambahkan
`docs/ERROR_HANDLING.md`, memverifikasi kesepuluh skenario wajib dengan Flask
test client pada database sementara, dan mengoreksi contoh pesan quantity di
`docs/API_SPECIFICATION.md` agar sesuai implementasi
(`Jumlah harus antara 1 dan 1000000`).

```powershell
.\.venv\Scripts\python.exe -m pytest `
  "tests/test_api.py::test_create_item_validation_returns_field_error" `
  "tests/test_api.py::test_stock_transaction_validation" `
  "tests/test_api.py::test_stock_out_insufficient_returns_400_and_leaves_state" `
  "tests/test_api.py::test_stock_transaction_missing_item_is_not_found" `
  "tests/test_api.py::test_get_item_path_errors" `
  "tests/test_api.py::test_malformed_json_is_400" -q
.\.venv\Scripts\python.exe -m pytest -q
```

Hasil aktual: **35 passed in 2.00s** untuk test fokus Phase 8; seluruh suite
**241 passed in 12.11s**, exit code 0. Tidak ada test baru yang duplikat; test
Phase 6 yang sudah ada menjadi bukti, dan probe memeriksa pesan aktual.

Probe menggunakan database sementara, bukan `data/inventory.db`, dengan satu
barang berstok `5` dan satu riwayat awal `IN 5`:

| ID | Skenario | HTTP | `message` aktual | `errors` aktual |
|---|---|---|---|---|
| ERR-01 | Barang tanpa nama | 400 | `Validasi gagal` | `name`: `Nama wajib diisi` |
| ERR-02 | Harga negatif | 400 | `Validasi gagal` | `price`: `Harga harus antara 0 dan 1000000000` |
| ERR-03 | Stok negatif | 400 | `Validasi gagal` | `stock`: `Stok harus antara 0 dan 1000000` |
| ERR-04 | Quantity nol | 400 | `Validasi gagal` | `quantity`: `Jumlah harus antara 1 dan 1000000` |
| ERR-05 | Quantity negatif | 400 | `Validasi gagal` | `quantity`: `Jumlah harus antara 1 dan 1000000` |
| ERR-06 | Stok keluar melebihi stok | 400 | `Stok tidak mencukupi` | `quantity`: `Stok tidak mencukupi. Tersedia 5` |
| ERR-07 | ID barang tidak ditemukan | 404 | `Barang tidak ditemukan` | `{}` |
| ERR-08 | JSON rusak | 400 | `Validasi gagal` | `body`: `Body JSON tidak valid` |
| ERR-09 | Field wajib hilang | 400 | `Validasi gagal` | `quantity`: `Jumlah wajib diisi` |
| ERR-10 | Tipe data salah | 400 | `Validasi gagal` | `price`: `Harga harus berupa bilangan bulat` |

Setelah sepuluh request, stok tetap `5`, riwayat tetap `1`, dan `updated_at`
tetap sama dengan `created_at`; tidak ada write parsial. Semua respons JSON
memakai envelope yang sama dan tidak ada yang menjadi `500`. Rincian request,
contoh respons, alur handler, dan perilaku frontend ada di
[ERROR_HANDLING.md](ERROR_HANDLING.md).

Keterbatasan Phase 8: `503` diuji dengan
`sqlite3.OperationalError("database is locked")` yang disuntikkan. Lock timeout
nyata dengan dua proses ditambahkan dan lulus pada Phase 9 (lihat bagian di
bawah). Review independen tetap terblokir (`Permission denied: subagent`);
review dilakukan sendiri terhadap status, envelope, state database, dan hasil
test riil. Status Phase 8: selesai untuk verifikasi dan dokumentasi; kode
aplikasi tidak berubah.

## Phase 9 — Pengujian lengkap

Implementasi: menambahkan satu test integrasi nyata,
`tests/test_api.py::test_real_database_lock_from_another_process_returns_503`.
Test ini menjalankan proses Python kedua yang memegang `BEGIN IMMEDIATE` pada
database test, lalu memastikan request Flask menunggu sampai timeout, menerima
`503` ber-envelope, dan tidak membuat barang. Tidak ada kode aplikasi yang
diubah. Test lain yang sudah ada tidak diganti dan tidak diduplikasi.

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

Hasil aktual: **242 passed in 15.58s**, exit code 0, tanpa test skipped atau
warning. Jumlah tersebut terdiri dari:

| File test | Jumlah | Hasil |
|---|---:|---|
| `tests/test_api.py` | 69 | PASS |
| `tests/test_database.py` | 37 | PASS |
| `tests/test_frontend.py` | 4 | PASS |
| `tests/test_models.py` | 62 | PASS |
| `tests/test_services.py` | 61 | PASS |
| `tests/test_setup.py` | 9 | PASS |
| **Total** | **242** | **PASS** |

Setiap file juga dijalankan terpisah dengan `-p no:cacheprovider` dan lulus
dengan jumlah yang sama: API 69, database 37, frontend 4, model 62, service 61,
setup 9. Tidak ada test yang bergantung pada file lain. Setiap test memakai
fixture `tmp_path`; database baru dibuat per test dan tidak menyentuh
`data/inventory.db`.

### Cakupan requirement Phase 9

| Area | Expected | Actual | Status |
|---|---|---|---|
| Item create/list/detail/update/delete | 200/201 dan state benar | 200/201; stok, metadata, riwayat konsisten | PASS |
| Item invalid/missing | 400 field atau 404 | 400 envelope field; 404 untuk ID hilang | PASS |
| Stock-in/stock-out | Stok dan riwayat bertambah tepat satu | Sesuai; tipe IN/OUT benar | PASS |
| Insufficient stock | 400; stok/riwayat tetap | Sesuai; stok tetap, riwayat tidak bertambah | PASS |
| Quantity invalid | 400 field quantity | Nol, negatif, terlalu besar, tipe salah ditolak | PASS |
| Transaksi missing item | 404; tanpa riwayat | Sesuai | PASS |
| Riwayat | Urut terbaru, maksimal lima di dashboard | Sesuai; tie-break id DESC | PASS |
| Dashboard | Jumlah item, total stok, low-stock, recent | Sesuai termasuk nilai inventaris string | PASS |
| API valid/invalid JSON | 200/201 envelope; 400 body | Sesuai; malformed, kosong, non-object ditolak | PASS |
| Status/envelope | 400/404/405/409/415/500/503 | Semua memakai envelope JSON yang konsisten | PASS |
| Atomicity/concurrency | Tidak ada stok negatif atau write parsial | Rollback dan dua worker lulus | PASS |
| Lock timeout nyata | 503; tidak ada write parsial | 503; barang tidak dibuat | PASS |
| Isolasi test | Database per test, tanpa data pengguna | `tmp_path`; file terpisah | PASS |
| Frontend shell/API | Halaman dan aset tersaji; endpoint terhubung | 4 test frontend lulus | PASS |

Test kunci yang mewakili tiap area:

- Item: `test_item_crud_round_trip_without_history`,
  `test_create_item_validation_returns_field_error`,
  `test_get_item_path_errors`, `test_delete_missing_item_is_not_found`.
- Transaksi: `test_stock_in_out_flow_and_history`,
  `test_stock_out_insufficient_returns_400_and_leaves_state`,
  `test_stock_transaction_validation`,
  `test_stock_transaction_missing_item_is_not_found`.
- Dashboard: `test_dashboard_summary_and_low_stock`,
  `test_dashboard_recent_transactions_are_limited_to_five`,
  `test_dashboard_inventory_value_is_exact_string`.
- API: `test_json_media_type_variants`, `test_malformed_json_is_400`,
  `test_non_object_json_is_400`, `test_unknown_route_and_wrong_method_return_json`,
  `test_unexpected_exception_is_safe_500`.
- Isolasi/atomicity: `test_app_instances_have_isolated_databases`,
  `test_concurrent_stock_out_never_goes_negative`,
  `test_stock_transaction_rolls_back_when_history_insert_fails`.
- Lock nyata: `test_real_database_lock_from_another_process_returns_503`
  (1 passed in 6.35s saat dijalankan sendiri).

### Test lock dua proses

Test menulis helper sementara ke `tmp_path`, menjalankan proses Python kedua,
dan menunggu file penanda `READY`. Helper memegang lock tulis dengan
`BEGIN IMMEDIATE`; request `POST /api/items` dari Flask test client menunggu
timeout SQLite 5 detik. Expected: `503` dan tidak ada barang. Actual: `503`
dengan pesan yang mengandung `sibuk`; daftar barang tetap kosong; helper keluar
dengan exit code 0 setelah lock dilepas. Ini menutup batasan Phase 8 yang
sebelumnya hanya memakai error yang disuntikkan.

Keterbatasan Phase 9:

- Test lock nyata menambah sekitar 5–6 detik karena memang menunggu timeout;
  hasilnya bukan pengukuran performa.
- Pengujian browser Phase 7 tidak dijalankan ulang oleh pytest; bukti browser
  tetap terpisah di bagian Phase 7.
- Tidak ada target persentase coverage; cakupan dibuktikan lewat matriks
  requirement dan test yang benar-benar dijalankan.
- Docker belum diuji; menjadi scope Phase 10.
- Review independen masih terblokir (`Permission denied: subagent`); review
  dilakukan sendiri terhadap test, state database, dan output pytest.

Status Phase 9: selesai. Seluruh suite lulus, isolasi database terverifikasi,
dan lock timeout nyata dua proses sudah tercakup.

## Phase 10 — Docker dan persistensi SQLite

Implementasi: `Dockerfile`, `.dockerignore`, dan `docker-compose.yml`. `run.py`
kini membaca `INVENTORY_HOST` dengan default `127.0.0.1` agar perilaku lokal
tidak berubah; Docker menetapkan `INVENTORY_HOST=0.0.0.0`. Image memakai
`python:3.12-slim`, memasang dependency dari `requirements.txt`, menyalin
`app/` dan `run.py`, membuat direktori `/app/data`, lalu berjalan sebagai user
non-root `app`. Database diarahkan ke `/app/data/inventory.db` dan named volume
dipasang pada `/app/data`, bukan pada file database.

Docker Desktop awalnya belum berjalan. Setelah dinyalakan, engine Linux aktif.
Perintah dan hasil aktual:

```powershell
docker --version
docker info --format '{{.ServerVersion}} {{.OSType}}'
docker compose version
docker compose config
docker build --progress=plain -t inventory-app .

docker run --detach --name inventory-phase10-verify `
  --publish 5000:5000 --volume inventory-phase10-data:/app/data inventory-app
# POST /api/items, GET /api/items/1, GET /api/transactions,
# docker stop/start, GET /api/items/1, GET /api/dashboard

cmd.exe /c "docker compose -p inventory-phase10-compose up --build -d"
# POST /api/items, docker compose stop/start, GET item
cmd.exe /c "docker compose -p inventory-phase10-compose down -v"
```

Hasil build: image `inventory-app:latest` terbentuk dari
`python:3.12-slim`; ukuran yang tercatat **204 MB disk usage, 49.1 MB content**.
`docker compose config` valid dengan port host/container `5000` dan volume
`inventory-data` pada `/app/data`.

| Pemeriksaan | Expected | Actual | Status |
|---|---|---|---|
| Konfigurasi Compose | File valid, port/volume sesuai | Valid; target 5000; volume `/app/data` | PASS |
| Build image | Image selesai tanpa error | `inventory-app:latest` terbentuk | PASS |
| Halaman | UI tersaji | `GET /` menghasilkan 200 | PASS |
| Dashboard container | Envelope sukses | `success=true`; data awal nol | PASS |
| Create barang | 201 dan data dapat dibaca | 201; `Kotak Uji Docker` stok 7 | PASS |
| Riwayat awal | Endpoint riwayat merespons | `GET /api/transactions` 200 dengan envelope sukses | PASS |
| Restart container | Data tetap ada | Nama/stok 7 tetap; total item 1, stok 7, nilai 87500 | PASS |
| User container | Bukan root | `uid=999(app) gid=999(app)` | PASS |
| File database | Dapat ditulis user app | `inventory.db` milik `app:app` | PASS |
| Compose up | Build dan service berjalan | Container Compose aktif; `/` 200 | PASS |
| Compose restart | Data tetap ada | `Uji Compose` stok 3 tetap ada setelah stop/start | PASS |
| Cleanup | Container/volume uji hilang | `down -v` menghapus container, volume, network | PASS |

Compose diuji dengan nama project `inventory-phase10-compose` agar tidak
mengganggu stack lain. Setelah verifikasi, container `inventory-phase10-verify`,
volume `inventory-phase10-data`, serta stack/volume Compose uji sudah dihapus.
Port `5000` kembali kosong. Verifikasi tidak menyentuh `data/inventory.db` milik
host.

Setelah perubahan `run.py`, seluruh suite dijalankan ulang:
**242 passed in 17.94s**, exit code 0. Ini memastikan default host lokal dan
import entry point tetap aman.

Keterbatasan Phase 10:

- Container memakai Flask development server, bukan WSGI produksi. Ini sesuai
  scope proyek pembelajaran lokal; deployment publik tidak disediakan.
- Belum ada healthcheck, restart policy, autentikasi, TLS, atau rate limiting.
- `pytest` masih berada di `requirements.txt` yang sama dengan runtime karena
  proyek belum memisahkan dependency development dan production.
- Test pytest tidak dijalankan di dalam image karena `tests/` dikecualikan oleh
  `.dockerignore`; suite dijalankan di host terhadap kode yang sama.
- Verifikasi memakai Docker Desktop Windows dengan engine Linux. Detail izin
  bind mount dapat berbeda di Docker Engine native Linux/macOS; named volume
  adalah jalur yang didokumentasikan dan diuji.
- Review independen masih terblokir (`Permission denied: subagent`); verifikasi
  Docker dilakukan sendiri melalui build, HTTP, restart, dan pemeriksaan volume
  nyata.

Status Phase 10: selesai. Build, run, akses port, user non-root, dan persistensi
data setelah restart terverifikasi. Panduan lengkap ada di
[DOCKER_GUIDE.md](DOCKER_GUIDE.md).

## Menjalankan setup lokal

```powershell
.\.venv\Scripts\python.exe run.py
```

Default membuat `data/inventory.db`. Untuk lokasi lain, sebelum menjalankan:

```powershell
$env:INVENTORY_DATABASE = "C:\lokasi\inventory.db"
```

Gunakan path absolut untuk lokasi yang tidak bergantung working directory.
Server tetap berjalan sampai Ctrl+C; halaman `/` menyajikan UI inventaris dan
API tersedia di `/api/...`. Untuk menjalankan test ulang:
`.\.venv\Scripts\python.exe -m pytest -v`.
