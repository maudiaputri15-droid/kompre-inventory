# Rencana Proyek — Inventory Management System

Tanggal: 30 November 2026; pembaruan Phase 14: 1 Desember 2026. Acuan:
`../AGENTS.md`.

## Status dan keputusan

Rancangan Phase 1 telah disetujui pengguna dalam percakapan. Dokumen ini
memformalkan rancangan tersebut. Phase 2 sudah diimplementasikan dan diverifikasi
(9 test setup lulus dan smoke HTTP); Phase 3 skema database dan constraint selesai;
Phase 4 model OOP sampai Phase 14 audit akhir selesai untuk scope pembelajaran
(total 242 test lulus, E2E browser dan Docker build/run/restart/persistensi
terverifikasi, repository publik diaudit, README Indonesia tersedia, panduan
presentasi/belajar tersedia, dan checklist audit akhir terisi). Lihat README.md,
TEST_RESULTS.md, REPOSITORY_AUDIT.md, PRESENTATION_GUIDE.md,
LEARNING_GUIDE.md, dan FINAL_AUDIT.md. Review proposal oleh Developer, QA, dan
Reviewer telah dilakukan di sesi sebelumnya. Review independen atas file final
belum dilakukan karena delegasi sesi saat ini tidak tersedia.

Keputusan: harga rupiah bulat; stok awal positif menghasilkan transaksi IN;
edit barang hanya metadata; penghapusan ditolak jika barang memiliki riwayat.
Barang dengan stok awal positif tidak dapat dihapus bahkan setelah stok habis.

## Tujuan dan ruang lingkup

Aplikasi pembelajaran inventaris kecil yang benar-benar berfungsi, modular,
dapat diuji, dan dapat dijelaskan dalam presentasi 10–15 menit.

Fungsional: dashboard, daftar/detail/tambah/edit/hapus barang, pencarian,
stok masuk/keluar, riwayat transaksi, serta indikator stok rendah.
Nonfungsional: berjalan lokal dan Docker, JSON konsisten, validasi input,
error aman, SQLite persisten, pengujian terisolasi, dokumentasi Indonesia.

Tidak mencakup autentikasi, multi-gudang, pembayaran, microservices atau cloud.
Target adalah demonstrasi lokal; bukan aplikasi publik multi-pengguna tanpa
kontrol akses. Nama barang boleh duplikat.

## Use case dan penerimaan

| Use case | Hasil yang diharapkan |
|---|---|
| Tambah barang | Data tersimpan; stok awal positif dicatat sebagai IN atomik |
| Cari dan lihat detail | Pencarian nama/kategori dari daftar API, detail sesuai ID |
| Edit informasi | Metadata berubah tanpa mengubah stok atau riwayat |
| Hapus barang | Sukses tanpa riwayat; 409 jika ada riwayat |
| Terima barang | Stok bertambah dan satu IN tersimpan |
| Keluarkan barang | Stok berkurang dan satu OUT tersimpan; stok tidak cukup ditolak |
| Periksa inventaris | Ringkasan, stok rendah dan riwayat mencerminkan data tersimpan |

## Teknologi dan arsitektur

Python 3.12, Flask, sqlite3 standard library, HTML5, CSS3, vanilla JavaScript,
pytest, Git dan Docker. Tidak menggunakan ORM atau framework frontend.

Alur: browser Fetch API → routes Flask → InventoryService → model domain/SQLite.
Routes mengurus HTTP; service mengurus use case, SQL berparameter dan batas
transaksi; model mengurus invariant barang. Tidak ada repository tambahan.
Service menerima koneksi agar dapat diuji tanpa HTTP.

