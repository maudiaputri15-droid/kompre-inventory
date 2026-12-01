# Panduan Presentasi

Status: disusun pada Phase 13, 1 Desember 2026. Panduan ini untuk demonstrasi
langsung selama 10–15 menit. Gunakan aplikasi dan output yang benar-benar
dijalankan; jangan mengarang hasil test, build Docker, atau data pengguna.

## 1. Tujuan presentasi

Menjelaskan bahwa proyek ini bukan sekadar kumpulan file:

- Ada aplikasi inventaris yang benar-benar berjalan.
- Ada aturan bisnis yang menjaga stok tidak negatif dan riwayat tetap konsisten.
- Ada REST API JSON dengan validasi dan error handling.
- Ada OOP yang dipakai, bukan hiasan.
- Ada test, Docker, dokumentasi, dan repository Git yang nyata.

## 2. Persiapan sebelum masuk

1. Pastikan virtualenv dan dependency sudah terpasang.
2. Jalankan test sekali sebelum presentasi:

   ```powershell
   .\.venv\Scripts\python.exe -m pytest -q
   ```

   Hasil yang tercatat: **242 passed**.

3. Siapkan database demo terpisah agar tidak memakai data pengguna:

   ```powershell
   $env:INVENTORY_DATABASE = "$PWD\data\demo-presentasi.db"
   .\.venv\Scripts\python.exe run.py
   ```

   Buka `http://127.0.0.1:5000/`.

4. Siapkan tab browser untuk UI dan satu terminal untuk API/test.
5. Opsional: build image Docker sebelum presentasi agar tidak menunggu:

   ```powershell
   docker build -t inventory-app .
   ```

6. Setelah presentasi, hapus hanya database demo jika sudah dipastikan tidak
   dibutuhkan:

   ```powershell
   Remove-Item .\data\demo-presentasi.db -Force
   ```

   Jangan menghapus database yang berisi data nyata.

## 3. Alokasi waktu 15 menit

| Waktu | Bagian | Yang ditunjukkan |
|---|---|---|
| 0–1 menit | Pembuka | Tujuan, scope, stack |
| 1–3 menit | Demo aplikasi | Tambah barang, stok keluar, riwayat, dashboard |
| 3–5 menit | Dasar pemrograman | Variabel, tipe, operator, kondisi, loop, fungsi, list/dict |
| 5–7 menit | OOP | Class, object, encapsulation, inheritance, polymorphism |
| 7–10 menit | API dan error | JSON, request-response, validasi, status HTTP |
| 10–12 menit | Docker | Build, run, volume, persistensi |
| 12–14 menit | Test dan kegagalan | Pytest, error scenario, rollback/lock |
| 14–15 menit | Penutup | Batasan, pembelajaran, tautan repository |

Jika waktu hanya 10 menit, potong pengulangan demo dan langsung tunjukkan satu
bukti untuk setiap bagian.

## 4. Script per bagian

### 0–1 menit — Pembuka

Ucapkan:

> Proyek ini adalah aplikasi inventaris kecil untuk mencatat barang dan
> pergerakan stok. Saya memakai Python 3.12, Flask, SQLite, JavaScript vanilla,
> pytest, dan Docker. Fokusnya bukan fitur besar, tetapi alur yang lengkap:
> UI, API, validasi, database, test, dan container.

Tunjukkan singkat repository dan `README.md`. Sebutkan bahwa aplikasi berjalan
lokal di `http://127.0.0.1:5000/`.

### 1–3 menit — Demo aplikasi

Lakukan urutan ini:

1. Buka dashboard.
2. Tambah barang:
   - Nama: `Buku Demo`
   - Harga: `5000`
   - Stok awal: `10`
   - Minimum stok: `2`
3. Tunjukkan barang muncul dan riwayat `IN` dengan catatan `Stok awal`.
4. Lakukan stok keluar `3`.
5. Tunjukkan stok menjadi `7`, riwayat bertambah, dan dashboard berubah.
6. Coba stok keluar `99`.
7. Tunjukkan pesan stok tidak cukup; stok tetap `7`.
8. Coba hapus barang tersebut.
9. Tunjukkan `409` karena barang memiliki riwayat.

