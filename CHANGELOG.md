# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/id/1.1.0/), versi mengikuti [SemVer](https://semver.org/lang/id/).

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
