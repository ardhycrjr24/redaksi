<h1 align="center">redaksi</h1>

<p align="center">
  <a href="https://github.com/ardhyxtvalor24/redaksi/actions/workflows/ci.yml"><img src="https://github.com/ardhyxtvalor24/redaksi/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="License: MIT"></a>
  <a href="#pasang"><img src="https://img.shields.io/badge/python-3.9%20%7C%203.11%20%7C%203.13-blue.svg" alt="Python 3.9 | 3.11 | 3.13"></a>
  <a href="SECURITY.md"><img src="https://img.shields.io/badge/security-policy-green.svg" alt="Security Policy"></a>
  <a href="https://redaksi.anakterubuk.web.id"><img src="https://img.shields.io/badge/situs-redaksi.anakterubuk.web.id-0f766e.svg" alt="Situs"></a>
</p>

<p align="center">
  Tutup data pribadi di foto KTP (NIK, nama, alamat, dan lainnya) sebelum fotonya dikirim ke orang lain.<br>
  Jalan <strong>offline</strong> di komputermu: foto tidak diunggah ke mana pun.
</p>

<p align="center">
  <img src="docs/demo.gif" alt="demo redaksi" width="720">
</p>

<p align="center"><sub>KTP pada contoh di atas adalah KTP sintetis buatan <code>redaksi.contoh</code>, bukan data asli siapa pun.</sub></p>

## Apa ini

CLI + library Python (plus web UI lokal) untuk menyensor otomatis field-field di KTP. Cocok buat
kamu yang sering dimintai foto KTP lewat WhatsApp atau email (agen properti, HR, kurir, admin)
tapi tidak mau menyerahkan NIK dan alamat lengkap begitu saja.

- Sensor **semua field teks** atau pilih sendiri: `--sensor nik,alamat`
- Atau tentukan yang **dibiarkan** terlihat: `--biarkan nama,foto`
- **Preset** siap pakai: `semua`, `standar` (nama + foto tetap), `nik`
- Dua cara menutup: **blok hitam** (`--fill hitam`) atau **mosaik** (`--fill mosaik`)
- **Web UI lokal** (`redaksi web`): drag-and-drop, pratinjau sebelum/sesudah
- Bisa **gambar (JPG/PNG/WEBP) dan PDF**. Orientasi miring (90/180/270) terdeteksi otomatis
- Tetap bisa dipakai **tanpa OCR** lewat kotak manual: `--manual x0,y0,x1,y1`
- Menghapus metadata EXIF (termasuk GPS) dari hasil
- Laporan **JSON** (`--report`, `--json`) atau **CSV** untuk banyak file (`--report-csv`)

## Pasang

```bash
# dari repo (belum ada di PyPI)
pip install -e .

# OCR lokal (disarankan)
pip install -e ".[ocr]"

# input PDF (opsional)
pip install -e ".[pdf]"
```

Butuh Python 3.9+. Dependensi inti hanya Pillow. OCR memakai `rapidocr-onnxruntime`
(onnxruntime, jalan di CPU, tanpa internet setelah terpasang). PDF memakai `pymupdf`.

> Jika muncul `ImportError: libGL.so.1`: di Linux server tanpa desktop, ganti OpenCV:
> `pip uninstall -y opencv-python && pip install opencv-python-headless`
> (atau pasang `libgl1`).

## Pakai

```bash
redaksi ktp foto.jpg                     # sensor semua field + area foto
redaksi ktp foto.jpg --preset standar    # nama & foto dibiarkan, sisanya ditutup
redaksi ktp foto.jpg --sensor nik,alamat # hanya NIK & alamat (termasuk RT/RW, Kel/Desa, Kecamatan)
redaksi ktp foto.jpg --biarkan nama,foto --fill mosaik
redaksi ktp scan.pdf --preset standar    # butuh ekstra [pdf]
redaksi ktp *.jpg --report-csv laporan.csv --dry-run
redaksi ktp foto.jpg --report laporan.json
redaksi contoh contoh-ktp.png            # tulis KTP sintetis untuk mencoba
redaksi fields                           # daftar field & preset
```

Output default: `foto.redaksi.jpg` di sebelah file aslinya.

Contoh output:

```text
$ redaksi ktp ktp.jpg --preset standar
ktp.jpg -> ktp.redaksi.jpg
  disensor     : nik, ttl, jenis_kelamin, gol_darah, alamat, rt_rw, kel_desa, kecamatan, agama, status_kawin, pekerjaan, kewarganegaraan, berlaku
```

Tanpa OCR (misalnya belum pasang `[ocr]`): tutup kotak tertentu saja.

```bash
redaksi ktp foto.jpg --manual 200,112,600,146 --manual 300,280,540,308
```

Laporan JSON (`--report`):

```json
{
  "tool": "redaksi",
  "selected": ["nik", "alamat", "..."],
  "redacted": {
    "nik": [{"x0": 200, "y0": 120, "x1": 598, "y1": 146, "text": ":3273010101900001", "conf": 0.82}]
  },
  "not_found": [],
  "backend": "rapidocr",
  "rotated": 0,
  "fill": "hitam"
}
```

