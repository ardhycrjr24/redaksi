# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/id/1.1.0/), versi mengikuti [SemVer](https://semver.org/lang/id/).

## [0.2.0] - 2026-12-22

### Ditambahkan
- Web UI lokal: `redaksi web` (drag-and-drop, preset, model tutup, pratinjau sebelum/sesudah, unduh hasil)
- Input PDF multi-halaman lewat ekstra `redaksi[pdf]` (pymupdf), hasil PDF tersensor
- Deteksi orientasi otomatis 90/180/270 derajat saat OCR menemukan sedikit teks (`--no-rotate` untuk melewati)
- `--fill mosaik` selain blok hitam
- `--dry-run` (lihat field terdeteksi tanpa menulis gambar)
- `--report-csv FILE` untuk laporan semua file dalam satu CSV
- `redaksi contoh [path]` untuk menulis KTP sintetis
- Dukungan WebP (input dan output), hormati tag orientasi EXIF sebelum diproses
- 19 tes baru (total 50): mosaik, dry-run, auto-rotate, CSV, PDF, contoh, WebP, web API

### Diperbaiki
- Laporan memuat `rotated` dan `fill`; ukuran laporan mengikuti hasil setelah rotasi
- `redaksi fields | head` tidak lagi mencetak traceback BrokenPipeError
- Tes tidak lagi menulis file sementara ke dalam folder repo

### Kerapian repo
- `SECURITY.md` (pelaporan celah, ruang lingkup), `.editorconfig`, Dependabot (Actions + pip)
- `py.typed` (penanda tipe untuk mypy), metadata `pyproject.toml` lengkap (authors, urls, classifiers)
- Ruff (check + format) dijalankan di CI; 0 peringatan
- Wheel dan sdist dibangun dan diuji pasang di venv bersih
- Atribusi lisensi: Anak Terubuk Dev (LICENSE + README)
- Situs statis `site/` + `wrangler.toml` untuk Cloudflare Pages di redaksi.anakterubuk.web.id

## [0.1.0] - 2026-12-22

Rilis pertama.

### Ditambahkan
- CLI `redaksi ktp` untuk menyensor field KTP di gambar JPG/PNG, plus `redaksi fields`
- Field: `nik`, `nama`, `ttl`, `jenis_kelamin`, `gol_darah`, `alamat` (+ `rt_rw`, `kel_desa`, `kecamatan`),
  `agama`, `status_kawin`, `pekerjaan`, `kewarganegaraan`, `berlaku`, `foto`
- Preset `semua`, `standar`, `nik`; opsi `--sensor`, `--biarkan`, `--no-foto`, `--padding`
- Mode manual tanpa OCR: `--manual x0,y0,x1,y1`
- Laporan JSON (`--report`, `--json`): field yang ditutup, kotak, jumlah kotak OCR, field tidak ditemukan
- Metadata EXIF dihapus dari gambar hasil
- OCR lokal opsional (`redaksi[ocr]`): `rapidocr-onnxruntime`
- KTP sintetis untuk demo & tes: `redaksi.contoh.draw_ktp()`, `python scripts/make_demo.py`
- 35 tes: aturan field, klasifikasi kotak, heuristik foto, redaksi (tanpa OCR sungguhan),
  CLI, dan tes end-to-end OCR (otomatis di-skip bila OCR tidak terpasang)

### Diketahui belum ada
- Format KK, NPWP, SIM, paspor; input PDF
- Web UI lokal (v0.2), PWA (v0.3), aplikasi Android
- Deteksi field dengan model (bukan label OCR), foto miring/terpotong
