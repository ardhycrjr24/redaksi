# redaksi

[![CI](https://github.com/ardhyxtvalor24/redaksi/actions/workflows/ci.yml/badge.svg)](https://github.com/ardhyxtvalor24/redaksi/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Tutup data pribadi di foto KTP (NIK, nama, alamat, dan lainnya) sebelum fotonya dikirim ke
orang lain. Jalan **offline** di komputermu: foto tidak diunggah ke mana pun.

![demo redaksi](docs/demo.gif)

*KTP pada contoh di atas adalah KTP sintetis buatan `redaksi.contoh`, bukan data asli siapa pun.*

## Apa ini

CLI + library Python untuk menyensor otomatis field-field di KTP. Cocok buat kamu yang
sering dimintai foto KTP lewat WhatsApp atau email (agen properti, HR, kurir, admin) tapi
tidak mau menyerahkan NIK dan alamat lengkap begitu saja.

- Sensor **semua field teks** atau pilih sendiri: `--sensor nik,alamat`
- Atau tentukan yang **dibiarkan** terlihat: `--biarkan nama,foto`
- **Preset** siap pakai: `semua`, `standar` (nama + foto tetap), `nik`
- Tetap bisa dipakai **tanpa OCR** lewat kotak manual: `--manual x0,y0,x1,y1`
- Menghapus metadata EXIF (termasuk GPS) dari hasil
- Menulis **laporan JSON**: field apa saja yang ditutup dan di mana kotaknya

## Pasang

```bash
# dari repo (belum ada di PyPI)
pip install -e .

# OCR lokal (disarankan)
pip install -e ".[ocr]"
```

Butuh Python 3.9+. Dependensi inti hanya Pillow. OCR memakai `rapidocr-onnxruntime`
(onnxruntime, jalan di CPU, tanpa internet setelah terpasang).

> Jika muncul `ImportError: libGL.so.1`: di Linux server tanpa desktop, ganti OpenCV:
> `pip uninstall -y opencv-python && pip install opencv-python-headless`
> (atau pasang `libgl1`).

## Pakai

```bash
redaksi ktp foto.jpg                     # sensor semua field + area foto
redaksi ktp foto.jpg --preset standar    # nama & foto dibiarkan, sisanya ditutup
redaksi ktp foto.jpg --sensor nik,alamat # hanya NIK & alamat (termasuk RT/RW, Kel/Desa, Kecamatan)
redaksi ktp foto.jpg --biarkan nama,foto
redaksi ktp foto.jpg --dry-run          # lihat field yang akan disensor, tanpa menulis file
redaksi ktp foto.jpg --report laporan.json
redaksi ktp *.jpg --json                 # banyak file sekaligus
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
  "backend": "rapidocr"
}
```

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

1. **Deteksi teks**: OCR lokal (rapidocr) menghasilkan kata + kotak koordinat.
2. **Kenali field**: kotak yang diawali label (`Nama`, `Tempat/Tgl Lahir`, `Kel/Desa`, ...)
   jadi label; kotak di kanannya di baris yang sama dianggap nilainya. Kotak berisi 16 digit
   dengan kode provinsi wajar dikenali sebagai NIK walau tanpa label.
3. **Tutup**: kotak nilai ditimpa blok hitam pekat (bukan blur, karena blur bisa dibalik),
   plus `--padding` piksel di sekelilingnya.
4. **Simpan**: gambar baru tanpa EXIF, plus laporan JSON bila diminta.

## Batasan (jujur)

- Ini **bukan** pengecekan ke Dukcapil dan bukan alat KYC. Hasilnya tetap harus kamu periksa
  sebelum dikirim.
- OCR bisa salah pada foto buram, silau, miring, atau KTP yang terpotong. Bila ragu, gunakan
  `--manual` untuk menambah kotak, atau `--preset semua`.
- Area `foto` memakai heuristik (blok gelap di kanan). Pada latar gelap atau foto miring bisa
  meleset; pakai `--manual` atau `--no-foto`.
- Baru mendukung **KTP** (gambar JPG/PNG). KK, NPWP, SIM, PDF, dan batch besar ada di roadmap.
- Label "Jenis Kelamin" dan "Gol. Darah" sering terbaca dalam satu kotak; menyensor salah
  satunya ikut menutup keduanya.

## Kontribusi

Baca `CONTRIBUTING.md`. Issue berlabel `good first issue` selalu tersedia (lihat
`docs/GOOD_FIRST_ISSUES.md`). Jangan pernah menyertakan foto KTP asli di issue, PR, atau tes:
gunakan `redaksi.contoh.draw_ktp()`.

## Lisensi

MIT
