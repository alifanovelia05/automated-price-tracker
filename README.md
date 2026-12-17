# Automated Price Tracker

Alat pemantau harga produk otomatis berbasis **Python** dan **Playwright** yang membaca daftar produk beserta target variannya dari file CSV, mengambil harga terbaru, mencatat riwayat historis ke CSV (ramah Excel), dan berjalan otomatis sesuai jadwal menggunakan **GitHub Actions**.

## Fitur Utama
- **Input Konfigurasi Mandiri (`products.csv`)**: Tambah atau hapus produk dan varian target tanpa mengubah kode.
- **Pencocokan Varian Dinamis**: Mendukung halaman berbasis JavaScript dengan mengklik varian target sebelum mengambil harga.
- **Riwayat Harga (*Append-Only*)**: Setiap eksekusi menambahkan baris baru ke `price_history.csv` (`product_id`, `variant`, `url`, `timestamp`, `price`, `currency`, `status`).
- **Status & Error Logging (`tracker.log`)**: Membedakan hasil `SUCCESS`, `VARIANT_UNAVAILABLE`, `VARIANT_NOT_FOUND`, `MISSING_PRICE`, dan `REQUEST_FAILED`.
- **Penjadwalan Otomatis**: Berjalan otomatis 3x seminggu melalui GitHub Actions.

## Cara Setup Lokal
1. Buat dan aktifkan virtual environment:
   ```bash
   python -m venv venv
   ```
   - Windows (PowerShell): `.\venv\Scripts\Activate.ps1`
   - Linux/macOS: `source venv/bin/activate`
2. Install library dan browser Playwright:
   ```bash
   pip install -r requirements.txt
   playwright install chromium
   ```
3. Jalankan skrip:
   ```bash
   python tracker.py
   ```

## Cara Mengubah Daftar Produk
Edit file `products.csv` dengan format kolom:
```csv
product_id,url,variant
LAPTOP-01,https://example.com/product/1,256
```

## Cara Mengubah Jadwal Otomatis
Edit baris `cron` di `.github/workflows/price-tracker.yml` (waktu dalam UTC; WIB = UTC + 7).
Saat ini diatur ke `"0 1 * * 1,3,5"` (Senin, Rabu, Jumat pukul 08:00 WIB).
