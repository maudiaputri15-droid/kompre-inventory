# Panduan Docker

Status: diimplementasikan dan diverifikasi pada Phase 10, 1 Desember 2026.
Verifikasi dilakukan di Windows dengan Docker Desktop (Docker CLI 29.7.2),
engine Linux, dan Docker Compose v5.4.0. Aplikasi berjalan sebagai user non-root
dan database SQLite disimpan pada named volume.

## 1. Tujuan

Docker dipakai agar aplikasi Flask dapat dijalankan tanpa menginstal Python,
Flask, atau SQLite di host. Data inventaris harus tetap ada ketika container
dihentikan dan dijalankan ulang.

File yang terlibat:

- `Dockerfile` — image aplikasi.
- `.dockerignore` — file yang tidak perlu masuk build context.
- `docker-compose.yml` — service, port, environment, dan named volume.
- `run.py` — entry point yang membaca `INVENTORY_HOST` (default lokal
  `127.0.0.1`; Docker memakai `0.0.0.0`).

## 2. Prasyarat

- Docker Engine atau Docker Desktop yang sedang berjalan.
- Docker Compose v2 (`docker compose`).
- Port host `5000` tersedia, atau gunakan port host lain seperti `5050`.

Periksa engine:

```powershell
docker --version
docker info
docker compose version
```

Jika engine belum berjalan di Windows, buka Docker Desktop dan tunggu sampai
`docker info` menampilkan `OSType: linux`.

## 3. Isi image

| Bagian | Nilai |
|---|---|
| Base image | `python:3.12-slim` |
| Working directory | `/app` |
| Dependency | `requirements.txt` |
| Source | `app/`, `run.py` |
| User runtime | `app` (non-root) |
| Port aplikasi | `5000` |
| Database default | `/app/data/inventory.db` |
| Host binding | `0.0.0.0` |
| Startup | `python run.py` |

Database dibuat otomatis oleh `create_app()` saat container mulai. File
`data/` milik host tidak ikut ke image karena `.dockerignore`; data runtime
disimpan di volume.

## 4. Build image

Dari root proyek:

```powershell
docker build -t inventory-app .
```

Build pertama mengunduh `python:3.12-slim` dan dependency Python. Build
berikutnya memakai cache. Jika ingin build bersih:

```powershell
docker build --no-cache -t inventory-app .
```

Verifikasi image:

```powershell
docker image ls inventory-app
docker inspect inventory-app --format "{{.Config.User}}"
```

## 5. Menjalankan container

### Demo cepat

```powershell
docker run --rm --publish 5000:5000 inventory-app
```

Buka `http://127.0.0.1:5000/`. Container ini tidak memakai volume, jadi data
hilang saat container dihapus.

### Dengan persistensi data

```powershell
docker volume create inventory-data
docker run --detach --name inventory-app --publish 5000:5000 --volume inventory-data:/app/data inventory-app
```

Buka:

- `http://127.0.0.1:5000/` — UI inventaris.
- `http://127.0.0.1:5000/api/dashboard` — dashboard JSON.
- `http://127.0.0.1:5000/api/items` — daftar barang.

Lihat log dan status:

```powershell
docker logs -f inventory-app
docker ps --filter name=inventory-app
```

Hentikan dan hapus container tanpa menghapus volume:

```powershell
docker stop inventory-app
docker rm inventory-app
```

Jalankan lagi dengan volume yang sama untuk mempertahankan data:

```powershell
docker run --detach --name inventory-app --publish 5000:5000 --volume inventory-data:/app/data inventory-app
```

`stop` lalu `start` pada container yang sama juga mempertahankan data:

```powershell
docker stop inventory-app
docker start inventory-app
```

## 6. Menjalankan dengan Docker Compose

Compose membaca `docker-compose.yml`:

```powershell
docker compose up --build -d
docker compose ps
docker compose logs -f inventory
```

Akses UI dan API di `http://127.0.0.1:5000/`.

Hentikan service:

```powershell
docker compose down
```

Data tetap ada di volume Compose. Nama volume diberi prefix project oleh
Compose; periksa dengan:

```powershell
docker volume ls
docker volume inspect kompre-inventory-project_inventory-data
```

Untuk menghapus data juga:

```powershell
docker compose down -v
```

**Peringatan:** `down -v` menghapus named volume dan seluruh data inventaris di
dalamnya. Jangan jalankan pada data yang masih dibutuhkan.

## 7. Persistensi SQLite

Target mount harus direktori `/app/data`, bukan file database. SQLite membuat
file `inventory.db` di dalam direktori itu. Image sudah membuat `/app/data`
dengan pemilik user `app`, sehingga named volume baru dapat ditulis tanpa root.

Verifikasi yang sudah dilakukan:

1. Container dijalankan dengan volume `inventory-phase10-data`.
2. `POST /api/items` membuat barang `Kotak Uji Docker`, stok 7, harga 12500.
3. `GET /api/items/1` berhasil; endpoint riwayat `GET /api/transactions`
   merespons 200 dengan envelope sukses.
4. Container dihentikan dan dijalankan ulang.
5. Barang tetap ada dengan stok 7; dashboard menunjukkan total item 1, total
   stok 7, dan nilai inventaris 87500.