Jelaskan: stok tidak diedit langsung, tetapi lewat transaksi agar riwayat dan
saldo tetap konsisten.

### 3–5 menit — Dasar pemrograman

Tunjukkan satu atau dua potongan kode, bukan seluruh file.

**Variabel dan tipe data** — `app/models/item.py`:

```python
self._stock = validate_integer(stock, "stock", "Stok", 0, self.MAX_STOCK)
self.name = validate_text(name, "name", "Nama", 100, required=True, trim=True)
```

- `int` untuk harga/stok/quantity.
- `str` untuk nama, kategori, timestamp.
- `bool` untuk `is_low_stock`.
- `None` untuk ID sebelum disimpan.
- `dict` untuk respons API.

**Kondisi dan operator** — `app/models/item.py`:

```python
if self._stock + quantity > self.MAX_STOCK:
    raise ValidationError(...)

if quantity > self._stock:
    raise InsufficientStockError(...)
```

Operator `+`, `-`, `<=`, `>` terlihat langsung. `is_low_stock()` memakai
`stock <= minimum_stock`, termasuk kasus `0 <= 0`.

**Loop, list, dan dictionary** — `app/services/inventory_service.py`:

```python
low_stock_items = [
    item.to_dict() for item in items if item.is_low_stock()
]
inventory_value = 0
for item in items:
    inventory_value += item.price * item.stock
```

- `items` adalah list object `Barang`.
- `low_stock_items` adalah list of dict.
- Loop menghitung total nilai inventaris.
- `to_dict()` menghasilkan dictionary untuk JSON.

**Fungsi** — `app/models/validation.py`:

```python
def validate_integer(value, field, label, minimum, maximum):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(...)
```

Fungsi dipakai ulang oleh model dan service. Ini menghindari duplikasi aturan.

### 5–7 menit — OOP

Buka `app/models/item.py` dan `app/models/transaction.py`.

**Class dan object**

```python
buku = Barang(name="Buku", price=5000, stock=10, minimum_stock=2)
pensil = Barang(name="Pensil", price=2500)
```

Dua object berbeda dari class `Barang`; masing-masing punya state sendiri.

**Encapsulation**

```python
self._stock = validate_integer(...)

@property
def stock(self):
    return self._stock
```

`stock` tidak punya setter. Perubahan hanya melalui `tambah_stok()` dan
`kurangi_stok()`. Dengan begitu aturan stok tidak bisa dilanggar dengan
`barang.stock = 99`.

**Inheritance**

```python
class Transaksi:
    def proses(self):
        raise NotImplementedError(...)

class TransaksiMasuk(Transaksi):
    def proses(self):
        self.barang.tambah_stok(self.quantity)

class TransaksiKeluar(Transaksi):
    def proses(self):
        self.barang.kurangi_stok(self.quantity)
```

`TransaksiMasuk` dan `TransaksiKeluar` mewarisi validasi quantity/notes dari
`Transaksi`, lalu meng-override `proses()`.

**Polymorphism**

Di `InventoryService._record_transaction()`:

```python
transaksi = transaction_class(barang, quantity, notes)
transaksi.proses()
```

Service memilih `TransaksiMasuk` atau `TransaksiKeluar`, lalu memanggil
`proses()` lewat kontrak yang sama. Pemanggil tidak perlu menulis
`if jenis == 'IN'` untuk mengubah stok.

Bukti test:

- `test_stock_is_read_only_from_outside`
- `test_transactions_run_polymorphically_through_the_base_contract`

### 7–10 menit — API, JSON, validasi, error

Buka `app/routes/common.py`, `app/routes/errors.py`, dan
`app/services/inventory_service.py`.

Alur request:

```text
Browser
  -> Flask route
  -> parse_json_object()
  -> InventoryService
  -> Barang / Transaksi
  -> SQLite
  -> success_response() / error handler
  -> JSON
```

Tunjukkan contoh sukses:

```json
{
  "success": true,
  "message": "Barang berhasil dibuat",
  "data": {
    "id": 1,
    "name": "Buku Demo",
    "stock": 10
  }
}
```

