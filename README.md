# 🚀 Dokumentasi Simulasi: Cara Kerja Load Balancer Pintar (Consistency-Aware)

File ini dibuat untuk membantu tim penulis **Bab 4 (Hasil, Analisis, dan Pembahasan)** agar bisa memahami jalannya praktik komputer kita dengan sangat mudah. 

---

## 💡 Cerita Singkat (Konsep Dasar)
Bayangkan kita punya sebuah toko komputasi yang memiliki **1 Gudang Utama (Master)** dan **2 Toko Cabang (Slave 1 & Slave 2)**.
* **Normalnya:** Setiap ada perubahan stok di Gudang Utama, Toko Cabang harusnya langsung memperbarui catatan stok mereka (Replikasi).
* **Masalahnya:** Kadang-kadang, internet di **Toko Cabang 2 (Slave 2)** sedang lemot, sehingga catatan stok mereka telat diperbarui (*Stale Data*).
* **Solusi Kita:** Kita membuat seorang **Asisten Pintar (Load Balancer)**. Sebelum menyuruh pembeli mengecek barang ke toko cabang, si Asisten akan mengecek catatan versi data dulu. Jika Cabang 2 ketahuan datanya kuno, pembeli otomatis dialihkan ke Cabang 1 yang datanya paling baru (*Fresh*).

---

## 🏗️ Arsitektur Jaringan (Docker)

Melalui file `docker-compose.yml`, kita menyalakan 3 komputer database MySQL sekaligus di dalam laptop kita:
1. **`db-master` (Port 3306):** Pusat perubahan data.
2. **`db-slave-1` (Port 3307):** Cabang yang internetnya lancar (Selalu *Fresh*).
3. **`db-slave-2` (Port 3308):** Cabang yang ceritanya sedang mengalami gangguan jaringan (Menjadi *Stale*).

---

## 🗃️ Struktur Data (SQL)

Di dalam ketiga database tersebut, kita membuat satu tabel yang sama bernama `produk`. Isi kolomnya sangat sederhana:
* `id`: Nomor urut produk.
* `nama_produk`: Nama barangnya (Contoh: 'Laptop Asus').
* `stok`: Jumlah barang yang tersedia.
* `version`: **(KUNCI UTAMA JURNAL)** Angka penanda seberapa baru data tersebut. Semakin besar angkanya, artinya data semakin baru.

---

## 🏃 Alur Berjalannya Kode (`load_balancer.py`)

Ketika file Python dijalankan, program melakukan 3 tahapan besar secara otomatis:

### Tahap 1: Persiapan Lapangan (`inisialisasi_tabel_di_semua_db`)
Program memastikan tabel `produk` sudah terbuat di Master, Slave 1, dan Slave 2. Data awal diatur sama rata:
> **Stok:** 10 | **Version:** 1 (Semua database kompak di versi 1).

### Tahap 2: Simulasi Masalah (`simulasikan_update_dan_replikasi`)
1. **Update di Master:** User membeli laptop, sehingga stok di Master berkurang. 
   * *Hasil:* **Stok menjadi 5, Version naik ke v2.**
2. **Replikasi Lancar ke Slave 1:** Data baru langsung dikirim ke Slave 1.
   * *Hasil:* **Stok menjadi 5, Version naik ke v2.**
3. **Replikasi Error/Delay ke Slave 2:** Karena disimulasikan ada gangguan jaringan, data baru **gagal/belum sampai** ke Slave 2.
   * *Hasil:* **Slave 2 tertinggal! Stoknya masih 10, Version masih v1.**

### Tahap 3: Pembacaan Pintar (`consistency_aware_read`)
Ketika ada pembeli (*Client*) datang ingin melihat stok laptop:
1. Program melihat antrean sistem, harusnya giliran **Slave 2** yang melayani pembeli.
2. Sebelum data diberikan, **Load Balancer** melakukan perbandingan versi (`v_target < v_master`).
3. Sistem mendeteksi: **Version Slave 2 (v1) lebih kecil dari Version Master (v2)**.
4. **Keputusan Pintar:** Load Balancer membunyikan alarm *WARNING* bahwa Slave 2 datanya kedaluwarsa, lalu secara otomatis **MENGALIHKAN** rute pembeli ke **Slave 1**.
5. Pembeli berhasil mendapatkan data yang valid (Stok: 5, Version: v2) dari Slave 1.

---

## 📊 Bahan Mentah untuk Tulisan Bab 4

Tim penulis bisa menggunakan poin-poin di bawah ini untuk mengisi sub-bab hasil penelitian:

* **Bukti Kegagalan Sistem Lama (Jika Tanpa Load Balancer Pintar):** Jika kita memakai pembagi beban biasa, pembeli yang diarahkan ke Slave 2 akan mengira stok laptop masih ada 10 (Padahal aslinya sudah sisa 5). Ini disebut *Inkonsistensi Data* atau *Read Stale Data*.
* **Bukti Keberhasilan Sistem Baru:** Dengan mengecek metrik `version` (Data Freshness), tingkat kesalahan pembacaan data berhasil ditekan menjadi **0%** karena *request* dialihkan ke server yang sudah sinkron (`v2`).