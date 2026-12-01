# Panduan Belajar — Inventory Management System

Status: disusun pada Phase 13, 1 Desember 2026.

Dokumen ini membantu memahami kode yang benar-benar ada di proyek, bukan
menghafal jawaban presentasi. Panduan ini tidak mengklaim bahwa pembaca adalah
penulis tunggal seluruh kode. Saat presentasi, jelaskan bagian yang benar-benar
dipahami dan tunjukkan bukti yang benar-benar dijalankan.

## 1. Cara memakai panduan ini

1. Baca satu bagian.
2. Buka file yang disebut.
3. Jalankan test atau aplikasi untuk melihat perilakunya.
4. Jawab pertanyaan latihan tanpa melihat kunci.
5. Jika salah, telusuri lagi kode dan test-nya.

Jangan hanya membaca output di dokumen. Output dapat berubah jika kode berubah;
kode dan test adalah sumber utama.

## 2. Gambaran besar aplikasi

Alur satu request:

```text
Browser (HTML/CSS/JavaScript)
  -> Fetch API
  -> Flask route
  -> parse JSON dan path
  -> InventoryService
  -> Barang / Transaksi
  -> SQLite
  -> success_response() atau error handler
  -> JSON kembali ke browser
```

Pembagian tanggung jawab:

| Lapisan | File utama | Tanggung jawab |
|---|---|---|
| Halaman | `app/templates/index.html`, `app/static/js/app.js` | Tampilan, form, Fetch API, state UI |
| Route | `app/routes/items.py`, `transactions.py`, `dashboard.py` | HTTP, parsing, status, respons |
| Service | `app/services/inventory_service.py` | Use case, validasi, lookup, batas transaksi |
| Model | `app/models/item.py`, `transaction.py` | Invariant stok dan perilaku domain |
| Database | `app/database/db.py` | Koneksi, skema, constraint, lifecycle |
| Error | `app/routes/errors.py` | Envelope JSON yang konsisten dan aman |

Prinsip pentingnya: route tidak menghitung stok sendiri, dan model tidak tahu
tentang HTTP. Perubahan stok terjadi di service melalui object `Barang` dan
subclass `Transaksi`.

## 3. Dasar pemrograman di proyek

### 3.1 Variabel dan tipe data

Contoh dari `app/models/item.py`:

```python
self.price = validate_integer(price, "price", "Harga", 0, self.MAX_PRICE)
self._stock = validate_integer(stock, "stock", "Stok", 0, self.MAX_STOCK)
self.name = validate_text(name, "name", "Nama", 100, required=True, trim=True)
```

- `int`: harga, stok, minimum stok, quantity, ID.
- `str`: nama, deskripsi, kategori, catatan, timestamp ISO.
- `bool`: hasil `is_low_stock()`.
- `None`: ID sebelum record disimpan.
- `dict`: payload JSON dan representasi API.
- `list`: daftar barang, daftar riwayat, daftar item stok rendah.

Validasi tipe ada di `app/models/validation.py`. `validate_integer()` menolak
`bool`, `float`, dan string angka. Jadi `True` tidak dianggap `1`, dan `"10"`
tidak otomatis diubah menjadi angka.

### 3.2 Operator

Contoh nyata:

```python
if self._stock + quantity > self.MAX_STOCK:
    raise ValidationError(...)

if quantity > self._stock:
    raise InsufficientStockError(...)

self._stock -= quantity
```

Operator yang dipakai:

- Aritmetika: `+`, `-`, `*`.
- Perbandingan: `>`, `<=`.
- Logika: `and`, `or`, `not`.
- Keanggotaan: `in` untuk mengecek field payload.
- Indexing: `payload["name"]` dan `row["stock"]`.

### 3.3 Kondisi

`InventoryService.create_item()` memakai kondisi untuk menentukan apakah stok
awal perlu dicatat sebagai transaksi:

```python
opening = None
if initial_stock > 0:
    opening = TransaksiMasuk(barang, initial_stock, "Stok awal")
    opening.created_at = now
    opening.proses()
```

`Barang.is_low_stock()` memakai:

```python
return self._stock <= self.minimum_stock
```

Artinya stok sama dengan minimum sudah dianggap rendah. Jika stok `0` dan
minimum `0`, barang tetap dianggap low stock.

### 3.4 Loop

`InventoryService._check_fields()` memeriksa field yang tidak dikenal dan field
wajib:

```python
for field in payload:
    if field not in allowed:
        raise ValidationError(...)

for field in required:
    if field not in payload:
        raise ValidationError(...)
```

`dashboard()` memakai loop untuk menghitung nilai inventaris:

```python
inventory_value = 0
for item in items:
    inventory_value += item.price * item.stock
```

### 3.5 Fungsi dan method

- `validate_integer()` dan `validate_text()` adalah fungsi biasa yang dipakai
  ulang.
- `Barang.tambah_stok()`, `kurangi_stok()`, dan `is_low_stock()` adalah method
  yang mengubah atau membaca state object.
- `InventoryService.create_item()` adalah method use case.
- `success_response()` dan `error_response()` adalah helper respons HTTP.

Fungsi membantu memisahkan aturan yang dapat diuji dari route dan tampilan.

### 3.6 List dan dictionary

Contoh list of object dan list of dictionary:

```python
rows = self.db.execute("SELECT * FROM items ORDER BY id").fetchall()
return [self._row_to_barang(row).to_dict() for row in rows]
```

Contoh dictionary untuk respons:

```python
return {
    "total_items": len(items),
    "total_stock": sum(item.stock for item in items),
    "low_stock_count": len(low_stock_items),
    "low_stock_items": low_stock_items,
    "recent_transactions": [...],
    "inventory_value": str(inventory_value),
}
```

List comprehension `[...]` adalah cara ringkas membuat list baru dari loop.
`sum(...)` juga memakai iterasi.

### 3.7 Exception

`ValidationError` membawa pesan dan nama field:

```python
class ValidationError(ValueError):
    def __init__(self, message: str, field: str | None = None):
        super().__init__(message)
        self.message = message
        self.field = field
```

`InsufficientStockError` adalah subclass `ValidationError`. Service dan route
tidak perlu menebak pesan; handler dapat memetakan field dan status dengan
konsisten.

## 4. OOP yang benar-benar dipakai

### 4.1 Class dan object

`Barang` adalah class; object dibuat saat membaca database atau menerima input:

```python
buku = Barang(name="Buku", price=5000, stock=10, minimum_stock=2)
pensil = Barang(name="Pensil", price=2500)
```

Masing-masing object punya state sendiri. `buku.stock` bernilai `10`, sedangkan
`pensil.stock` bernilai `0`.

### 4.2 Encapsulation

Di `app/models/item.py`, stok disimpan sebagai `_stock`:

```python
self._stock = validate_integer(stock, "stock", "Stok", 0, self.MAX_STOCK)

@property
def stock(self) -> int:
    return self._stock
```

Property `stock` hanya punya getter. Tidak ada setter. Karena itu:

```python
buku.stock = 99
```

akan gagal, dan perubahan harus melalui:

```python
buku.tambah_stok(5)
buku.kurangi_stok(3)
```

Kedua method memvalidasi quantity positif dan batas stok. Ini adalah
encapsulation yang menjaga invariant, bukan sekadar membuat atribut bernama
underscore.

### 4.3 Inheritance

`Transaksi` adalah base class:

```python
class Transaksi:
    TRANSACTION_TYPE = None

    def proses(self):
        raise NotImplementedError(...)

class TransaksiMasuk(Transaksi):
    TRANSACTION_TYPE = "IN"

    def proses(self):
        self.barang.tambah_stok(self.quantity)
        return self.barang

class TransaksiKeluar(Transaksi):
    TRANSACTION_TYPE = "OUT"

    def proses(self):
        self.barang.kurangi_stok(self.quantity)
        return self.barang
```

Subclass mewarisi validasi `barang`, `quantity`, dan `notes` dari `Transaksi`,
lalu meng-override perilaku `proses()`.

### 4.4 Polymorphism