Tunjukkan contoh error validasi:

```json
{
  "success": false,
  "message": "Validasi gagal",
  "errors": {
    "price": "Harga harus antara 0 dan 1000000000"
  }
}
```

Jelaskan aturan penting:

- Request body harus JSON; media type salah → `415`.
- Body rusak/kosong/non-object → `400`.
- Validasi payload dilakukan sebelum lookup barang.
- ID tidak ditemukan → `404`.
- Hapus barang ber-riwayat → `409`.
- Lock database lebih dari 5 detik → `503`.
- Exception tak terduga → `500` tanpa traceback/SQL/path di respons.

Demo API di PowerShell (dengan server lokal aktif):

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:5000/api/dashboard"

curl.exe -i -X POST "http://127.0.0.1:5000/api/transactions/out" `
  -H "Content-Type: application/json" `
  -d '{"item_id":1,"quantity":99}'
```

Ganti `item_id` dengan ID barang yang benar-benar tampil di UI. Jika stok hanya
`7`, respons harus `400` dengan pesan stok tidak mencukupi, dan stok tidak
berubah. `curl.exe -i` menampilkan status dan body sehingga error dapat
dijelaskan langsung.

### 10–12 menit — Docker

Tunjukkan `Dockerfile` dan `docker-compose.yml`.

Poin Dockerfile:

- Base image `python:3.12-slim`.
- Dependency dipasang lebih dahulu agar cache efisien.
- Source disalin setelah dependency.
- User runtime non-root `app`.
- Database di `/app/data/inventory.db`.
- `EXPOSE 5000`; perintah `python run.py`.
- Host bind `0.0.0.0` melalui environment.

Jalankan:

```powershell
docker build -t inventory-app .
docker run --detach --name inventory-demo `
  --publish 5000:5000 `
  --volume inventory-data:/app/data `
  inventory-app
```

Named volume `inventory-data` dibuat otomatis jika belum ada.

Buka `http://127.0.0.1:5000/`. Tunjukkan data yang sudah dibuat tetap ada
setelah container dihentikan dan dijalankan ulang:

```powershell
docker stop inventory-demo
docker start inventory-demo
```

Alternatif Compose:

```powershell
docker compose up --build -d
docker compose ps
```

Jelaskan bahwa volume menyimpan SQLite di luar lifecycle container. Jangan
menjalankan `docker compose down -v` pada data yang masih dibutuhkan.

Jika Docker Desktop tidak aktif, jangan mengklaim demo container berhasil.
Tunjukkan `docs/DOCKER_GUIDE.md` dan hasil verifikasi Phase 10 yang tercatat.

### 12–14 menit — Test dan skenario gagal

Tunjukkan satu run fokus yang cepat:

```powershell
.\.venv\Scripts\python.exe -m pytest `
  "tests/test_api.py::test_stock_out_insufficient_returns_400_and_leaves_state" `
  "tests/test_models.py::test_stock_is_read_only_from_outside" -q
```

Jelaskan bahwa seluruh suite memiliki **242 test** dan test memakai database
sementara `tmp_path`, bukan database pengguna.

Skenario wajib yang sudah diverifikasi:

1. Barang tanpa nama.
2. Harga negatif.
3. Stok negatif.
4. Quantity nol.
5. Quantity negatif.
6. Stok keluar melebihi stok.
7. ID barang tidak ditemukan.
8. JSON rusak.
9. Field wajib hilang.
10. Tipe data salah.

Tambahkan dua bukti penting:

- Rollback: jika insert riwayat gagal, perubahan stok dibatalkan.
- Konkurensi/lock: dua proses menulis stok tidak membuat stok negatif; lock
  timeout nyata menghasilkan `503`.

Jangan menampilkan angka test sebagai klaim tanpa output. Jika menjalankan
hanya dua test, katakan "dua test fokus ini lulus", bukan "seluruh 242 baru saja
lulus".

### 14–15 menit — Penutup

Ringkas:

