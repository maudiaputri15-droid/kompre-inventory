# Penanganan Error

Status: diverifikasi pada Phase 8 dan diperluas pada Phase 9, 1 Desember 2026.
Dokumen ini menjelaskan kontrak error yang sudah diimplementasikan pada Phase 6
dan membuktikan sepuluh skenario wajib Phase 8. Tidak ada perubahan kode
aplikasi pada Phase 8 karena handler dan validasi yang dibutuhkan sudah ada;
yang ditambahkan adalah verifikasi, dokumentasi, dan koreksi contoh pesan di
[API_SPECIFICATION.md](API_SPECIFICATION.md). Phase 9 menambahkan test integrasi
lock timeout nyata dengan dua proses.

## 1. Tujuan

Semua kegagalan API harus:

1. Memakai format JSON yang sama.
2. Memakai status HTTP yang sesuai.
3. Memberi pesan yang dapat dipahami pengguna.
4. Tidak membocorkan traceback, SQL, path server, atau detail internal.
5. Tidak meninggalkan perubahan data parsial.
6. Tidak membuat proses aplikasi berhenti.

## 2. Alur satu request error

```text
Client
  -> route API
     -> parse_json_object()
        -> 415 bila Content-Type bukan JSON
        -> 400 bila body kosong, rusak, null, array, atau scalar
     -> InventoryService
        -> validasi field dan aturan domain
        -> 404 bila barang tidak ada
        -> 409 bila delete ditolak karena ada riwayat
        -> BEGIN IMMEDIATE, write, COMMIT
        -> exception saat write: ROLLBACK
     -> error handler
        -> envelope JSON + log internal
  <- response JSON tanpa detail internal
```

Validasi payload dilakukan sebelum lookup barang. Jadi payload yang salah tetap
mendapat `400` walaupun ID barang yang dikirim juga tidak ada. Aturan ini diuji
oleh `test_update_missing_item_still_validates_payload_first` dan
`test_stock_payload_is_validated_before_lookup`.

## 3. Format envelope

Error selalu berbentuk:

```json
{
  "success": false,
  "message": "Pesan ringkas untuk pengguna",
  "errors": {
    "nama_field": "Pesan yang dapat ditampilkan di dekat field"
  }
}
```

`success` selalu boolean `false`, `message` selalu string, dan `errors` selalu
objek. Untuk `404`, `409`, `500`, dan `503`, `errors` dapat berupa objek kosong
karena tidak ada field input yang perlu ditandai.

Contoh validasi aktual:

```json
{
  "success": false,
  "message": "Validasi gagal",
  "errors": {
    "name": "Nama wajib diisi"
  }
}
```

Contoh stok tidak cukup:

```json
{
  "success": false,
  "message": "Stok tidak mencukupi",
  "errors": {
    "quantity": "Stok tidak mencukupi. Tersedia 5"
  }
}
```

Contoh barang tidak ditemukan:

```json
{
  "success": false,
  "message": "Barang tidak ditemukan",
  "errors": {}
}
```

## 4. Pemetaan status HTTP

| HTTP | Kondisi | Penanganan |
|---|---|---|
| 400 | Validasi field, stok tidak cukup, stok melebihi batas, body/JSON tidak valid, ID path di luar rentang | `ValidationError`, `InsufficientStockError`, `BadRequest` |
| 404 | Barang tidak ditemukan atau route API tidak dikenal | `NotFoundError`, `HTTPException` |
| 405 | Method tidak didukung | `HTTPException` |
| 409 | Barang tidak boleh dihapus karena memiliki riwayat | `ConflictError` |
| 415 | Content-Type bukan JSON pada endpoint body | `HTTPException` |
| 500 | Exception tak terduga atau kegagalan database non-lock | handler exception/SQLite |
| 503 | Database lock melewati timeout | handler `OperationalError` |

Endpoint API selalu mengembalikan JSON, termasuk untuk `404` dan `405`. Route
halaman `/` adalah pengecualian karena menyajikan HTML.

Detail kontrak endpoint ada di [API_SPECIFICATION.md](API_SPECIFICATION.md).

## 5. Sepuluh skenario wajib

Verifikasi dilakukan dengan Flask test client pada database sementara, bukan
`data/inventory.db`. Barang uji memiliki stok awal `5`, sehingga riwayat awal
berisi satu transaksi `IN 5` dengan catatan `Stok awal`.