Di `InventoryService._record_transaction()`:

```python
transaksi = transaction_class(barang, quantity, notes)
transaksi.created_at = utc_now()
transaksi.proses()
```

`stock_in()` mengirim `TransaksiMasuk`; `stock_out()` mengirim
`TransaksiKeluar`. Service memanggil `proses()` lewat kontrak yang sama tanpa
menulis cabang `if tipe == "IN"`.

Bukti test:

- `tests/test_models.py::test_transactions_run_polymorphically_through_the_base_contract`
- `tests/test_models.py::test_stock_is_read_only_from_outside`
- `tests/test_services.py` menguji stok masuk/keluar dan rollback.

## 5. Database dan invariant

Skema ada di `app/database/db.py`:

- `items`: ID, nama, deskripsi, kategori, harga, stok, minimum stok, timestamp.
- `transactions`: ID, `item_id`, tipe `IN`/`OUT`, quantity, notes, timestamp.

Constraint penting:

- `id > 0`
- Nama wajib setelah trim, panjang 1–100.
- Harga integer 0–1.000.000.000.
- Stok dan minimum stok integer 0–1.000.000.
- `transaction_type` hanya `IN` atau `OUT`.
- Quantity transaksi positif.
- Foreign key `transactions.item_id -> items.id` dengan `ON DELETE RESTRICT`.

Database juga memakai `PRAGMA foreign_keys = ON`. Parameterized SQL dipakai
untuk semua nilai dari pengguna; nilai tidak disisipkan ke string SQL.

### 5.1 Mengapa stok tidak boleh diedit langsung

Jika stok diedit tanpa transaksi, total `IN - OUT` tidak lagi sama dengan stok.
Karena itu:

- `PUT /api/items/<id>` menolak field `stock`.
- Stok awal positif dicatat sebagai transaksi `IN` dengan catatan `Stok awal`.
- Stok hanya berubah melalui `POST /api/transactions/in` atau `/out`.

### 5.2 Atomicity

`_record_transaction()` memakai:

```python
self.db.execute("BEGIN IMMEDIATE")
try:
    ...
    self.db.execute("UPDATE items SET stock = ?, updated_at = ? WHERE id = ?", ...)
    self._insert_transaction(transaksi)
    self.db.commit()
except Exception:
    self.db.rollback()
    raise
```

Jika update stok berhasil tetapi insert riwayat gagal, `rollback()` membatalkan
keduanya. Jika ada error lain, transaksi database juga dibatalkan.

`BEGIN IMMEDIATE` mengambil write lock lebih awal. Ini membantu mencegah dua
penulis membaca stok lama secara bersamaan. Lock timeout yang nyata diuji dan
dipetakan menjadi HTTP `503`.

### 5.3 Stok rendah dan nilai inventaris

```python
low_stock_items = [
    item.to_dict() for item in items if item.is_low_stock()
]

inventory_value = 0
for item in items:
    inventory_value += item.price * item.stock
```

Nilai inventaris dihitung dengan integer Python agar eksak, lalu dikirim
sebagai string digit. Ini menghindari pembulatan floating point dan masalah
presisi JavaScript untuk angka yang sangat besar.

### 5.4 Penghapusan dan riwayat

Riwayat transaksi tidak boleh hilang diam-diam. Service memeriksa jumlah
riwayat sebelum menghapus. Jika ada riwayat:

- service melempar `ConflictError`;
- route mengembalikan `409`;
- foreign key `ON DELETE RESTRICT` menjadi perlindungan terakhir.

Barang dengan stok awal positif memiliki riwayat `IN`, sehingga tidak dapat
dihapus meskipun stoknya sudah habis.

## 6. REST API, JSON, dan error

Endpoint:

| Method | URL | Fungsi |
|---|---|---|
| GET | `/api/items` | Daftar barang |
| POST | `/api/items` | Tambah barang |
| GET | `/api/items/<id>` | Detail barang |
| PUT | `/api/items/<id>` | Ubah metadata |
| DELETE | `/api/items/<id>` | Hapus jika tanpa riwayat |
| POST | `/api/transactions/in` | Stok masuk |
| POST | `/api/transactions/out` | Stok keluar |
| GET | `/api/transactions` | Riwayat |
| GET | `/api/dashboard` | Ringkasan dashboard |

