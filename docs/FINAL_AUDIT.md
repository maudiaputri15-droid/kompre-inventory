# Audit Kualitas Akhir — Inventory Management System

Tanggal: 1 Desember 2026

Status: **lulus audit akhir** untuk scope pembelajaran dan demonstrasi lokal.

Dokumen ini merangkum bukti yang benar-benar diperiksa pada Phase 14, termasuk
test, smoke test lokal, container Docker, browser headless, pemeriksaan
dokumentasi, dan audit repository. Audit dilakukan secara mandiri; review
independen belum tersedia.

## 1. Lingkungan audit

| Komponen | Nilai |
|---|---|
| Platform | Windows |
| Python | 3.12.4 di `.venv` |
| Flask | 3.1.2 |
| pytest | 8.4.2 |
| Docker client/server | 29.7.2, engine Linux |
| Docker Desktop | 4.88.1 |
| Browser | Google Chrome headless |
| E2E | Playwright-core sementara, script di luar repository |

Docker Desktop aktif selama audit. Container dan volume audit memakai nama
terpisah, bukan data pengguna.

## 2. Hasil test

Perintah:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Hasil aktual:

```text
242 passed in 16.65s
```

Tidak ada test skipped atau failed. Test memakai database sementara `tmp_path`,
bukan `data/inventory.db`.

Pemeriksaan tambahan:

- `pip check` → **No broken requirements found.**
- `compileall app tests run.py` → selesai tanpa error.
- `docker compose config --quiet` → valid.
- 18 file Markdown → semua tautan lokal ditemukan dan code fence seimbang.

## 3. REST API dan JSON

Endpoint yang diperiksa:

| Method | Endpoint | Status |
|---|---|---|
| GET | `/api/items` | PASS |
| POST | `/api/items` | PASS |
| GET | `/api/items/<id>` | PASS |
| PUT | `/api/items/<id>` | PASS |
| DELETE | `/api/items/<id>` | PASS |
| POST | `/api/transactions/in` | PASS |
| POST | `/api/transactions/out` | PASS |
| GET | `/api/transactions` | PASS |
| GET | `/api/dashboard` | PASS |

Bukti:

- 69 test API lulus dalam full suite.
- Envelope sukses/error konsisten.
- Validasi media type, JSON rusak, field wajib, tipe data, quantity, dan stok.
- Status `200`, `201`, `400`, `404`, `405`, `409`, `415`, `500`, dan `503`
  tercakup dalam test atau handler.
- Try/except dan rollback diuji di service.
- Error handler tidak mengembalikan traceback, SQL, atau path internal.
- Kontrak endpoint didokumentasikan di `docs/API_SPECIFICATION.md`.

## 4. Database dan invariant

Skema di `app/database/db.py` memiliki:

- Primary key `items.id` dan `transactions.id`.
- Foreign key `transactions.item_id → items.id`.
- `ON DELETE RESTRICT` untuk melindungi riwayat.
- Constraint harga, stok, minimum stok, tipe transaksi, dan quantity.
- `PRAGMA foreign_keys = ON` pada setiap koneksi.
- `BEGIN IMMEDIATE`, `COMMIT`, dan `ROLLBACK` untuk perubahan stok.
- Timestamp UTC dan indeks riwayat.

Bukti konsistensi:

- Test model, database, service, dan API lulus.
- Stok tidak dapat negatif.
- Stok awal positif menghasilkan transaksi `IN`.
- Update metadata menolak perubahan stok langsung.
- Penghapusan barang ber-riwayat menghasilkan `409`.
- Rollback diuji saat insert riwayat gagal.
- Lock database dari proses lain menghasilkan `503`.
- Persistensi SQLite diuji melalui restart container Docker.

## 5. Frontend dan integrasi API

E2E Playwright dijalankan terhadap server lokal dengan database sementara.
Script berada di luar repository dan tidak menambah dependency aplikasi.

Hasil aktual:

```text
BROWSER FLOW OK: dashboard, create, search, detail, cancel, edit,
stock-in, stock-out guard/success, history filter, delete guard/success,
loading, error, retry
```

Yang benar-benar diuji:

- Dashboard memuat data dari API.
- Dialog tambah barang dapat dibuka, dibatalkan, dan disimpan.
- Barang baru muncul di inventaris.
- Pencarian menyaring barang.
- Dialog detail menampilkan barang yang dipilih.
- Edit mengubah nama barang dan tampil kembali.
- Stok masuk menambah stok.
- Stok keluar melebihi stok ditolak dan stok tidak berubah.
- Stok keluar valid mengurangi stok.
- Filter riwayat `IN`/`OUT` berfungsi.
- Hapus barang ber-riwayat ditolak.
- Hapus barang tanpa riwayat berhasil.
- Loading indicator terlihat saat request sengaja diperlambat.
- Error banner muncul saat API dashboard gagal.
- Tombol retry memulihkan data dan menyembunyikan error.

