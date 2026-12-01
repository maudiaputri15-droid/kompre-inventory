# Penjelasan OOP — Inventory Management System

Dokumen ini menjelaskan cara Object-Oriented Programming (OOP) dipakai di
proyek ini, dengan contoh dari kode yang benar-benar berjalan. File utama:

- `app/models/item.py` — class `Barang`
- `app/models/transaction.py` — `Transaksi`, `TransaksiMasuk`, `TransaksiKeluar`
- `app/models/validation.py` — aturan validasi bersama
- `app/models/exceptions.py` — exception domain
- `tests/test_models.py` — bukti perilaku (62 test)

## 1. Class dan object

**Class** adalah cetakan; **object** adalah wujud nyata dari cetakan itu.

```python
from app.models import Barang

buku = Barang(name="Buku", price=5000, stock=10, minimum_stock=2)
pensil = Barang(name="Pensil", price=2500)
```

`buku` dan `pensil` adalah dua object berbeda dari class yang sama. Masing-masing
menyimpan datanya sendiri: `buku.stock` bernilai 10, sedangkan `pensil.stock`
bernilai 0.

Atribut `Barang`: `id`, `name`, `description`, `category`, `price`, `stock`,
`minimum_stock`, `created_at`, `updated_at`.

## 2. Encapsulation

Encapsulation berarti data penting dilindungi dan hanya diubah lewat cara yang
dikontrol. Stok adalah contoh utamanya.

```python
self._stock = validate_integer(stock, "stock", "Stok", 0, self.MAX_STOCK)
```

- `_stock` bersifat internal. Konvensi garis bawah berarti "jangan ubah langsung".
- `stock` hanya punya **getter** (property), tanpa setter.
- Perubahan hanya lewat `tambah_stok()` dan `kurangi_stok()` yang memvalidasi.

```python
barang.stock = 99          # AttributeError: property tidak punya setter
barang.tambah_stok(5)      # diizinkan, stok menjadi 15
```

Jika stok boleh diubah langsung, aturan "tidak boleh negatif" dan "maksimum
1.000.000" bisa dilanggar dari luar. Sekarang aturan itu dijaga oleh class.

## 3. Validasi dan exception

Constructor `Barang` memanggil helper di `validation.py`:

```python
def validate_integer(value, field, label, minimum, maximum):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f"{label} harus berupa bilangan bulat", field)
    if not minimum <= value <= maximum:
        raise ValidationError(f"{label} harus antara {minimum} dan {maximum}", field)
    return value
```

Boolean ditolak lebih dulu karena di Python `True` secara teknis bernilai 1.
String angka (`"5000"`) dan float (`1.5`) juga ditolak. Validasi ini juga
memastikan nama tidak kosong dan panjang teks tidak melebihi batas.

Exception domain ada di `exceptions.py`:

- `ValidationError` — input melanggar aturan; menyimpan `field` agar API dapat
  membuat pesan per field.
- `InsufficientStockError` — turunan `ValidationError` untuk stok keluar yang
  melebihi stok tersedia.

Contoh menangkap error:

```python
try:
    TransaksiKeluar(barang, 20).proses()
except InsufficientStockError as error:
    print(error.field)   # "quantity"
    print(error)         # Stok tidak mencukupi. Tersedia 10
```

Stok dicek **sebelum** dikurangi, sehingga saat exception terjadi stok tetap 10.

## 4. Inheritance

`Transaksi` adalah class dasar. Ia menyimpan `barang`, `quantity`, `notes`, dan
mendefinisikan kontrak `proses()`.

```python
class Transaksi:
    TRANSACTION_TYPE = None

    def __init__(self, barang, quantity, notes=""):
        ...
        self.quantity = validate_integer(quantity, "quantity", "Jumlah", 1, 1_000_000)

    def proses(self):
        raise NotImplementedError(...)
```

