"""Pembuat KTP sintetis untuk demo dan tes.

Semua data di sini karangan. Jangan pernah memakai KTP asli untuk tes.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

W, H = 1000, 630
FOTO = (700, 150, 900, 390)

FIELDS = {
    "provinsi": ((330, 20), "PROVINSI JAWA BARAT", 30, True),
    "kota": ((420, 58), "KOTA BANDUNG", 30, True),
    "lbl_nik": ((60, 115), "NIK", 26, True),
    "nik": ((200, 112), ": 3273010101900001", 34, True),
    "lbl_nama": ((60, 175), "Nama", 20, False),
    "nama": ((300, 175), ": BUDI SANTOSO", 23, True),
    "lbl_ttl": ((60, 210), "Tempat/Tgl Lahir", 20, False),
    "ttl": ((300, 210), ": BANDUNG, 01-01-1990", 23, False),
    "lbl_jk": ((60, 245), "Jenis Kelamin", 20, False),
    "jk": ((300, 245), ": LAKI-LAKI    Gol. Darah : O", 22, False),
    "lbl_alamat": ((60, 280), "Alamat", 20, False),
    "alamat": ((300, 280), ": JL. MERDEKA NO. 10", 22, False),
    "rtrw": ((300, 315), "RT/RW : 001/002", 22, False),
    "keldesa": ((300, 350), "Kel/Desa : BABAKAN CIAMIS", 22, False),
    "kecamatan": ((300, 385), "Kecamatan : COBLONG", 22, False),
    "lbl_agama": ((60, 425), "Agama", 20, False),
    "agama": ((300, 425), ": ISLAM", 22, False),
    "lbl_status": ((60, 460), "Status Perkawinan", 20, False),
    "status": ((300, 460), ": BELUM KAWIN", 22, False),
    "lbl_pekerjaan": ((60, 495), "Pekerjaan", 20, False),
    "pekerjaan": ((300, 495), ": KARYAWAN SWASTA", 22, False),
    "lbl_wn": ((60, 530), "Kewarganegaraan", 20, False),
    "wn": ((300, 530), ": WNI", 22, False),
    "lbl_berlaku": ((60, 570), "Berlaku Hingga", 20, False),
    "berlaku": ((300, 570), ": SEUMUR HIDUP", 22, False),
}

TEXT_AS_OCR = {
    "provinsi": "PROVINSI JAWA BARAT",
    "kota": "KOTA BANDUNG",
    "lbl_nik": "NIK",
    "nik": ":3273010101900001",
    "lbl_nama": "Nama",
    "nama": ": BUDI SANTOSO",
    "lbl_ttl": "Tempat/Tgl Lahir",
    "ttl": ": BANDUNG, 01-01-1990",
    "lbl_jk": "Jenis Kelamin",
    "jk": ": LAKI-LAKI    Gol. Darah : O",
    "lbl_alamat": "Alamat",
    "alamat": ": JL. MERDEKA NO. 10",
    "rtrw": "RT/RW : 001/002",
    "keldesa": "Kel/Desa : BABAKAN CIAMIS",
    "kecamatan": "Kecamatan : COBLONG",
    "lbl_agama": "Agama",
    "agama": ": ISLAM",
    "lbl_status": "Status Perkawinan",
    "status": ": BELUM KAWIN",
    "lbl_pekerjaan": "Pekerjaan",
    "pekerjaan": ": KARYAWAN SWASTA",
    "lbl_wn": "Kewarganegaraan",
    "wn": ": WNI",
    "lbl_berlaku": "Berlaku Hingga",
    "berlaku": ": SEUMUR HIDUP",
}


def _font(size: int, bold: bool) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(FONT_BOLD if bold else FONT, size)
    except OSError:  # pragma: no cover - lingkungan tanpa font DejaVu
        return ImageFont.load_default()


def draw_ktp(path: str | Path = "ktp-sintetis.png") -> Path:
    """Gambar KTP sintetis (teks + kotak foto). Kembalikan path."""
    img = Image.new("RGB", (W, H), (238, 240, 233))
    d = ImageDraw.Draw(img)
    for xy, text, size, bold in FIELDS.values():
        d.text(xy, text, font=_font(size, bold), fill=(20, 30, 45))
    fx0, fy0, fx1, fy1 = FOTO
    d.rectangle([fx0, fy0, fx1, fy1], fill=(120, 140, 160))
    d.rectangle([fx0, fy0, fx1, fy1], outline=(60, 80, 100), width=2)
    d.text((720, 560), "KOTA BANDUNG", font=_font(20, False), fill=(20, 30, 45))
    d.text((720, 585), "12-12-2012", font=_font(18, False), fill=(20, 30, 45))
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    img.save(p)
    return p


def text_bbox(key: str) -> tuple[int, int, int, int]:
    """Koordinat (x0, y0, x1, y1) kotak teks di fixture, persis seperti digambar."""
    xy, text, size, bold = FIELDS[key]
    bb = _font(size, bold).getbbox(text)
    return (xy[0] + bb[0], xy[1] + bb[1], xy[0] + bb[2], xy[1] + bb[3])


def fake_ocr_boxes():
    """Kotak teks pengganti hasil OCR (deterministik, tanpa perlu OCR sungguhan)."""
    from .detect import Box

    return [Box(*text_bbox(k), text=TEXT_AS_OCR[k], conf=0.9) for k in FIELDS]