Envelope sukses:

```json
{
  "success": true,
  "message": "Barang berhasil dibuat",
  "data": {}
}
```

Envelope error:

```json
{
  "success": false,
  "message": "Validasi gagal",
  "errors": {
    "price": "Harga harus antara 0 dan 1000000000"
  }
}
```

### 6.1 Alur validasi

`app/routes/common.py`:

```python
def parse_json_object() -> dict:
    if not request.is_json:
        abort(415)
    try:
        payload = request.get_json(silent=False)
    except BadRequest as error:
        raise ValidationError("Body JSON tidak valid", "body") from error
    if not isinstance(payload, dict):
        raise ValidationError("Body harus berupa objek JSON", "body")
    return payload
```

Urutan yang penting:

1. Content-Type harus JSON.
2. Body harus dapat di-decode.
3. Body harus object, bukan array/string.
4. Service memeriksa field yang tidak dikenal dan field wajib.
5. Model memvalidasi tipe dan rentang.
6. Baru setelah payload valid, service mencari barang.

Dengan urutan ini, payload yang salah tidak bisa menimpa data atau memicu
lookup yang tidak perlu.

### 6.2 Status HTTP yang digunakan

| Status | Arti di proyek ini |
|---|---|
| 200 | GET/PUT/DELETE sukses |
| 201 | POST create/transaksi sukses |
| 400 | JSON/field/nilai validasi gagal; stok tidak cukup |
| 404 | ID atau endpoint tidak ditemukan |
| 405 | Method tidak didukung |
| 409 | Hapus barang yang punya riwayat |
| 415 | Content-Type bukan JSON |
| 500 | Exception tak terduga; pesan aman |
| 503 | Database terkunci melebihi batas |

`app/routes/errors.py` mendaftarkan handler untuk `ValidationError`,
`InsufficientStockError`, `NotFoundError`, `ConflictError`, `HTTPException`,
`sqlite3` error, dan exception umum. Detail internal hanya masuk log server,
bukan respons pengguna.

## 7. Frontend

Frontend ada di `app/templates/index.html`, `app/static/css/style.css`, dan
`app/static/js/app.js`. Tidak ada framework frontend.

Alur JavaScript:

- `request()` memanggil `fetch()` dan memeriksa envelope.
- `loadAll()` memuat dashboard, barang, dan riwayat.
- `renderDashboard()`, `renderInventory()`, dan `renderHistory()` mengisi UI.
- `setFieldErrors()` menampilkan error per field.
- `showToast()` menampilkan sukses/gagal.
- `beginRequest()` dan `endRequest()` mengatur loading state.
- `validateItem()` memberi validasi awal pada form barang; form transaksi juga
  memeriksa ID barang dan quantity sebelum dikirim.

Validasi browser bukan pengganti validasi server. Server tetap memeriksa semua
input karena request dapat dikirim tanpa melewati UI.

## 8. Docker

`Dockerfile`:

- Base image `python:3.12-slim`.
- `requirements.txt` disalin dan dipasang lebih dahulu.
- Source disalin setelah dependency.
- User non-root `app` dibuat.
- Direktori `/app/data` dimiliki user tersebut.
- Database di `/app/data/inventory.db`.
- `EXPOSE 5000`.
- Perintah akhir `python run.py`.

`docker-compose.yml` memakai named volume `inventory-data:/app/data`. Volume
membuat database tetap ada saat container dibuat ulang. Jangan memakai
`docker compose down -v` jika data masih dibutuhkan.

Host lokal default `127.0.0.1`; container memakai environment
`INVENTORY_HOST=0.0.0.0` agar port dapat dipublikasikan.

## 9. Testing dan skenario gagal

Total test yang tercatat: **242 test lulus**.

