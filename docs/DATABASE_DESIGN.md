# Desain Database

Status: skema diimplementasikan pada Phase 3, transaksi service pada Phase 5;
constraint, FK, rollback dan konkurensi diverifikasi di TEST_RESULTS.md.
Database SQLite lokal: `data/inventory.db`; test memakai file sementara terpisah.
Docker memasang named volume pada `/app/data`, bukan menyimpan data hanya di
image; persistensi setelah restart sudah diverifikasi pada Phase 10.

## Skema

| items | Tipe | Constraint |
|---|---|---|
| id | INTEGER | PRIMARY KEY, ID positif |
| name | TEXT | NOT NULL, trim tidak kosong, panjang 1..100 |
| description | TEXT | NOT NULL DEFAULT '', panjang <=1000 |
| category | TEXT | NOT NULL DEFAULT '', panjang <=50 |
| price | INTEGER | NOT NULL, typeof integer, 0..1000000000 |
| stock | INTEGER | NOT NULL DEFAULT 0, typeof integer, 0..1000000 |
| minimum_stock | INTEGER | NOT NULL DEFAULT 0, typeof integer, 0..1000000 |
| created_at | TEXT | NOT NULL, UTC ISO8601 |
| updated_at | TEXT | NOT NULL, UTC ISO8601 |

| transactions | Tipe | Constraint |
|---|---|---|
| id | INTEGER | PRIMARY KEY, ID positif |
| item_id | INTEGER | NOT NULL, FK items(id) ON DELETE RESTRICT |
| transaction_type | TEXT | NOT NULL, CHECK IN ('IN', 'OUT') |
| quantity | INTEGER | NOT NULL, typeof integer, 1..1000000 |
| notes | TEXT | NOT NULL DEFAULT '', panjang <=1000 |
| created_at | TEXT | NOT NULL, UTC ISO8601 |

Relasi items 1:N transactions. Index `idx_transactions_item_id` pada item_id.
Tidak ada unique constraint pada nama. Timestamp dihasilkan aplikasi dalam
format tetap `YYYY-MM-DDTHH:MM:SS.ffffffZ`, sehingga urutan teks konsisten.
Urut riwayat: created_at DESC, id DESC. Nilai waktu contoh dalam API disingkat
ke nilai mikrodetik nol, tetap enam digit.

SQLite memiliki type affinity: CHECK typeof memastikan tipe tersimpan, bukan
tipe input sebelum konversi. Validasi API/model tetap wajib menolak boolean,
float dan string angka sebelum binding. FK diaktifkan pada setiap koneksi
dengan PRAGMA foreign_keys = ON sebelum transaksi dimulai.

## Kepemilikan dan transaksi

- db.py membuka koneksi, mengaktifkan FK dan menutup saat teardown.
- Service menguasai batas transaksi tulis; helper SQL tidak commit sendiri.
- Gunakan mode transaksi eksplisit yang kompatibel Python 3.12; jangan
  mencampur transaksi otomatis dengan BEGIN IMMEDIATE. Detail API Python
  dikonfirmasi terhadap dokumentasi resmi pada implementasi.
- Write menggunakan BEGIN IMMEDIATE sebelum membaca state yang akan diubah.
- Timeout menunggu lock 5 detik; habis waktu menghasilkan 503, tanpa retry otomatis.
- Query selalu berparameter; operasi gagal rollback lalu error publik disanitasi.
- Dashboard membaca seluruh agregat/detail dalam satu read transaction.
- Inisialisasi idempoten: tidak drop tabel atau menghapus data yang sudah ada.

## Alur mutasi

Pembuatan barang: begin → validasi → insert barang stok nol → bila stok awal
positif, proses TransaksiMasuk dan simpan stok serta IN (`Stok awal`) → commit.
Kegagalan membuat riwayat juga membatalkan pembuatan barang.

Stok IN/OUT: begin → lookup → proses model pada stok terbaru → update stock dan
updated_at → insert riwayat → commit. Semua gagal bersama jika salah satu gagal.
Stock-in tidak boleh membuat stok >1.000.000. Stock-out tidak boleh negatif.
Model yang gagal dipersist tidak digunakan kembali sebagai state tersimpan.

Update metadata tidak mengubah stok/riwayat. Hapus hanya jika tidak ada riwayat;
FK RESTRICT adalah perlindungan terakhir di database. Service mengembalikan
409 yang berguna. Tidak menggunakan cascade delete atau soft-delete.

Riwayat bersifat append-only lewat aplikasi. Nama barang diambil dengan JOIN
ke items, sehingga perubahan nama tampil juga pada riwayat lama. Tidak ada
snapshot nama/harga historis dalam lingkup ini.

## Perhitungan

Low stock: stock <= minimum_stock. Total stock dihitung dari stok saat ini.
Inventory value: sum(price * stock) menggunakan integer Python, bukan SUM
SQLite yang dapat overflow jika agregat sangat besar. API mengirim nilai
inventaris sebagai string digit rupiah. Stok = total IN - total OUT merupakan
invariant lintas tabel milik service, bukan CHECK per baris.

## Verifikasi yang direncanakan

Uji inisialisasi ulang tanpa kehilangan data, FK di semua koneksi, constraint,
commit/persistensi, rollback saat insert riwayat gagal, serta dua koneksi stok
keluar bersamaan. Lihat TEST_PLAN.md dan hasil aktual di TEST_RESULTS.md.
Rollback dan konkurensi service telah lulus pada Phase 5.
