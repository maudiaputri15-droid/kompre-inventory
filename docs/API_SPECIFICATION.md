# Spesifikasi REST API

Status: diimplementasikan dan diverifikasi pada Phase 6; dokumen ini tetap
menjadi acuan kontrak. Base URL lokal: `http://127.0.0.1:5000`. Semua endpoint
di bawah mengembalikan JSON. Hasil pengujian aktual: `docs/TEST_RESULTS.md`.

## Konvensi

Sukses: `{"success":true,"message":"...","data":...}`.
Gagal: `{"success":false,"message":"...","errors":{}}`.
Pesan bahasa Indonesia; errors memetakan nama field ke pesan string.
Client menggunakan status/success, tidak bergantung pada teks message.

POST/PUT menerima Content-Type application/json atau application/*+json.
Media type hilang/salah: 415; body kosong, malformed, null, array/scalar: 400.
Field tidak dikenal atau read-only ditolak 400. Validasi payload dilakukan
sebelum lookup barang. GET/DELETE tidak memerlukan request body.

Integer harus JSON integer (bukan bool, float termasuk 1.0, string atau null).
ID input/path positif <=9007199254740991; ID path integer di luar rentang: 400;
path bukan integer tidak cocok route dan menghasilkan 404.
Price 0..1000000000 rupiah; stock/minimum_stock 0..1000000;
quantity 1..1000000; hasil stock-in <=1000000.
Name string trim 1..100; category string trim <=50;
description/notes string <=1000. Null tidak menggantikan default.

## Schema respons

Item:
```json
{"id":1,"name":"Buku","description":"Buku tulis","category":"ATK","price":5000,"stock":10,"minimum_stock":2,"created_at":"2026-11-30T08:00:00.000000Z","updated_at":"2026-11-30T08:00:00.000000Z","is_low_stock":false}
```

Transaction (item_name adalah nama barang saat ini):
```json
{"id":1,"item_id":1,"item_name":"Buku","transaction_type":"IN","quantity":10,"notes":"Stok awal","created_at":"2026-11-30T08:00:00.000000Z"}
```

Contoh endpoint berikut independen, bukan skenario berurutan. Notasi Item dan
Transaction pada keterangan merujuk schema lengkap di atas, bukan field kosong.

## 1. GET /api/items

Input: tidak ada. 200; data array Item, urut id ASC; kosong `[]`.
Pencarian nama/kategori dilakukan frontend dari daftar untuk dataset kecil.

```json
{"success":true,"message":"Daftar barang berhasil dimuat","data":[{"id":1,"name":"Buku","description":"Buku tulis","category":"ATK","price":5000,"stock":10,"minimum_stock":2,"created_at":"2026-11-30T08:00:00.000000Z","updated_at":"2026-11-30T08:00:00.000000Z","is_low_stock":false}]}
```

## 2. GET /api/items/1

Input: ID path. 200 data Item; 404 barang tidak ada, 400 ID di luar rentang.
```json
{"success":true,"message":"Detail barang berhasil dimuat","data":{"id":1,"name":"Buku","description":"Buku tulis","category":"ATK","price":5000,"stock":10,"minimum_stock":2,"created_at":"2026-11-30T08:00:00.000000Z","updated_at":"2026-11-30T08:00:00.000000Z","is_low_stock":false}}
```

## 3. POST /api/items

Name dan price wajib. Description/category default ''; stock/minimum_stock
default 0. Stok awal >0 membuat tepat satu IN dengan notes `Stok awal` atomik.
Request:
```json
{"name":"Buku","description":"Buku tulis","category":"ATK","price":5000,"stock":10,"minimum_stock":2}
```
201:
```json
{"success":true,"message":"Barang berhasil dibuat","data":{"id":1,"name":"Buku","description":"Buku tulis","category":"ATK","price":5000,"stock":10,"minimum_stock":2,"created_at":"2026-11-30T08:00:00.000000Z","updated_at":"2026-11-30T08:00:00.000000Z","is_low_stock":false}}
```
Error: 400, 415, 500, 503.

## 4. PUT /api/items/1

Seluruh metadata editable wajib; field stock ditolak meskipun nilainya sama.
Request:
```json
{"name":"Buku A5","description":"Buku tulis","category":"ATK","price":6000,"minimum_stock":3}
```
200:
```json
{"success":true,"message":"Barang berhasil diperbarui","data":{"id":1,"name":"Buku A5","description":"Buku tulis","category":"ATK","price":6000,"stock":10,"minimum_stock":3,"created_at":"2026-11-30T08:00:00.000000Z","updated_at":"2026-11-30T09:00:00.000000Z","is_low_stock":false}}
```
Error: 400, 404, 415, 500, 503. Riwayat/stok tidak berubah.

## 5. DELETE /api/items/1

Input: ID path, tanpa body. Barang tanpa riwayat: 200.
```json
{"success":true,"message":"Barang berhasil dihapus","data":{"id":1}}
```
Barang memiliki riwayat, termasuk ketika stok sudah nol: 409.
```json
{"success":false,"message":"Barang memiliki riwayat transaksi dan tidak dapat dihapus","errors":{}}
```
Error lain: 400, 404, 500, 503. Tidak ada penghapusan riwayat otomatis.

## 6. POST /api/transactions/in

Item_id dan quantity wajib, notes default ''. Request:
```json
{"item_id":1,"quantity":5,"notes":"Penerimaan barang"}
```
201, contoh stok semula 10:
```json
{"success":true,"message":"Stok masuk berhasil dicatat","data":{"transaction":{"id":2,"item_id":1,"item_name":"Buku","transaction_type":"IN","quantity":5,"notes":"Penerimaan barang","created_at":"2026-11-30T09:00:00.000000Z"},"item":{"id":1,"name":"Buku","description":"Buku tulis","category":"ATK","price":5000,"stock":15,"minimum_stock":2,"created_at":"2026-11-30T08:00:00.000000Z","updated_at":"2026-11-30T09:00:00.000000Z","is_low_stock":false}}}
```
Error: 400 termasuk hasil stok melebihi batas, 404, 415, 500, 503.

## 7. POST /api/transactions/out

Request:
```json
{"item_id":1,"quantity":3,"notes":"Pemakaian"}
```
201, contoh stok semula 10:
```json
{"success":true,"message":"Stok keluar berhasil dicatat","data":{"transaction":{"id":2,"item_id":1,"item_name":"Buku","transaction_type":"OUT","quantity":3,"notes":"Pemakaian","created_at":"2026-11-30T09:00:00.000000Z"},"item":{"id":1,"name":"Buku","description":"Buku tulis","category":"ATK","price":5000,"stock":7,"minimum_stock":2,"created_at":"2026-11-30T08:00:00.000000Z","updated_at":"2026-11-30T09:00:00.000000Z","is_low_stock":false}}}
```
Error: 400 termasuk stok tidak cukup, 404, 415, 500, 503.
Kegagalan tidak mengubah stok, updated_at maupun riwayat.

## 8. GET /api/transactions

Input: tidak ada. 200 data array Transaction, urut created_at DESC lalu id DESC.
```json
{"success":true,"message":"Riwayat berhasil dimuat","data":[{"id":1,"item_id":1,"item_name":"Buku","transaction_type":"IN","quantity":10,"notes":"Stok awal","created_at":"2026-11-30T08:00:00.000000Z"}]}
```
Kosong: data []. Tidak ada endpoint edit/hapus riwayat.

## 9. GET /api/dashboard

Input: tidak ada. 200. low_stock_items berisi Item urut id ASC;
recent_transactions berisi maksimal lima Transaction dengan urutan riwayat.
inventory_value adalah string digit total rupiah eksak, bukan float.
Contoh database kosong:
```json
{"success":true,"message":"Dashboard berhasil dimuat","data":{"total_items":0,"total_stock":0,"low_stock_count":0,"low_stock_items":[],"recent_transactions":[],"inventory_value":"0"}}
```
Low stock memakai stock <= minimum_stock, termasuk 0 <= 0.

## Error umum

| HTTP | Kondisi |
|---|---|
| 400 | Validasi, stok kurang/melebihi batas, JSON rusak/non-object/kosong |
| 404 | Barang tidak ditemukan atau route API tidak dikenal |
| 405 | Method tidak didukung |
| 409 | Penghapusan barang ber-riwayat |
| 415 | Media type salah/hilang pada endpoint body |
| 500 | Kegagalan internal, tanpa SQL/path/traceback dalam respons |
| 503 | Lock database melewati timeout 5 detik |

Semua endpoint dapat mengalami 500/503 karena akses database. API 404/405
juga memakai envelope JSON. Error logging internal menyimpan diagnosis aman.
Contoh validasi (sesuai implementasi dan verifikasi Phase 8):
```json
{"success":false,"message":"Validasi gagal","errors":{"quantity":"Jumlah harus antara 1 dan 1000000"}}
```
Rincian alur, sepuluh skenario wajib, jaminan state, dan perilaku frontend:
[ERROR_HANDLING.md](ERROR_HANDLING.md).