| Modul | Tanggung jawab |
|---|---|
| app/__init__.py | create_app(test_config=None), registrasi routes/error handler |
| app/config.py | Konfigurasi lokasi database dan runtime |
| app/database/db.py | Koneksi, inisialisasi idempoten, teardown |
| app/models/item.py | Barang dan perilaku stok |
| app/models/transaction.py | Transaksi, TransaksiMasuk, TransaksiKeluar |
| app/services/inventory_service.py | CRUD, transaksi, riwayat, dashboard |
| app/routes/pages.py | Menyajikan shell halaman `/` |
| app/routes/items.py | Endpoint barang |
| app/routes/transactions.py | Endpoint transaksi |
| app/routes/dashboard.py | Endpoint dashboard |
| app/templates/index.html | UI bahasa Indonesia |
| app/static/css/style.css | Tampilan responsif dan fokus keyboard |
| app/static/js/app.js | Fetch, pencarian, form, loading/empty/error/success |

Baseline struktur mengikuti AGENTS.md: `app/`, `tests/`, `data/`, `docs/`,
`requirements.txt`, `.gitignore`, `run.py`, `pytest.ini`, `Dockerfile`,
`docker-compose.yml`, dan `README.md`. Setiap package Python memiliki
`__init__.py` yang diperlukan. Tambahan test: `conftest.py`, `test_setup.py`,
`test_models.py`, `test_database.py`, `test_services.py`, `test_api.py`,
`test_frontend.py`.
Direktori/modul dibuat pada fase yang membutuhkannya, bukan placeholder fitur.

## Desain class

Barang memiliki id, name, description, category, price, stock, minimum_stock,
created_at dan updated_at. Stok internal hanya berubah melalui tambah_stok(quantity)
dan kurangi_stok(quantity). is_low_stock() memakai stock <= minimum_stock.
to_dict() menghasilkan representasi API. Model tidak bergantung pada Flask/SQL.

Transaksi menyimpan barang, quantity dan notes serta mendefinisikan proses().
TransaksiMasuk dan TransaksiKeluar override proses() untuk memanggil perilaku
stok Barang. InventoryService memilih subclass lalu memanggil proses() melalui
kontrak yang sama dan menyimpan hasilnya secara atomik. Inilah penggunaan
encapsulation, inheritance dan polymorphism yang sebenarnya.

## Invariant

- Stok/minimum stok 0..1.000.000; quantity 1..1.000.000; hasil stok masuk juga dibatasi.
- Harga rupiah integer 0..1.000.000.000; boolean/string angka/float ditolak.
- Stok = total IN - total OUT untuk seluruh operasi aplikasi.
- Stok awal > 0 membuat IN dengan notes `Stok awal`; nol tidak membuat transaksi.
- Stok, updated_at dan riwayat commit/rollback bersama.
- Riwayat read-only; nama yang ditampilkan adalah nama barang saat ini.
- Nilai inventaris dihitung eksak dalam integer Python, dikirim sebagai string digit.

Detail kontrak: [API_SPECIFICATION.md](API_SPECIFICATION.md).
Skema/konsistensi: [DATABASE_DESIGN.md](DATABASE_DESIGN.md).
Penanganan error: [ERROR_HANDLING.md](ERROR_HANDLING.md).
Docker: [DOCKER_GUIDE.md](DOCKER_GUIDE.md).
Repository: [REPOSITORY_AUDIT.md](REPOSITORY_AUDIT.md).
Presentasi: [PRESENTATION_GUIDE.md](PRESENTATION_GUIDE.md).
Belajar: [LEARNING_GUIDE.md](LEARNING_GUIDE.md).
Audit akhir: [FINAL_AUDIT.md](FINAL_AUDIT.md).
README: [README.md](../README.md).
Verifikasi: [TEST_PLAN.md](TEST_PLAN.md).

## Tahapan dan gate