- Aplikasi berjalan lokal dan Docker.
- Data persisten melalui SQLite dan named volume.
- API JSON memiliki validasi dan error yang konsisten.
- OOP menjaga invariant stok.
- Test membuktikan alur sukses, gagal, rollback, dan konkurensi.
- Repository terdokumentasi dan memiliki riwayat commit nyata.

Sebutkan batasan:

- Tanpa autentikasi, multi-pengguna, TLS, rate limiting, dan migrasi skema.
- Flask development server, bukan server produksi.
- Tidak ada CI/CD dan screenshot di repository.
- Review independen belum tersedia; verifikasi dilakukan sendiri dan tercatat.

Tutup dengan tautan repository dan dokumentasi.

## 5. Pertanyaan yang mungkin muncul

| Pertanyaan | Jawaban ringkas |
|---|---|
| Mengapa memakai SQLite? | Kebutuhan proyek kecil, tanpa server database terpisah, mudah dipahami dan dijalankan. |
| Mengapa tidak memakai ORM? | Agar SQL, constraint, transaksi, dan parameterisasi terlihat langsung untuk pembelajaran. |
| Bagaimana stok dicegah negatif? | Model menolak quantity berlebih, service memakai transaksi, database memiliki CHECK stok. |
| Mengapa stok tidak bisa diedit lewat PUT? | Agar setiap perubahan stok selalu memiliki transaksi dan riwayat yang konsisten. |
| Mengapa delete ber-riwayat menghasilkan 409? | Riwayat tidak boleh hilang diam-diam; FK `ON DELETE RESTRICT` menjadi perlindungan terakhir. |
| Di mana atomicity? | `BEGIN IMMEDIATE`, update stok, insert riwayat, lalu `COMMIT`; exception memicu `ROLLBACK`. |
| Mengapa `inventory_value` string? | Nilai rupiah bisa besar; integer Python dihitung eksak lalu dikirim sebagai string digit. |
| Apa arti low stock? | `stock <= minimum_stock`; contoh stok 0 dan minimum 0 dianggap low stock. |
| Bagaimana error tidak membocorkan detail? | Handler memetakan exception ke pesan umum; traceback hanya ke log server. |
| Bagaimana data Docker bertahan? | Named volume dipasang di `/app/data`, tempat SQLite menulis database. |
| Apa yang belum dibuat? | Autentikasi, multi-pengguna, migrasi skema, CI/CD, production WSGI server. |
| Apakah ini pekerjaan sendiri? | Jawab jujur sesuai kontribusi dan pemahaman; tunjukkan file, commit, dan test yang benar-benar dipahami. |

## 6. Bukti yang bisa ditunjukkan

| Klaim | Bukti |
|---|---|
| Test lulus | Output `pytest -q`: 242 passed |
| API berfungsi | Request/response nyata atau test API |
| Stok tidak negatif | Test model, service, dan API |
| Rollback | `test_create_item_rolls_back_when_opening_history_fails`, `test_stock_transaction_rolls_back_when_history_insert_fails` |
| Lock timeout | `test_real_database_lock_from_another_process_returns_503` |
| Docker | Build/run/restart dan named volume pada `docs/DOCKER_GUIDE.md` |
| Repository | `git log`, `git status`, dan `docs/REPOSITORY_AUDIT.md` |

## 7. Jika demo gagal

- Jangan mengubah output atau mengarang hasil.
- Gunakan test client/pytest untuk menunjukkan kontrak yang sama.
- Tunjukkan dokumentasi dan kode yang relevan.
- Sebutkan batasan environment secara jujur.
- Jika Docker tidak aktif, tampilkan perintah yang sudah terdokumentasi dan
  hasil verifikasi sebelumnya tanpa mengklaim run baru.

## 8. Checklist penutup

- [ ] Database demo terpisah dari data pengguna.
- [ ] Server lokal berjalan dan halaman dapat dibuka.
- [ ] Satu alur sukses ditunjukkan.
- [ ] Satu error validasi ditunjukkan.
- [ ] Kode OOP dan API ditunjukkan.
- [ ] Docker ditunjukkan atau batasannya dijelaskan.
- [ ] Test dijalankan dan output dibaca.
- [ ] Batasan dan repository disebutkan.
- [ ] Tidak ada hasil yang dikarang.