### Web UI lokal

```bash
redaksi web              # lalu buka http://127.0.0.1:8000/
redaksi web --port 8080
```

![web UI redaksi](docs/web-ui.png)

Server hanya mendengarkan di `127.0.0.1` (komputer sendiri). Kamu bisa memilih file, memilih
preset, menekan **Sensor**, melihat hasil sebelum/sesudah, lalu mengunduh. Ada juga tombol
"coba dengan KTP sintetis".

### Opsi lain

| Opsi | Arti |
|---|---|
| `--fill hitam\|mosaik` | Blok hitam pekat (default) atau pikselasi |
| `--dry-run` | Tampilkan field yang terdeteksi, jangan tulis gambar |
| `--no-rotate` | Jangan coba orientasi lain (lebih cepat) |
| `--report-csv FILE` | Satu baris per file: field disensor, tidak ditemukan, jumlah kotak, dll |
| `--padding N` | Tambah N piksel di sekeliling kotak (default 4) |
| `--no-foto` | Jangan sentuh area foto |
| `--backend auto\|rapidocr` | Backend OCR |

## Field & preset

| Field | Keterangan |
|---|---|
| `nik` | Nomor NIK 16 digit |
| `nama` | Nama lengkap |
| `ttl` | Tempat/tanggal lahir |
| `jenis_kelamin` | Jenis kelamin |
| `gol_darah` | Golongan darah |
| `alamat` | Alamat; otomatis mencakup `rt_rw`, `kel_desa`, `kecamatan` |
| `rt_rw`, `kel_desa`, `kecamatan` | Bagian alamat |
| `agama`, `status_kawin`, `pekerjaan`, `kewarganegaraan`, `berlaku` | Field lainnya |
| `foto` | Area foto (heuristik blok gelap di sisi kanan) |

| Preset | Isi |
|---|---|
| `semua` (default) | Semua field teks + foto |
| `standar` | Semua kecuali `nama` dan `foto` |
| `nik` | Hanya `nik` |

## Cara kerja

1. **Orientasi**: tag EXIF dihormati; bila OCR menemukan sedikit teks, gambar dicoba diputar
   90/180/270 derajat dan orientasi dengan hasil terbaik yang dipakai.
2. **Deteksi teks**: OCR lokal (rapidocr) menghasilkan kata + kotak koordinat.
3. **Kenali field**: kotak yang diawali label (`Nama`, `Tempat/Tgl Lahir`, `Kel/Desa`, ...)
   jadi label; kotak di kanannya di baris yang sama dianggap nilainya. Kotak berisi 16 digit
   dengan kode provinsi wajar dikenali sebagai NIK walau tanpa label.
4. **Tutup**: kotak nilai ditimpa blok hitam pekat (bukan blur, karena blur bisa dibalik) atau
   mosaik, plus `--padding` piksel di sekelilingnya.
5. **Simpan**: gambar/PDF baru tanpa EXIF, plus laporan JSON/CSV bila diminta.

## Batasan (jujur)

- Ini **bukan** pengecekan ke Dukcapil dan bukan alat KYC. Hasilnya tetap harus kamu periksa
  sebelum dikirim.
- OCR bisa salah pada foto buram, silau, miring, atau KTP yang terpotong. Bila ragu, gunakan
  `--manual` untuk menambah kotak, atau `--preset semua`.
- Area `foto` memakai heuristik (blok gelap di kanan). Pada latar gelap atau foto miring bisa
  meleset; pakai `--manual` atau `--no-foto`.
- Baru mendukung **KTP**. KK, NPWP, SIM, dan paspor ada di roadmap.
- Label "Jenis Kelamin" dan "Gol. Darah" sering terbaca dalam satu kotak; menyensor salah
  satunya ikut menutup keduanya (issue #8).
- PDF: tiap halaman dirasterisasi 200 DPI (teks hasil jadi gambar, bukan teks yang bisa
  diseleksi).

## Keamanan & privasi

- Tidak ada jaringan yang dipakai saat memproses gambar: tidak ada unggahan, tidak ada telemetri.
- Metadata EXIF (termasuk lokasi GPS) dihapus dari setiap hasil.
- `redaksi web` hanya mendengarkan di `127.0.0.1`.
- Laporkan celah keamanan lewat [SECURITY.md](SECURITY.md) (jangan buka issue publik, dan
  jangan pernah menempel foto KTP asli).

## Kontribusi

Baca `CONTRIBUTING.md`. Issue berlabel `good first issue` selalu tersedia (lihat
`docs/GOOD_FIRST_ISSUES.md`). Jangan pernah menyertakan foto KTP asli di issue, PR, atau tes:
gunakan `redaksi.contoh.draw_ktp()`.

## Lisensi

MIT © 2026 Anak Terubuk Dev, kontributor redaksi

Lihat [LICENSE](LICENSE) untuk detail lengkap.
