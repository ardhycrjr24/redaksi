# Contributing

Terima kasih sudah mampir. Repo ini sengaja kecil supaya kontribusi pertama bisa selesai
dalam sekali duduk.

## Alur kerja

1. Cari issue berlabel `good first issue` (lihat `docs/GOOD_FIRST_ISSUES.md`).
2. Komentari issue-nya bilang kamu ambil, biar tidak dobel.
3. Buat branch: `git checkout -b feat/nama-fitur`.
4. Tulis kode + tes, lalu `pytest -q` dan `ruff check src tests scripts` (plus `ruff format --check`).
5. Buka Pull Request dan tautkan issue-nya (`Fixes #12`).

## Aturan kode

- Python 3.9+. Dependensi inti hanya `Pillow`; OCR (`rapidocr-onnxruntime`) harus opsional.
- Semua gambar tes **wajib sintetis**: pakai `redaksi.contoh.draw_ktp()` atau gambar buatan
  Pillow. Jangan pernah menempel foto KTP/KK/NPWP asli di issue, PR, tes, atau dokumentasi.
- Setiap field baru butuh: label di `fields.py`, aturan klasifikasi di `detect.py`, tes, dan
  pembaruan tabel di README.
- Jangan menulis nilai teks lengkap dari data pribadi ke log mana pun.
- Format maksimal 110 karakter per baris; jalankan `ruff format src tests scripts` sebelum commit.
- Jangan commit file sementara/hasil tes (mis. gambar output). Tes harus memakai direktori sementara.

## Melaporkan bug

Sertakan perintah yang dijalankan, versi `redaksi --version`, dan (bila memungkinkan) gambar
sintetis atau potongan laporan JSON. Sensor dulu bagian yang sensitif sebelum menempel.

## Privasi & etika

Tool ini untuk melindungi data orang lain. Jangan berikan bantuan untuk memverifikasi atau
memanfaatkan data pribadi tanpa persetujuan pemiliknya.