| File | Jumlah | Fokus |
|---|---:|---|
| `tests/test_models.py` | 62 | `Barang`, transaksi, encapsulation, polymorphism |
| `tests/test_database.py` | 37 | Skema, constraint, foreign key, koneksi |
| `tests/test_services.py` | 61 | CRUD, stok, rollback, dashboard, konkurensi |
| `tests/test_api.py` | 69 | Endpoint, JSON, status, error, lock nyata |
| `tests/test_frontend.py` | 4 | Bukti statis integrasi frontend |
| `tests/test_setup.py` | 9 | Factory, konfigurasi, smoke setup |

Test memakai `tmp_path` dan database sementara. Test tidak memakai
`data/inventory.db` milik pengguna.

Sepuluh skenario error yang harus dipahami:

1. Barang tanpa nama -> `400`.
2. Harga negatif -> `400`.
3. Stok negatif -> `400`.
4. Quantity nol -> `400`.
5. Quantity negatif -> `400`.
6. Stok keluar melebihi stok -> `400`, stok tidak berubah.
7. ID barang tidak ditemukan -> `404`.
8. JSON rusak -> `400`.
9. Field wajib hilang -> `400`.
10. Tipe data salah -> `400`.

Bukti tambahan:

- `test_create_item_rolls_back_when_opening_history_fails`
- `test_stock_transaction_rolls_back_when_history_insert_fails`
- `test_real_database_lock_from_another_process_returns_503`
- `test_stock_out_insufficient_returns_400_and_leaves_state`

Test frontend memeriksa bukti statis (misalnya referensi endpoint dan handler).
Pemeriksaan browser manual pernah dilakukan untuk integrasi UI; test tersebut
bukan browser automation.

### Menjalankan test

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Dua test fokus:

```powershell
.\.venv\Scripts\python.exe -m pytest `
  "tests/test_api.py::test_stock_out_insufficient_returns_400_and_leaves_state" `
  "tests/test_models.py::test_stock_is_read_only_from_outside" -q
```

## 10. Latihan konsep dan kunci ringkas

Jawab dahulu, lalu bandingkan.

1. **Di lapisan apa saja invariant stok dijaga?**

   Model menolak quantity tidak valid dan stok berlebih; service memakai
   transaksi database; skema database memiliki `CHECK` stok dan quantity.

2. **Mengapa `stock` hanya punya getter?**

   Agar perubahan stok selalu melalui method yang memvalidasi batas dan
   mencatat transaksi, bukan lewat assignment langsung.

3. **Apa yang terjadi pada `barang.stock = 99`?**

   `AttributeError` karena property tidak memiliki setter.

4. **Mengapa `is_low_stock()` memakai `<=`, bukan `<`?**

   Stok yang sama dengan minimum sudah perlu perhatian. Aturan proyek adalah
   `stock <= minimum_stock`, termasuk `0 <= 0`.

5. **Di mana inheritance terlihat?**

   `TransaksiMasuk` dan `TransaksiKeluar` mewarisi `Transaksi`.

6. **Di mana polymorphism terlihat?**

   Service memilih subclass lalu memanggil `transaksi.proses()` melalui
   kontrak base class yang sama.

7. **Mengapa `InsufficientStockError` subclass `ValidationError`?**

   Karena stok tidak cukup adalah kegagalan validasi input pada field quantity;
   subclass membawa field dan ditangani sebagai `400`.

8. **Mengapa stok awal positif membuat transaksi?**

   Agar saldo stok selalu memiliki jejak ledger dan total `IN - OUT` konsisten.

9. **Mengapa memakai `BEGIN IMMEDIATE`?**

   Untuk mengambil write lock lebih awal sehingga dua penulis tidak memakai
   saldo stok lama secara bersamaan.

10. **Mengapa update barang menolak field `stock`?**

    Perubahan stok harus melalui transaksi agar riwayat dan saldo tetap
    konsisten.

11. **Mengapa menghapus barang ber-riwayat menghasilkan `409`?**

    Riwayat tidak boleh hilang diam-diam; penghapusan ditolak dan foreign key
    `ON DELETE RESTRICT` melindungi di level database.