| Phase | Deliverable | Bukti sebelum lanjut |
|---|---|---|
| 1 | Empat dokumen analisis | Konsistensi kontrak, review, persetujuan |
| 2 | Factory, konfigurasi, koneksi, entry point | Smoke startup, konfigurasi, database sementara |
| 3 | Skema lengkap dan constraint | Inisialisasi/CRUD SQL/FK/constraint |
| 4 | Model OOP dan OOP_EXPLANATION.md | Unit test perilaku dan penggunaan subclass |
| 5 | InventoryService | Service test, rollback, konkurensi |
| 6 | REST API | Endpoint, status, JSON, integrasi |
| 7 | Frontend | Pemeriksaan browser dan integrasi API |
| 8 | Error handling dan ERROR_HANDLING.md | Sepuluh kasus error wajib |
| 9 | Pengujian lengkap, TEST_RESULTS.md | pytest -v; hasil aktual |
| 10 | Dockerfile, compose, DOCKER_GUIDE.md | Build/run/restart/persistensi dan Compose terverifikasi |
| 11 | Repository dan milestone Git | Audit tracked file, secret, `.gitignore`, commit, dan remote terverifikasi |
| 12 | README Indonesia | Instruksi instalasi, run, API, test, Docker, dan troubleshooting sesuai aplikasi |
| 13 | Panduan belajar dan presentasi | Referensi kode nyata dan alur demonstrasi |
| 14 | Audit akhir (selesai) | Checklist rubric, E2E browser, Docker, dan laporan keterbatasan di `FINAL_AUDIT.md` |

Setiap fase: implementasi → verifikasi → review → laporan tujuan, file,
perintah, hasil, masalah/perbaikan dan status. Critical issue menghalangi fase
berikutnya. Repository Git diinisialisasi pada 1 Desember 2026 setelah Phase 2
diverifikasi; tiga commit milestone dibuat sesuai urutan pengerjaan nyata dan
dipush ke `origin` (lihat TEST_RESULTS.md). Setiap phase berikutnya di-commit
saat benar-benar selesai. Phase 11 sudah memeriksa keseluruhan repository, bukan
merekayasa commit masa lalu. Publikasi GitHub memerlukan otorisasi. Hasil Docker
yang belum diuji tidak disebut lulus; Phase 10 sudah diuji dengan build, run,
restart, Compose, dan volume nyata (lihat TEST_RESULTS.md).

## Pemetaan rubrik

| Rubrik | Bukti yang akan disediakan |
|---|---|
| Variabel/tipe/operator/kondisi | Validasi serta perhitungan stok dan dashboard |
| Loop/fungsi/list/dictionary | Serialisasi dan pengolahan daftar barang/riwayat |
| OOP/encapsulation/inheritance/polymorphism | Barang dan transaksi dalam service |
| REST/JSON/CRUD/status/try-except | Routes, error handler, API tests |
| Database/persistensi/konsistensi | FK, constraint, rollback, restart |
| Frontend | Semua tombol/fetch serta state UI terverifikasi |
| Testing | Unit/service/API dengan database sementara |
| Docker/Git/dokumentasi | Bukti build/run, commit nyata, panduan penggunaan |
| Presentasi | Demo 10–15 menit dan penjelasan kode aktual |

## Checklist Phase 1

- [x] Membaca requirement dan konfigurasi agent proyek.
- [x] Analisis arsitektur oleh peran Developer dan test plan oleh QA (proposal).
- [x] Review independen proposal; perbaikan kontrak dimasukkan dalam dokumen.
- [x] Persetujuan rancangan oleh pengguna.
- [x] Empat dokumen ditulis.
- [x] Pemeriksaan konsistensi file final oleh agent utama: kontrak field/status,
  batas stok, atomicity, serta cakupan test dicocokkan. Pemeriksaan otomatis
  membaca lima dokumen (termasuk rencana Phase 2), memvalidasi 17 contoh JSON,
  tautan Markdown lokal dan pasangan code fence pada 30 November 2026.
- [ ] Review independen file final (delegasi saat ini terblokir).
- [x] Konfirmasi rencana eksekusi Phase 2 oleh pengguna, termasuk keterbatasan review.
