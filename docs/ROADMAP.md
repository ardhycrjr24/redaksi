# Roadmap

## v0.1 - rilis awal (sekarang)
- [x] CLI `redaksi ktp`, `redaksi fields`
- [x] OCR lokal (rapidocr) + mode manual tanpa OCR
- [x] Preset `semua`, `standar`, `nik`; `--sensor`, `--biarkan`, `--no-foto`
- [x] Heuristik area foto
- [x] Laporan JSON, hapus EXIF
- [x] KTP sintetis untuk demo/tes + GIF demo

## v0.2 - nyaman dipakai
- [x] Web UI lokal (`redaksi web`): buka localhost, drag-and-drop, pratinjau sebelum-sesudah
- [x] Input PDF (KTP hasil scan) dan gambar banyak halaman
- [x] Deteksi orientasi otomatis (foto miring 90/180/270 derajat)
- [x] Ekspor laporan CSV untuk banyak file
- [x] `--fill mosaik` selain blok hitam
- [ ] Rilis PyPI (`pipx install redaksi`)

## v0.3 - dokumen lain
- [ ] KK (Kartu Keluarga): kepala keluarga, anggota
- [ ] NPWP (15 digit dan format 16 digit NIK)
- [ ] SIM, paspor
- [ ] Profil dokumen: `--dokumen kk`

## v0.4 - di mana-mana
- [ ] PWA / WASM (Tesseract.js) supaya bisa jalan di browser HP tanpa upload
- [ ] Aplikasi Android native (Kotlin + ML Kit) bila memang diminta
- [ ] Skill / MCP untuk agent (mis. sensor otomatis sebelum dokumen masuk alur HR)

## Ide setelahnya
- Batch ribuan gambar dengan antrean
- Deteksi wajah/area foto berbasis model kecil, bukan heuristik
- Laporan audit: hash gambar masuk/keluar untuk arsip
