# Good first issues (siap dipakai buat buka issue di GitHub)

Buka masing-masing sebagai issue terpisah, lalu beri label `good first issue` (+ `enhancement`
atau `bug`).

---

## 1. Dukung gambar input `.jpeg` dan `.webp` di CLI
**Label:** good first issue, enhancement
Saat ini ekstensi `.jpeg` disimpan sebagai JPEG tapi `.webp` belum ditangani di `redact.py`.
Tambahkan dukungan WebP (dan tes) atau tolak dengan pesan yang jelas.

## 2. Opsi `--fill mosaik`
**Label:** good first issue, enhancement
Selain blok hitam, tambahkan `--fill mosaik` (pikselasi area kotak). Tes: piksel di dalam kotak
bukan hitam pekat, tidak ada teks yang terbaca (perkiraan kasar cukup).

## 3. Deteksi orientasi gambar miring 90/180/270 derajat
**Label:** good first issue, enhancement
Sebelum OCR, coba 4 orientasi dan pilih yang menghasilkan paling banyak kotak teks (atau
skor OCR tertinggi). Tambahkan tes dengan KTP yang diputar 180 derajat.

## 4. Dukung input PDF satu halaman
**Label:** good first issue, enhancement
Tambah ekstra opsional `redaksi[pdf]` (pymupdf) yang mengubah PDF ke gambar lalu menjalankan
pipeline yang sama. Hasil: PDF atau gambar tersensor.

## 5. Laporan CSV untuk banyak file (`--report-csv`)
**Label:** good first issue, enhancement
Bila banyak file diproses, tulis satu CSV berisi: file, field yang disensor, jumlah kotak,
field tidak ditemukan.

## 6. `redaksi ktp --dry-run`
**Label:** good first issue, enhancement
Tampilkan field yang akan disensor tanpa menulis gambar output. Berguna untuk mengecek
sebelum benar-benar menyensor.

## 7. Web UI lokal minimal (`redaksi web`)
**Label:** good first issue, enhancement
Server stdlib di `localhost` dengan satu halaman: unggah/pilih gambar, pilih preset, tombol
"sensor", unduh hasil. Tidak boleh ada data keluar dari mesin.

## 8. Perbaiki label "Jenis Kelamin" dan "Gol. Darah" yang menyatu
**Label:** good first issue, bug
Di KTP asli keduanya sering satu baris dan kadang satu kotak OCR. Tulis tes dan usulkan cara
memisahkan kotak berdasarkan posisi "Gol. Darah" (mis. memotong kotak di x kemunculan label
itu), supaya menyensor `jenis_kelamin` tidak ikut menghapus `gol_darah` (dan sebaliknya).

## 9. Tambah `redaksi contoh ktp.png`
**Label:** good first issue, enhancement
Perintah untuk menulis KTP sintetis (`redaksi.contoh.draw_ktp`) ke path yang diberikan,
supaya pengguna bisa mencoba tanpa menyiapkan gambar.
