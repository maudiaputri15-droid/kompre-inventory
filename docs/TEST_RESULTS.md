# Hasil Pengujian — Phase 2

Tanggal: 30 November 2026. Scope: factory, konfigurasi, lifecycle SQLite dan
startup lokal. Belum mencakup tabel bisnis, CRUD/API inventaris, UI atau Docker.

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

Belum ada Git repository/commit. `git rev-parse --git-dir` (dipanggil dengan &
di PowerShell setelah wrapper perintah gagal parsing) memastikan bukan repository.
Docker belum diperiksa. Skema items/transactions menjadi deliverable Phase 3.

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
