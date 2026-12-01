# Rencana Pengujian

Status semua kasus: **PLANNED — belum dijalankan**. Tidak ada implementasi/test
suite pada saat dokumen Phase 1 ditulis. Hasil aktual kelak dicatat dalam
TEST_RESULTS.md; perintah rencana bukan bukti kelulusan.

## Strategi dan isolasi

pytest dengan tmp_path per test, file SQLite terpisah, konfigurasi diberikan
ke create_app sebelum inisialisasi. Test tidak membaca database data/inventory.db.
Fixture menutup semua koneksi. API memakai Flask test client; model/service
diuji terpisah. Hasil persistensi diperiksa dari koneksi baru setelah commit.
Test tidak bergantung urutan, jaringan atau database pengguna.

Untuk test respons 500, nonaktifkan propagation secara eksplisit agar handler
JSON benar-benar diuji. Test konkurensi memakai file yang sama dengan koneksi
independen per worker, bukan dua database :memory: terpisah.

## Matriks penerimaan

| ID | Skenario | Expected |
|---|---|---|
| SET-01 | Factory dengan config sementara | Path test dipakai, instance independen |
| SET-02 | Buka database, teardown, buka ulang | Koneksi ditutup; data commit bertahan |
| SET-03 | Startup lokal | Server menerima HTTP di 127.0.0.1:5000 |
| DB-01 | Init dua kali | Tabel tetap ada, data tidak hilang |
| DB-02 | Orphan transaction/delete referenced | FK menolak |
| DB-03 | Direct write nilai negatif/tipe tersimpan salah | CHECK menolak |
| DB-04 | Null wajib/jenis transaksi salah | Constraint menolak |
| MOD-01 | IN/OUT melalui proses() | Perilaku subclass dipakai; stok tepat |
| MOD-02 | Low stock kurang/sama/lebih minimum | true/true/false termasuk 0/0 |
| ITEM-01 | Create stok 0 | 201, tanpa transaksi nol |
| ITEM-02 | Create stok 5 | 201, tepat satu IN(5), notes Stok awal |
| ITEM-03 | List/detail | 200, urut id, schema benar; kosong [] |
| ITEM-04 | PUT metadata lengkap | 200, stock/history tidak berubah |
| ITEM-05 | PUT berisi stock atau field asing | 400, seluruh perubahan ditolak |
| ITEM-06 | Delete tanpa riwayat | 200, detail berikutnya 404 |
| ITEM-07 | Delete dengan riwayat, stok juga 0 | 409; barang/riwayat utuh |
| ITEM-08 | GET/PUT/DELETE ID tidak ada | 404 setelah validasi payload |
| ERR-01 | Nama hilang | 400, error name |
| ERR-02 | Harga negatif | 400, tanpa write |
| ERR-03 | Stok negatif | 400, tanpa write |
| ERR-04 | Quantity nol | 400, tanpa write |
| ERR-05 | Quantity negatif | 400, tanpa write |
| ERR-06 | OUT lebih besar stok | 400, stok/riwayat/timestamp tetap |
| ERR-07 | Transaksi ID tidak ada | 404 |
| ERR-08 | JSON rusak | 400 envelope JSON |
| ERR-09 | Field wajib hilang | 400, errors per field |
| ERR-10 | Tipe salah | 400, termasuk bool/string/float/null |
| VAL-01 | Nama kosong/whitespace/panjang berlebih | 400; trim valid diterima |
| VAL-02 | Batas harga/stok/min/quantity | Batas diterima; batas+1 ditolak |
| VAL-03 | IN membuat stok >1000000 | 400; state tidak berubah |
| VAL-04 | Body array/scalar/null/kosong | 400 |
| VAL-05 | Content-Type salah/hilang | 415; JSON/+json diterima |
| VAL-06 | PUT tidak lengkap; unknown/read-only field | 400 |
| TX-01 | IN3 pada stok5 | Stok8, tepat satu IN baru |
| TX-02 | OUT3 pada stok5 | Stok2, tepat satu OUT baru |
| TX-03 | OUT seluruh stok | Stok0, sukses |
| TX-04 | OUT saat stok0 | 400, tanpa riwayat baru |
| HIST-01 | Opening/IN/OUT/rename | Urutan benar, nama terkini, edit tanpa riwayat baru |
| ATOM-01 | Insert opening history gagal | Tidak ada barang/riwayat tersisa |
| ATOM-02 | Insert IN/OUT history gagal | Stock/updated_at/history rollback seluruhnya |
| CON-01 | Dua OUT4 dari stok5 | Satu sukses, satu stok kurang; final1, satu OUT baru |
| CON-02 | Lock melewati timeout | 503 aman, tidak ada write parsial |
| DASH-01 | Database kosong | Nol, array kosong, inventory_value "0" |
| DASH-02 | (stock,min): (0,0),(2,2),(3,2) | Total items3, stock5, low2 |
| DASH-03 | Banyak transaksi/timestamp sama | Maks5 terbaru, tie-break id DESC |
| DASH-04 | Nilai inventaris besar | String digit integer eksak, tanpa overflow float/SUM |
| API-01 | Semua success/error | Status, content type, envelope dan tipe field benar |
| API-02 | Unknown route/method | JSON 404/405 |
| API-03 | Unexpected exception | 500 tanpa traceback/path/SQL; log diagnosis |
| SEC-01 | SQL-like name/notes | Disimpan sebagai teks; data lain tetap utuh |
| UI-01 | CRUD/detail/search/IN/OUT/history | Semua kontrol bekerja melalui API |
| UI-02 | Lambat/kosong/network error/409 | State jelas, tanpa sukses palsu |
| UI-03 | Keyboard/label/mobile | Form dapat diakses, tabel/layout tetap usable |
| OPS-01 | Docker build/run/API | Akses port dan fungsi terverifikasi |
| OPS-02 | Restart/recreate dengan volume | Data commit bertahan |

Setiap failed write juga memeriksa state database, bukan hanya status HTTP.

## Bukti atomicity dan konkurensi

Pasang trigger khusus database test yang menggagalkan insert transactions.
Uji creation stok awal serta IN dan OUT secara terpisah. Periksa state lewat
koneksi baru; lepaskan trigger lalu pastikan operasi valid berikutnya berhasil
agar lock/connection tidak tertinggal rusak.

Untuk konkurensi, commit barang stock5 dengan opening IN5. Dua worker memiliki
koneksi masing-masing, disinkronkan sebelum mulai operasi OUT4 dengan bounded
wait, bukan sleep. Jangan meletakkan barrier dua worker setelah lock diperoleh.
Setelah selesai, koneksi ketiga harus melihat stok1, opening IN5 dan satu OUT4.
Raw database-locked bukan pengganti hasil insufficient-stock; lock timeout
diuji terpisah. Ledger harus sesuai stock tersimpan.

## Perintah dan gate

- Phase 2: `python -m pytest tests/test_setup.py -v`, startup `python run.py`.
- Phase 3–6: jalankan test modul yang berubah dan dependensinya.
- Phase 9: `pytest -v`, dokumentasikan hasil aktual dan versi environment.
- Phase 10: `docker build -t inventory-app .`, run/API/restart dengan volume.
- Jika tool/runtime tidak tersedia, catat blocked, bukan passed.

Review memeriksa pemetaan rubrik pada PROJECT_PLAN.md, actual use OOP,
parameterized SQL, validasi lintas layer, dan dokumentasi konsisten dengan kode.