| ID | Skenario | Contoh request | HTTP | `message` aktual | `errors` aktual |
|---|---|---|---|---|---|
| ERR-01 | Barang tanpa nama | `POST /api/items` `{"price":5000}` | 400 | `Validasi gagal` | `name`: `Nama wajib diisi` |
| ERR-02 | Harga negatif | `POST /api/items` `{"name":"Buku","price":-1}` | 400 | `Validasi gagal` | `price`: `Harga harus antara 0 dan 1000000000` |
| ERR-03 | Stok negatif | `POST /api/items` `{"name":"Buku","price":5000,"stock":-1}` | 400 | `Validasi gagal` | `stock`: `Stok harus antara 0 dan 1000000` |
| ERR-04 | Quantity nol | `POST /api/transactions/in` `{"item_id":1,"quantity":0}` | 400 | `Validasi gagal` | `quantity`: `Jumlah harus antara 1 dan 1000000` |
| ERR-05 | Quantity negatif | `POST /api/transactions/in` `{"item_id":1,"quantity":-1}` | 400 | `Validasi gagal` | `quantity`: `Jumlah harus antara 1 dan 1000000` |
| ERR-06 | Stok keluar melebihi stok | `POST /api/transactions/out` `{"item_id":1,"quantity":6}` dengan stok `5` | 400 | `Stok tidak mencukupi` | `quantity`: `Stok tidak mencukupi. Tersedia 5` |
| ERR-07 | ID barang tidak ditemukan | `GET /api/items/999` | 404 | `Barang tidak ditemukan` | `{}` |
| ERR-08 | JSON rusak | `POST /api/items` body mentah `{bad` | 400 | `Validasi gagal` | `body`: `Body JSON tidak valid` |
| ERR-09 | Field wajib hilang | `POST /api/transactions/in` `{"item_id":1}` | 400 | `Validasi gagal` | `quantity`: `Jumlah wajib diisi` |
| ERR-10 | Tipe data salah | `POST /api/items` `{"name":"Buku","price":"5000"}` | 400 | `Validasi gagal` | `price`: `Harga harus berupa bilangan bulat` |

Bukti otomatis untuk tabel di atas berasal dari test Phase 6 yang sudah ada dan
tetap dijalankan pada Phase 8:

| ID | Test terkait |
|---|---|
| ERR-01 | `tests/test_api.py::test_create_item_validation_returns_field_error` (kasus `missing-name`, `blank-name`) |
| ERR-02 | `tests/test_api.py::test_create_item_validation_returns_field_error` (kasus `negative-price`) |
| ERR-03 | `tests/test_api.py::test_create_item_validation_returns_field_error` (kasus `negative-stock`) |
| ERR-04, ERR-05 | `tests/test_api.py::test_stock_transaction_validation` (kasus `zero`, `negative`) |
| ERR-06 | `tests/test_api.py::test_stock_out_insufficient_returns_400_and_leaves_state` |
| ERR-07 | `tests/test_api.py::test_get_item_path_errors` (kasus `missing`) dan `test_stock_transaction_missing_item_is_not_found` |
| ERR-08 | `tests/test_api.py::test_malformed_json_is_400` |
| ERR-09 | `tests/test_api.py::test_stock_transaction_validation` (kasus `missing-quantity`); field item juga tercakup |
| ERR-10 | `tests/test_api.py::test_create_item_validation_returns_field_error` (kasus `text-price`, `boolean-price`, `fractional-price`) |

Tidak ada test duplikat yang ditambahkan. Test Phase 6 sudah menguji kesepuluh
skenario, termasuk status, envelope, field error, dan state setelah kegagalan.
Yang dilakukan Phase 8 adalah memverifikasi pesan aktual, memetakan skenario ke
test, dan mendokumentasikannya.

## 6. State setelah kegagalan

Probe Phase 8 mengirim kesepuluh request secara berurutan ke database sementara.
Hasil akhir:

- Stok barang tetap `5`.
- Riwayat tetap `1` transaksi, yaitu `IN 5` dari stok awal.
- `updated_at` tetap sama dengan `created_at`; tidak ada write yang menyelinap.
- Tidak ada respons `500` pada sepuluh skenario wajib.
- Semua respons merupakan JSON dengan envelope yang konsisten.

Jaminan ini juga diuji pada level API:

- `test_create_item_validation_returns_field_error` memeriksa daftar barang
  tetap kosong setelah validasi gagal.
- `test_update_item_validation_leaves_item_unchanged` memeriksa metadata, stok,
  dan riwayat tidak berubah.
- `test_stock_out_insufficient_returns_400_and_leaves_state` memeriksa stok tetap
  `5` dan riwayat tetap satu.
- `test_stock_transaction_validation` memeriksa tidak ada transaksi baru.
- `test_stock_transaction_missing_item_is_not_found` memeriksa riwayat tetap
  kosong.

Write stok memakai transaksi database eksplisit. Jika pencatatan riwayat gagal,
perubahan stok di-rollback. Bukti atomicity ada di Phase 5 dan tidak diulang
sebagai test baru di Phase 8.

## 7. Perilaku frontend

File utama: `app/static/js/app.js`.

| Kondisi | Perilaku UI |
|---|---|
| Field wajib kosong, angka negatif, atau tipe salah | Validasi lokal menampilkan pesan di dekat field sebelum request dikirim |
| API mengembalikan `400` dengan `errors` | `setFieldErrors()` menempelkan pesan pada field dan form tetap terbuka |
| API mengembalikan `404`, `409`, `500`, atau `503` | Pesan `message` ditampilkan sebagai toast error; data lama tidak dihapus |
| Server tidak dapat dihubungi | `request()` menangkap kegagalan fetch dan menampilkan pesan koneksi dengan status `0` |
| Respons bukan JSON | `request()` menampilkan `Respons server tidak valid.` |
| Gagal memuat dashboard/daftar | Banner error tampil dengan tombol coba lagi; state kosong/awal tetap jelas |
| Permintaan sedang berjalan | Progress bar tampil sampai request selesai |