`TransaksiMasuk` dan `TransaksiKeluar` **mewarisi** constructor dan validasi di
atas, lalu meng-override `proses()`:

```python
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

Manfaatnya: validasi quantity dan notes tidak ditulis dua kali. Perbedaan
perilaku hanya ada di arah perubahan stok.

## 5. Polymorphism

Polymorphism berarti satu perintah yang sama dapat menghasilkan perilaku berbeda
sesuai object yang menerimanya.

```python
transactions = [
    TransaksiMasuk(barang, 5),
    TransaksiKeluar(barang, 3),
    TransaksiKeluar(barang, 2),
]

for transaksi in transactions:
    transaksi.proses()
```

Semua object dipanggil dengan `transaksi.proses()`, tetapi:

- `TransaksiMasuk` menjalankan `tambah_stok()`.
- `TransaksiKeluar` menjalankan `kurangi_stok()`.

Ini bukan contoh terpisah: pola yang sama dipakai di `tests/test_models.py`
(`test_transactions_run_polymorphically_through_the_base_contract`), dan akan
dipakai `InventoryService` pada Phase 5 untuk memproses transaksi berdasarkan
jenisnya.

## 6. Konsep dasar lain yang terlihat di kode

| Konsep | Contoh nyata |
|---|---|
| Variabel | `self._stock`, `quantity`, `barang`, `transactions` |
| Tipe data | `int` (stok), `str` (nama), `bool` (`is_low_stock`), `None`, `dict` |
| Operator | `+`, `-`, `<=`, `>`, `and` |
| Kondisi | `if isinstance(value, bool)` dan `if quantity > self._stock` |
| Fungsi/method | `validate_integer()`, `tambah_stok()`, `is_low_stock()` |
| List dan loop | daftar `transactions` di test, diproses dengan `for` |
| Dictionary | `to_dict()` mengembalikan data untuk API |
| Exception | `ValidationError`, `InsufficientStockError`, `try/except` |

## 7. Mengapa OOP ini bukan hiasan

- `Barang` benar-benar menjaga invariant stok; tidak ada class tanpa pemakai.
- `TransaksiMasuk`/`TransaksiKeluar` dipanggil lewat `proses()` di test dan akan
  dipanggil oleh service.
- Exception yang dilempar model akan diterjemahkan route menjadi HTTP 400 pada
  Phase 6.
- Tidak ada class `Manager` atau layer tambahan yang tidak dipakai.

## 8. Latihan

1. **Mengapa `barang.stock = 99` gagal?**
   Karena `stock` hanya property getter. Perubahan harus lewat method yang
   memvalidasi batas stok.

2. **Apa yang terjadi bila stok keluar lebih besar dari stok tersedia?**
   `kurangi_stok()` melempar `InsufficientStockError` sebelum mengubah stok,
   sehingga stok tetap sama.

3. **Di mana inheritance terlihat?**
   `TransaksiMasuk` dan `TransaksiKeluar` mewarisi constructor/validasi
   `Transaksi`, lalu meng-override `proses()`.

4. **Di mana polymorphism terlihat?**
   Loop memanggil `transaksi.proses()` pada object berbeda dan menghasilkan
   efek stok yang berbeda tanpa `if jenis == ...` di pemanggil.

5. **Mengapa `InsufficientStockError` dibuat subclass `ValidationError`?**
   Agar dapat ditangani khusus (misalnya pesan stok tersedia), tetapi tetap
   dianggap kesalahan validasi input oleh layer API.

## 9. Alur yang akan datang

Pada Phase 5, `InventoryService` akan:

1. membaca barang dari database,
2. membuat object `Barang`,
3. memilih `TransaksiMasuk` atau `TransaksiKeluar`,
4. memanggil `proses()` secara polymorphic,
5. menyimpan stok dan riwayat dalam satu transaksi database.

Dengan demikian, aturan stok tetap berada di model, sedangkan koordinasi
database berada di service.