6. Compose juga diuji dengan barang `Uji Compose` stok 3; data tetap ada setelah
   stop/start, lalu stack dan volume uji dibersihkan.

Volume uji tersebut sudah dihapus setelah verifikasi. Langkah verifikasi tidak
menyentuh `data/inventory.db` milik host.

### Bind mount

Bind mount dari Windows ke `/app/data` dapat menyebabkan masalah izin karena
pemilik file berbeda. Untuk penggunaan normal, gunakan named volume. Jika
memakai bind mount, pastikan user container dapat menulis ke direktori host:

```powershell
docker run --rm -p 5000:5000 -v "${PWD}\data:/app/data" inventory-app
```

Jika muncul error permission pada SQLite, kembali ke named volume atau atur
pemilik/izin direktori host secara sadar.

## 8. Verifikasi yang sudah dijalankan

| Pemeriksaan | Expected | Actual | Status |
|---|---|---|---|
| `docker compose config` | Konfigurasi valid; volume dan port benar | Valid; target 5000, volume `inventory-data` | PASS |
| `docker build -t inventory-app .` | Image terbentuk | Image `inventory-app:latest` terbentuk | PASS |
| Container run | Halaman dan API dapat diakses | `/` 200; `/api/dashboard` 200 | PASS |
| Create item di container | 201 dan data tersimpan | 201; ID 1; stok 7 | PASS |
| Restart container | Data tetap ada | Nama/stok/total tetap; nilai 87500 | PASS |
| Non-root | User bukan root | `uid=999(app) gid=999(app)` | PASS |
| File database | Dimiliki user app | `inventory.db` milik `app:app` | PASS |
| Compose up | Build dan service berjalan | Container `inventory-phase10-compose-inventory-1` aktif | PASS |
| Compose restart | Data tetap ada | `Uji Compose` stok 3 tetap ada | PASS |
| Cleanup | Tidak ada container/volume uji | Tidak ada container atau volume `inventory-phase10` | PASS |

Bukti environment saat verifikasi:

```text
Docker version 29.7.2, build a7dcaa6
Docker Compose version v5.4.0
Engine: linux
Image: inventory-app:latest (204 MB disk usage, 49.1 MB content)
```

## 9. Troubleshooting

### `failed to connect to the docker API`

Docker Desktop/engine belum berjalan. Buka Docker Desktop, tunggu, lalu ulangi:

```powershell
docker info --format '{{.ServerVersion}} {{.OSType}}'
```

### Port 5000 sudah dipakai

Gunakan port host lain; port di dalam container tetap 5000:

```powershell
docker run --rm --publish 5050:5000 inventory-app
```

Akses `http://127.0.0.1:5050/`.

### Data hilang setelah container dihapus

Container tanpa volume tidak menyimpan database di host. Gunakan named volume
dan mount ke `/app/data`.

### Database tidak bisa dibuka atau permission denied

Pastikan mount target adalah `/app/data`, bukan file. Untuk bind mount Windows,
gunakan named volume atau perbaiki izin direktori host. Jangan menjalankan
container sebagai root hanya untuk menghindari masalah izin.

### Build memakai cache lama

```powershell
docker build --no-cache -t inventory-app .
docker compose build --no-cache
```

### Melihat log

```powershell
docker logs inventory-app
docker compose logs inventory
```

## 10. Batasan

- Container menjalankan Flask development server. Ini memadai untuk proyek
  pembelajaran lokal, bukan untuk deployment produksi. Untuk produksi, gunakan
  WSGI server seperti Gunicorn dan tambahkan reverse proxy/TLS.
- Belum ada autentikasi, rate limiting, healthcheck, atau restart policy;
  semuanya di luar scope proyek.
- Belum ada mekanisme migrasi skema. Volume dengan database dari versi skema lama
  tidak otomatis diperbarui; siapkan backup dan strategi migrasi terpisah sebelum
  mengganti skema.
- Image memasang `pytest` karena dependency proyek masih satu `requirements.txt`
  untuk lokal dan container. Ini tidak memengaruhi fungsi aplikasi.
- Verifikasi Docker dilakukan pada Docker Desktop Windows dengan engine Linux.
  Perilaku Docker Engine native Linux/macOS dapat berbeda pada detail izin bind
  mount.
- Test aplikasi tidak dijalankan di dalam image karena `tests/` tidak disalin.
  Suite lokal tetap dijalankan terpisah; hasilnya ada di
  [TEST_RESULTS.md](TEST_RESULTS.md).
- Review independen masih terblokir; verifikasi Docker dilakukan sendiri dengan
  build, run, HTTP, restart, dan pemeriksaan volume nyata.

## 11. Perintah ringkas

```powershell
# Build dan jalankan dengan Compose
docker compose up --build -d

# Cek
docker compose ps
docker logs -f inventory

# Hentikan tanpa menghapus data
docker compose down

# Hentikan dan hapus data (hati-hati)
docker compose down -v
```

Untuk menjalankan tanpa Compose:

```powershell
docker build -t inventory-app .
docker volume create inventory-data
docker run -d --name inventory-app -p 5000:5000 -v inventory-data:/app/data inventory-app
```