Frontend tidak mengulang otomatis request tulis. Pengguna dapat memperbaiki input
dan mengirim ulang secara sadar. Ini menghindari transaksi ganda ketika respons
jaringan tidak jelas. Tombol coba lagi dipakai untuk pemuatan data, bukan untuk
mengulang stok masuk/keluar secara otomatis.

Pemeriksaan browser Phase 7 sudah membuktikan validasi form, stok tidak cukup,
dan konflik `409` tampil di UI. Pemeriksaan itu tidak diulang dengan browser pada
Phase 8 karena kontrak API dan pemetaan error tidak berubah.

## 8. Logging dan keamanan

- Detail exception tak terduga dicatat di log server melalui
  `app.logger.exception()`; respons hanya berisi pesan umum.
- Lock database dicatat sebagai warning dan dipetakan ke `503`.
- Pesan SQLite tidak diteruskan mentah ke client.
- Query database memakai parameter, bukan penggabungan string SQL.
- Test `test_unexpected_exception_is_safe_500` memastikan teks rahasia,
  `Traceback`, dan path internal tidak muncul dalam respons.
- Test `test_database_lock_returns_503` memastikan error lock yang disuntikkan
  dipetakan dengan aman.
- Test `test_real_database_lock_from_another_process_returns_503` memegang lock
  dari proses kedua, memastikan request sungguh menunggu timeout, lalu menerima
  `503` tanpa membuat barang.
- `errors` hanya berisi nama field dan pesan validasi yang memang ditujukan untuk
  pengguna.

## 9. Cara mereproduksi

Menjalankan test API lengkap:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_api.py -q
.\.venv\Scripts\python.exe -m pytest -q
```

Fokus pada test yang membuktikan sepuluh skenario:

```powershell
.\.venv\Scripts\python.exe -m pytest `
  "tests/test_api.py::test_create_item_validation_returns_field_error" `
  "tests/test_api.py::test_stock_transaction_validation" `
  "tests/test_api.py::test_stock_out_insufficient_returns_400_and_leaves_state" `
  "tests/test_api.py::test_stock_transaction_missing_item_is_not_found" `
  "tests/test_api.py::test_get_item_path_errors" `
  "tests/test_api.py::test_malformed_json_is_400" -q
```

Hasil aktual Phase 8: **35 passed in 2.00s**. Seluruh suite saat Phase 8 ditutup:
**241 passed**. Tidak ada test yang dihapus atau dilewati. Phase 9 menambahkan
test lock timeout nyata sehingga suite menjadi **242 passed**; rincian di
[TEST_RESULTS.md](TEST_RESULTS.md).

Untuk memeriksa satu skenario secara manual, gunakan Flask test client atau
`curl` ke server lokal. Jangan mengarahkan percobaan destruktif ke database
produksi/pengguna.

## 10. Batasan

- `503` diuji dengan dua cara: error
  `sqlite3.OperationalError("database is locked")` yang disuntikkan dan lock
  nyata dari proses kedua. Test nyata
  (`test_real_database_lock_from_another_process_returns_503`) lulus dalam 6.35s
  saat dijalankan sendiri; waktu tunggu 5 detik memang bagian dari kontrak,
  bukan pengukuran performa.
- Belum ada autentikasi, rate limiting, atau request ID; ketiganya di luar scope
  proyek.
- Error pada rendering halaman HTML tidak termasuk kontrak API JSON ini.
- Pesan validasi untuk quantity memakai bentuk rentang (`Jumlah harus antara 1
  dan 1000000`), bukan contoh lama `Jumlah harus lebih besar dari nol`. Contoh di
  [API_SPECIFICATION.md](API_SPECIFICATION.md) sudah dikoreksi agar sesuai dengan
  implementasi.
- Review independen masih terblokir (`Permission denied: subagent`); review
  Phase 8–9 dilakukan sendiri terhadap status, envelope, state database, dan hasil
  test riil. Ini bukan review independen.

## 11. File terkait

- `app/routes/common.py` — parsing JSON, media type, dan path ID.
- `app/routes/errors.py` — pemetaan exception ke status dan envelope.
- `app/services/inventory_service.py` — validasi domain, lookup, dan batas
  transaksi database.
- `app/models/item.py`, `app/models/transaction.py` — aturan stok dan transaksi.
- `app/static/js/app.js` — validasi lokal, `ApiError`, field error, toast, banner.
- `tests/test_api.py` — test status, envelope, validasi, dan state.
- [API_SPECIFICATION.md](API_SPECIFICATION.md) — kontrak endpoint.
- [TEST_PLAN.md](TEST_PLAN.md) — matriks ERR-01 sampai ERR-10.
- [TEST_RESULTS.md](TEST_RESULTS.md) — hasil aktual dan batasan.