Pemeriksaan browser headless juga merender halaman dan nama barang hasil API
(DOM sekitar 21.158 karakter). Tidak ada screenshot yang disimpan.

## 6. Repository dan keamanan

- 49 file tracked, struktur sesuai proyek.
- `.gitignore` mengecualikan virtualenv, cache, database runtime, test database,
  `.env`, log, file internal agent, dan artefak editor.
- `data/.gitkeep` mempertahankan folder tanpa database.
- Secret scan pada tracked tree tidak menemukan kredensial nyata; dua hasil
  pencarian adalah contoh perintah audit di dokumentasi.
- Riwayat commit nyata tersedia hingga baseline `67c1372`; Phase 14 dicatat
  sebagai commit terpisah.
- Repository publik: `https://github.com/maudiaputri15-droid/kompre-inventory`.
- Remote `main` diverifikasi dengan `git ls-remote` setelah push.

## 7. Docker

Perintah yang dijalankan:

```powershell
docker build -t inventory-audit .
docker run --detach --name inventory-final-audit `
  --publish 5001:5000 `
  --volume inventory-final-audit-data:/app/data `
  inventory-audit
```

Hasil:

- Build berhasil.
- Container berjalan sebagai user non-root `uid=999(app)`.
- Aplikasi mendengarkan `0.0.0.0:5000` di dalam container.
- Port host `5001` dapat diakses.
- API nyata: create `201`, stock-out valid `201`, stock-out berlebih `400`,
  delete ber-riwayat `409`.
- Setelah restart container, stok tetap `7` dan dua riwayat tetap ada.
- Container, volume, dan image audit dibersihkan setelah verifikasi.
- Port `5000` lokal bebas kembali.

## 8. Checklist akhir

### Pemrograman fundamental

- [x] Variabel dan tipe data.
- [x] Operator.
- [x] Kondisi.
- [x] Loop.
- [x] Fungsi.
- [x] List.
- [x] Dictionary.
- [x] OOP.
- [x] Encapsulation.
- [x] Inheritance.
- [x] Polymorphism.

### API dan database

- [x] REST API.
- [x] JSON.
- [x] CRUD.
- [x] Status code.
- [x] Validasi.
- [x] Error handling.
- [x] Try/except.
- [x] Dokumentasi API.
- [x] Inisialisasi database.
- [x] Foreign key.
- [x] Validasi database.
- [x] Konsistensi transaksi.
- [x] Persistensi.

### Frontend

- [x] Dashboard.
- [x] CRUD barang.
- [x] Stok masuk.
- [x] Stok keluar.
- [x] Riwayat.
- [x] Loading state.
- [x] Error state.
- [x] Success state.
- [x] Integrasi API.

### Repository dan Docker

- [x] Struktur repository.
- [x] `.gitignore`.
- [x] README.
- [x] Commit nyata.
- [x] Tidak ada secret.
- [x] Dockerfile.
- [x] Build Docker terverifikasi.
- [x] Run Docker terverifikasi.
- [x] Port dapat diakses.
- [x] Persistensi SQLite.

### Testing dan presentasi

- [x] Unit test.
- [x] API test.
- [x] Error test.
- [x] Database test terpisah.
- [x] Hasil test terdokumentasi.
- [x] Panduan presentasi.
- [x] Penjelasan OOP.
- [x] Penjelasan API.
- [x] Demonstrasi error.
- [x] Demonstrasi Docker.

## 9. Batasan yang diketahui

- **Review independen belum tersedia.** Audit ini dilakukan oleh agent yang
  sama; tidak ada klaim review pihak ketiga.
- **Tidak ada screenshot di repository.** Bukti menggunakan output test,
  request HTTP, log, dan hasil browser headless.
- **Docker diuji dengan Flask development server.** Container bukan konfigurasi
  production; production memerlukan WSGI server dan reverse proxy.
- **E2E Playwright memakai skrip sementara di luar repository.** Skrip tidak
  menjadi dependency aplikasi dan tidak berjalan di CI.
- Tidak ada autentikasi, otorisasi, multi-pengguna, TLS, rate limiting, atau
  audit pengguna.
- Tidak ada migrasi skema otomatis, backup otomatis, atau soft-delete.
- Tidak ada CI/CD.
- Database SQLite cocok untuk skala pembelajaran, bukan beban multi-penulis
  produksi.

## 10. Kesimpulan

Seluruh checklist yang diwajibkan untuk scope proyek terpenuhi dan diverifikasi.
Aplikasi dapat dijalankan lokal, diuji dengan pytest, digunakan melalui UI,
diakses melalui REST API JSON, dan dijalankan dalam Docker dengan SQLite
persisten. Batasan di atas harus disebutkan secara terbuka saat presentasi.

**Phase 14: PASS untuk scope proyek pembelajaran.**