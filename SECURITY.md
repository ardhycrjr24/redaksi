# Security Policy

## Versi yang didukung

Hanya versi terbaru di branch `main` (dan rilis terakhir) yang menerima perbaikan keamanan.

## Melaporkan celah

Jangan buka issue publik untuk masalah keamanan atau kebocoran data pribadi.

- Pakai **Security -> Report a vulnerability** di tab Security repo GitHub
  (Private vulnerability reporting), atau
- hubungi pengelola di [github.com/ardhycrjr24](https://github.com/ardhycrjr24) lewat pesan
  yang sifatnya privat.

Sertakan: versi (`redaksi --version`), sistem operasi, cara menjalankan, dan contoh gambar
**sintetis** atau langkah reproduksi. **Jangan pernah mengirim foto KTP/KK/NPWP asli**, baik
ke issue, PR, maupun ke pengelola.

Kami akan mengonfirmasi laporan dalam 7 hari dan memberi tahu saat perbaikan dirilis.

## Ruang lingkup

Yang dianggap celah keamanan:

- Hasil sensor yang ternyata masih memperlihatkan field yang diminta (misalnya NIK masih
  terbaca setelah `--sensor nik`)
- Metadata EXIF/GPS dari gambar asli masih terbawa ke hasil
- Server web lokal (`redaksi web`) menerima koneksi dari luar `127.0.0.1` tanpa diminta
- Kode yang mengirim gambar/teks ke jaringan padahal mode offline

Di luar ruang lingkup:

- Keterbatasan OCR pada foto buram/miring (itu batasan kualitas, bukan celah; tetap laporkan
  sebagai bug biasa)
- Penggunaan hasil sensor untuk memverifikasi identitas tanpa izin pemilik data

## Prinsip

- Semua pemrosesan gambar terjadi di mesin pengguna.
- Tidak ada telemetri, tidak ada unggahan.
- Metadata EXIF dihapus pada setiap hasil.
