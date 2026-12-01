## Author

**Author:** `maudiaputri15-droid`

Nama: Inayah Maudia Devira Putri 
NPM: 2371020080
Kelompok: 11

Repository: [maudiaputri15-droid/kompre-inventory](https://github.com/maudiaputri15-droid/kompre-inventory)


# Inventory Management System

Aplikasi inventaris kecil berbasis web untuk mencatat barang, stok masuk, stok
keluar, dan riwayat transaksi. Proyek ini dibuat sebagai proyek pembelajaran
Python, Flask, SQLite, REST API JSON, frontend vanilla JavaScript, pengujian
dengan pytest, Git, dan Docker.

- Repository: [github.com/maudiaputri15-droid/kompre-inventory](https://github.com/maudiaputri15-droid/kompre-inventory)
- Status: selesai untuk scope pembelajaran lokal; bukan aplikasi produksi
  multi-pengguna.
- UI: bahasa Indonesia, satu halaman, responsif.

## Deskripsi

Pengguna dapat menambah barang, mencari dan melihat detail, mengubah metadata,
serta menghapus barang yang belum memiliki riwayat transaksi. Stok tidak diedit
langsung; stok berubah melalui transaksi masuk atau keluar. Dashboard
menampilkan jumlah barang, total stok, nilai inventaris, barang dengan stok
rendah, dan transaksi terbaru.

Seluruh data halaman diambil dari REST API melalui Fetch API. API memakai
envelope JSON yang konsisten, validasi input, status HTTP yang sesuai, dan
pesan error yang tidak membocorkan detail internal.

## Fitur

- Dashboard ringkasan inventaris, nilai inventaris, stok rendah, dan riwayat
  terbaru.
- Daftar barang, pencarian, detail, tambah, edit, dan hapus.
- Stok masuk dan stok keluar dengan validasi jumlah serta stok yang tersedia.
- Riwayat transaksi append-only dengan filter tipe transaksi.
- Indikator stok rendah menggunakan aturan `stock <= minimum_stock`.
- REST API JSON dengan status `200`, `201`, `400`, `404`, `405`, `409`, `415`,
  `500`, dan `503`.
- Frontend responsif dengan loading state, empty state, error banner, dialog,
  dan toast sukses/gagal.
- Dockerfile dan Docker Compose dengan named volume untuk persistensi SQLite.
- Pengujian unit, service, database, API, frontend, dan lock database nyata.

## Teknologi

| Bagian | Teknologi |
|---|---|
| Bahasa | Python 3.12 |
| Web framework | Flask 3.1.2 |
| Database | SQLite melalui modul `sqlite3` standar Python |
| Frontend | HTML5, CSS3, JavaScript vanilla, Fetch API |
| Pengujian | pytest 8.4.2, database sementara `tmp_path` |
| Container | Docker dan Docker Compose |
| Versi kode | Git dan GitHub |

Tidak menggunakan ORM, framework frontend, atau dependency build Node.js.

## Arsitektur Singkat

```text
Browser
  -> HTML/CSS/JavaScript (Fetch API)
  -> Flask routes (HTTP, JSON, status)
  -> InventoryService (aturan bisnis, transaksi SQLite)
  -> Barang / Transaksi + sqlite3
```

- Routes hanya mengurus HTTP, parsing, dan respons.
- Service mengurus use case, validasi domain, lookup, dan batas transaksi.
- Model mengurus invariant barang dan perilaku stok.
- Database menyimpan `items` dan `transactions` secara atomik.

## Struktur Folder

```text
kompre-inventory-project/
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── database/
│   │   ├── __init__.py
│   │   └── db.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── exceptions.py
│   │   ├── item.py
│   │   ├── transaction.py
│   │   └── validation.py
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── common.py
│   │   ├── dashboard.py
│   │   ├── errors.py
│   │   ├── items.py
│   │   ├── pages.py
│   │   └── transactions.py
│   ├── services/
│   │   ├── __init__.py
│   │   └── inventory_service.py
│   ├── static/
│   │   ├── css/style.css
│   │   └── js/app.js
│   └── templates/
│       └── index.html
├── data/
│   └── .gitkeep
├── docs/
│   ├── API_SPECIFICATION.md
│   ├── DATABASE_DESIGN.md
│   ├── DOCKER_GUIDE.md
│   ├── ERROR_HANDLING.md
│   ├── FINAL_AUDIT.md
│   ├── LEARNING_GUIDE.md
│   ├── OOP_EXPLANATION.md
│   ├── PRESENTATION_GUIDE.md
│   ├── PROJECT_PLAN.md
│   ├── REPOSITORY_AUDIT.md
│   ├── TEST_PLAN.md
│   └── TEST_RESULTS.md
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_api.py
│   ├── test_database.py
│   ├── test_frontend.py
│   ├── test_models.py
│   ├── test_services.py
│   └── test_setup.py
├── .dockerignore
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── pytest.ini
├── requirements.txt
├── run.py
└── README.md
```

File database hasil runtime, virtualenv, cache, dan file internal workflow agent
tidak disimpan di Git.

## Instalasi

### Prasyarat

- Python 3.12
- Git
- PowerShell (contoh Windows) atau shell Unix
- Docker opsional untuk menjalankan versi container

### Windows PowerShell

Clone repository dan buat virtualenv:

```powershell
git clone https://github.com/maudiaputri15-droid/kompre-inventory.git
cd kompre-inventory
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Jika `py` tidak tersedia, gunakan `python` yang menunjuk ke Python 3.12. Jika
aktivasi PowerShell diblokir execution policy, tidak perlu mengaktifkan
virtualenv; panggil executable `.venv` secara langsung seperti di atas.

### Linux/macOS

```bash
git clone https://github.com/maudiaputri15-droid/kompre-inventory.git
cd kompre-inventory
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Menjalankan Aplikasi Lokal

```powershell
.\.venv\Scripts\python.exe run.py
```

Buka **http://127.0.0.1:5000/**. Tekan `Ctrl+C` untuk menghentikan server.

Default aplikasi membuat database di `data/inventory.db` dan menginisialisasi
skema secara otomatis. Untuk memakai path lain, atur environment sebelum
menjalankan server:

```powershell
$env:INVENTORY_DATABASE = "C:\data\inventory.db"
.\.venv\Scripts\python.exe run.py
```

Gunakan path absolut agar lokasi database tidak bergantung pada working
directory. Environment `INVENTORY_HOST` tersedia untuk mengganti host bind;
default-nya `127.0.0.1`.

## Database

Aplikasi memakai SQLite dengan dua tabel:

| Tabel | Isi |
|---|---|
| `items` | Barang, metadata, harga, stok, minimum stok, timestamp |
| `transactions` | Riwayat `IN`/`OUT`, quantity, catatan, timestamp |

Detail penting:

- Relasi `items` 1:N `transactions`; foreign key memakai `ON DELETE RESTRICT`.
- Stok awal positif membuat satu transaksi `IN` dengan catatan `Stok awal`
  secara atomik.
- Perubahan stok dan riwayat disimpan dalam transaksi database; kegagalan
  pencatatan riwayat membatalkan perubahan stok.
- Barang yang memiliki riwayat tidak dapat dihapus dan API mengembalikan `409`.
- Hapus hanya tersedia untuk barang tanpa riwayat; tidak ada cascade delete atau
  soft-delete.
- Nama barang pada riwayat diambil dari data barang saat ini, bukan snapshot
  historis.
- Nilai inventaris dashboard dihitung sebagai integer Python dan dikirim sebagai
  string digit rupiah, bukan float.
- Database lokal berada di `data/inventory.db` dan diabaikan Git.
- Belum ada mekanisme migrasi versi skema. Perubahan skema memerlukan backup dan
  strategi migrasi terpisah.

Rincian skema, constraint, dan alur transaksi:
[Database Design](docs/DATABASE_DESIGN.md).

## REST API

Base URL lokal: `http://127.0.0.1:5000`.

Semua endpoint di bawah mengembalikan JSON. Halaman `/` adalah pengecualian
karena menyajikan HTML.

### Daftar endpoint

| Method | URL | Keterangan |
|---|---|---|
| `GET` | `/api/items` | Daftar barang, urut ID |
| `GET` | `/api/items/<id>` | Detail barang |
| `POST` | `/api/items` | Membuat barang |
| `PUT` | `/api/items/<id>` | Memperbarui metadata barang |
| `DELETE` | `/api/items/<id>` | Menghapus barang tanpa riwayat |
| `POST` | `/api/transactions/in` | Mencatat stok masuk |
| `POST` | `/api/transactions/out` | Mencatat stok keluar |
| `GET` | `/api/transactions` | Riwayat transaksi |
| `GET` | `/api/dashboard` | Ringkasan dashboard |

`POST` dan `PUT` menerima `Content-Type: application/json` atau
`application/*+json`. Body kosong, JSON rusak, atau media type salah akan
ditolak dengan `400` atau `415`.

### Format respons

Sukses:

```json
{
  "success": true,
  "message": "Operasi berhasil",
  "data": {}
}
```

Gagal:

```json
{
  "success": false,
  "message": "Validasi gagal",
  "errors": {
    "name": "Nama wajib diisi"
  }
}
```

`success` selalu boolean, `message` selalu string, dan `errors` selalu objek.
Untuk `404`, `409`, `500`, dan `503`, `errors` dapat berisi objek kosong.

### Contoh membuat barang

PowerShell:

```powershell
$body = @{
    name = "Buku"
    description = "Buku tulis"
    category = "ATK"
    price = 5000
    stock = 10
    minimum_stock = 2
} | ConvertTo-Json

Invoke-RestMethod `
  -Method Post `
  -Uri "http://127.0.0.1:5000/api/items" `
  -ContentType "application/json" `
  -Body $body
```

Stok awal `10` akan membuat satu riwayat `IN` dengan catatan `Stok awal`.
Stok tidak boleh diubah melalui `PUT /api/items/<id>`; gunakan endpoint
transaksi.

### Status HTTP

| Status | Kondisi |
|---|---|
| `200` | GET, PUT, DELETE berhasil |
| `201` | Barang atau transaksi berhasil dibuat |
| `400` | Validasi, stok tidak cukup/melebihi batas, JSON/body tidak valid |
| `404` | Barang atau route tidak ditemukan |
| `405` | Method tidak didukung |
| `409` | Barang memiliki riwayat sehingga tidak dapat dihapus |
| `415` | Media type bukan JSON pada endpoint body |
| `500` | Kegagalan internal tanpa traceback/SQL/path di respons |
| `503` | Lock database melewati timeout 5 detik |

Kontrak lengkap, field request, contoh respons, dan aturan validasi:
[Spesifikasi REST API](docs/API_SPECIFICATION.md).

## Penanganan Error

Validasi dilakukan sebelum lookup barang. Jika payload tidak valid, API
mengembalikan `400` meskipun ID barang yang dikirim juga tidak ada. Operasi tulis
memakai transaksi database eksplisit; jika pencatatan riwayat gagal, stok dan
riwayat tidak berubah.

Sepuluh skenario wajib sudah diverifikasi, termasuk nama kosong, harga negatif,
stok negatif, quantity nol/negatif, stok keluar berlebihan, ID tidak ditemukan,
JSON rusak, field wajib hilang, dan tipe data salah. Respons error tidak memuat
traceback, SQL, path server, atau detail exception.

Rincian perilaku, contoh request, dan bukti state setelah error:
[Penanganan Error](docs/ERROR_HANDLING.md).

## Pengujian

Jalankan seluruh test dari root proyek:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Hasil pengujian terakhir yang tercatat: **242 passed**, exit code 0. Test
menggunakan database sementara melalui `tmp_path`; tidak menyentuh
`data/inventory.db` dan tidak bergantung pada data pengguna.

Cakupan meliputi model, database, service, API, frontend shell, validasi,
rollback, konkurensi, dan lock timeout nyata dengan dua proses. Hasil aktual dan
keterbatasan ada di [Hasil Pengujian](docs/TEST_RESULTS.md).

## Docker

### Build image

```powershell
docker build -t inventory-app .
```

### Jalankan dengan Docker

```powershell
docker volume create inventory-data
docker run --detach --name inventory-app `
  --publish 5000:5000 `
  --volume inventory-data:/app/data `
  inventory-app
```

Akses **http://127.0.0.1:5000/**. Data SQLite disimpan di named volume
`inventory-data` pada `/app/data`; data tetap ada setelah container dihentikan
dan dijalankan ulang.

Hentikan dan hapus container tanpa menghapus volume:

```powershell
docker stop inventory-app
docker rm inventory-app
```

### Docker Compose

```powershell
docker compose up --build -d
docker compose ps
docker compose logs -f inventory
```

Hentikan service:

```powershell
docker compose down
```

Untuk menghapus data juga:

```powershell
docker compose down -v
```

**Peringatan:** `down -v` menghapus named volume dan seluruh data inventaris di
dalamnya.

Docker menggunakan user non-root, host `0.0.0.0` di dalam container, dan
`/app/data/inventory.db` untuk database. Panduan lengkap, command alternatif,
dan troubleshooting container: [Panduan Docker](docs/DOCKER_GUIDE.md).

## Tampilan Aplikasi

UI satu halaman tersedia di `/` dan mencakup dashboard, inventaris, transaksi,
serta riwayat. Repository ini belum menyertakan file screenshot; tidak ada
gambar contoh yang dibuat tanpa verifikasi.

## Troubleshooting

### `ModuleNotFoundError: No module named 'flask'`

Gunakan executable Python dari virtualenv dan instal dependency:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

Pastikan virtualenv dibuat dengan Python 3.12.

### Port 5000 sudah digunakan

Hentikan proses yang memakai port tersebut, atau jalankan versi Docker dengan
port host lain:

```powershell
docker run --rm --publish 5050:5000 inventory-app
```

Akses `http://127.0.0.1:5050/`. Port aplikasi di dalam container tetap 5000.

### Database terkunci

Aplikasi menunggu lock SQLite maksimal 5 detik, lalu mengembalikan `503`.
Tutup proses lain yang menulis ke database dan ulangi permintaan. Aplikasi tidak
melakukan retry otomatis untuk penulisan.

### Barang tidak dapat dihapus

Jika API mengembalikan `409`, barang memiliki riwayat transaksi. Riwayat tidak
dihapus otomatis; pertahankan barang tersebut atau gunakan database baru untuk
skenario pembelajaran.

### Data Docker hilang

Container tanpa volume tidak menyimpan database secara persisten. Gunakan named
volume dan mount ke `/app/data`. Jika bind mount Windows mengalami permission
denied, kembali ke named volume.

### Docker tidak dapat terhubung

Pastikan Docker Desktop/engine berjalan:

```powershell
docker info --format '{{.ServerVersion}} {{.OSType}}'
```

Jika engine belum aktif, buka Docker Desktop dan tunggu sampai engine Linux
tersedia.

## Dokumentasi

- [Rencana proyek](docs/PROJECT_PLAN.md)
- [Spesifikasi REST API](docs/API_SPECIFICATION.md)
- [Desain database](docs/DATABASE_DESIGN.md)
- [Penjelasan OOP](docs/OOP_EXPLANATION.md)
- [Panduan belajar](docs/LEARNING_GUIDE.md)
- [Panduan presentasi](docs/PRESENTATION_GUIDE.md)
- [Penanganan error](docs/ERROR_HANDLING.md)
- [Rencana pengujian](docs/TEST_PLAN.md)
- [Hasil pengujian](docs/TEST_RESULTS.md)
- [Panduan Docker](docs/DOCKER_GUIDE.md)
- [Audit repository](docs/REPOSITORY_AUDIT.md)
- [Audit kualitas akhir](docs/FINAL_AUDIT.md)



## Batasan

- Aplikasi ini untuk pembelajaran lokal, bukan deployment produksi.
- Tidak ada autentikasi, otorisasi, multi-pengguna, rate limiting, atau TLS.
- Container menjalankan Flask development server; untuk produksi dibutuhkan
  WSGI server dan reverse proxy.
- Tidak ada migrasi versi skema, backup otomatis, atau soft-delete.
- Belum ada CI/CD dan screenshot yang disertakan.
- Review independen masih terblokir (`Permission denied: subagent`); audit dan
  verifikasi dilakukan sendiri dengan test, browser, Docker, dan pemeriksaan
  Git yang tercatat di dokumentasi.