12. **Apa perbedaan `400`, `404`, `409`, `415`, dan `503`?**

    `400` input tidak valid; `404` resource/endpoint tidak ditemukan; `409`
    konflik karena riwayat; `415` media type salah; `503` database terkunci.

13. **Mengapa `inventory_value` dikirim sebagai string?**

    Perhitungan dilakukan dengan integer Python agar eksak, lalu dikirim
    sebagai string digit untuk menghindari kehilangan presisi di JavaScript.

14. **Mengapa test memakai `tmp_path`?**

    Agar test terisolasi dan tidak menyentuh database pengguna.

15. **Apa fungsi named volume Docker?**

    Menyimpan SQLite di luar lifecycle container agar data tetap ada saat
    container dihentikan atau dibuat ulang.

16. **Apa yang tidak termasuk scope?**

    Autentikasi, multi-pengguna, TLS, rate limiting, migrasi skema otomatis,
    CI/CD, dan production WSGI server.

## 11. Latihan praktik

Lakukan hanya dengan database demo atau database test. Jangan memakai data
pengguna.

1. **Jalankan seluruh test.**

   Perintah: `pytest -q`.

   Bukti yang diharapkan: ringkasan `242 passed`.

2. **Jalankan dua test fokus.**

   Gunakan perintah pada bagian 9. Baca nama test dan pastikan keduanya lulus.

3. **Buat barang lewat UI.**

   Nama `Buku Latihan`, harga `5000`, stok awal `10`, minimum `2`.

   Periksa: barang muncul, stok `10`, riwayat `IN` dengan catatan `Stok awal`.

4. **Lakukan stok keluar `3`.**

   Periksa: stok menjadi `7`, riwayat `OUT` bertambah, dashboard berubah.

5. **Coba stok keluar `99`.**

   Periksa: respons `400`, pesan stok tidak mencukupi, stok tetap `7`, tidak ada
   riwayat baru.

6. **Hapus barang yang punya riwayat.**

   Periksa: respons `409`, barang tetap ada.

7. **Telusuri satu request API.**

   Buka `app/routes/transactions.py`, `app/routes/common.py`,
   `app/services/inventory_service.py`, dan `app/models/transaction.py`.
   Jelaskan alur dari JSON sampai perubahan stok dalam dua menit.

8. **Periksa skema.**

   Buka `app/database/db.py`. Sebutkan tiga constraint yang melindungi stok,
   harga, dan tipe transaksi.

9. **Jalankan Docker jika tersedia.**

   Build, jalankan dengan volume, buat data, restart container, dan periksa data
   masih ada. Jika Docker tidak tersedia, jangan mengklaim sudah menjalankannya.

10. **Jelaskan satu kegagalan.**

    Pilih rollback atau lock timeout. Jelaskan penyebab, status HTTP, dan bukti
    test-nya.

## 12. Cara menjelaskan dengan jujur

- Tunjukkan file dan test yang benar-benar dibuka.
- Bedakan "sudah dijalankan sekarang" dari "tercatat pernah diverifikasi".
- Jika tidak tahu, katakan belum tahu dan telusuri kode/test.
- Jangan mengarang screenshot, commit, hasil Docker, atau review independen.
- Jangan mengklaim fitur yang tidak ada, misalnya autentikasi atau migrasi.
- Jelaskan batasan proyek dengan tenang; batasan bukan kegagalan presentasi.
- Jika ditanya authorship, jawab sesuai kontribusi nyata. Panduan ini tidak
  menetapkan siapa penulisnya.

## 13. Referensi

- [README](../README.md)
- [Rencana proyek](PROJECT_PLAN.md)
- [Penjelasan OOP](OOP_EXPLANATION.md)
- [Spesifikasi API](API_SPECIFICATION.md)
- [Desain database](DATABASE_DESIGN.md)
- [Penanganan error](ERROR_HANDLING.md)
- [Rencana test](TEST_PLAN.md)
- [Hasil test](TEST_RESULTS.md)
- [Panduan Docker](DOCKER_GUIDE.md)
- [Audit repository](REPOSITORY_AUDIT.md)
- [Panduan presentasi](PRESENTATION_GUIDE.md)
