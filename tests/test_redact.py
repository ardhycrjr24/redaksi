from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ktp_fixture import FOTO, draw_ktp, fake_ocr_boxes, text_bbox  # noqa: E402

from redaksi import redact_image  # noqa: E402
from redaksi.redact import parse_manual_box  # noqa: E402


def is_black(img: Image.Image, box) -> bool:
    """Apakah area kotak (dengan toleransi) didominasi hitam pekat?"""
    x0, y0, x1, y1 = (int(v) for v in box)
    w, h = img.size
    x0, x1 = max(0, x0), min(w, x1)
    y0, y1 = max(0, y0), min(h, y1)
    crop = img.crop((x0, y0, x1, y1)).convert("L")
    data = list(crop.getdata())
    dark = sum(1 for p in data if p < 25)
    return dark / max(1, len(data)) > 0.95


class TestRedact(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="redaksi-test-"))
        self.src = draw_ktp(self.tmp / "ktp.png")
        self.boxes = fake_ocr_boxes()
        self.patch = patch("redaksi.redact.ocr_boxes", return_value=self.boxes)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()

    def _run(self, **kw):
        return redact_image(self.src, **kw)

    def test_preset_standar_keeps_name_and_photo(self):
        res = self._run(preset="standar")
        self.assertNotIn("nama", res.redacted)
        self.assertNotIn("foto", res.redacted)
        self.assertIn("nik", res.redacted)
        self.assertIn("alamat", res.redacted)

        out = Image.open(res.output)
        self.assertTrue(is_black(out, text_bbox("nik")), "NIK harus hitam")
        self.assertTrue(is_black(out, text_bbox("alamat")), "alamat harus hitam")
        self.assertFalse(is_black(out, text_bbox("nama")), "nama harus tetap terlihat")
        self.assertFalse(is_black(out, FOTO), "foto harus tetap terlihat")
        self.assertFalse(is_black(out, text_bbox("provinsi")), "header tidak boleh ikut hitam")

    def test_preset_semua_redacts_photo_and_name(self):
        res = self._run(preset="semua")
        out = Image.open(res.output)
        self.assertIn("foto", res.redacted)
        self.assertTrue(is_black(out, FOTO))
        self.assertTrue(is_black(out, text_bbox("nama")))
        self.assertTrue(is_black(out, text_bbox("ttl")))
        self.assertTrue(is_black(out, text_bbox("kecamatan")))
        self.assertEqual(res.not_found, [])

    def test_sensor_specific_fields(self):
        res = self._run(sensor="nik,gol_darah")
        self.assertEqual(res.selected, ["nik", "gol_darah"])
        out = Image.open(res.output)
        self.assertTrue(is_black(out, text_bbox("nik")))
        self.assertFalse(is_black(out, text_bbox("nama")))
        self.assertFalse(is_black(out, text_bbox("alamat")))
        self.assertIn("gol_darah", res.redacted)

    def test_keep_only_allows_visible(self):
        res = self._run(keep="nama,foto")
        out = Image.open(res.output)
        self.assertFalse(is_black(out, text_bbox("nama")))
        self.assertFalse(is_black(out, FOTO))
        for key in ("nik", "alamat", "ttl", "pekerjaan", "kecamatan", "berlaku"):
            self.assertTrue(is_black(out, text_bbox(key)), f"{key} harus hitam")

    def test_manual_mode_without_ocr(self):
        with patch("redaksi.redact.ocr_boxes", side_effect=AssertionError("OCR tidak boleh dipanggil")):
            res = redact_image(
                self.src, sensor=[], manual_boxes=["10,20,120,80"], out=self.tmp / "manual.jpg"
            )
        out = Image.open(res.output)
        self.assertTrue(is_black(out, (16, 26, 114, 74)))
        self.assertFalse(is_black(out, text_bbox("nik")))
        self.assertEqual(len(res.manual), 1)

    def test_manual_box_validation(self):
        self.assertEqual(parse_manual_box("1,2,3,4").as_dict()["x1"], 3)
        with self.assertRaises(ValueError):
            parse_manual_box("1,2,3")
        with self.assertRaises(ValueError):
            parse_manual_box("5,5,1,1")

    def test_exif_is_stripped(self):
        src = self.tmp / "exif.jpg"
        img = Image.new("RGB", (300, 200), (230, 230, 230))
        exif = img.getexif()
        exif[0x010E] = "rahasia"  # ImageDescription
        img.save(src, exif=exif)
        self.assertIn(0x010E, Image.open(src).getexif())

        res = redact_image(src, sensor=[], manual_boxes=["10,10,50,50"])
        self.assertEqual(dict(Image.open(res.output).getexif()), {})

    def test_not_found_reported(self):
        # OCR tidak menemukan teks apa pun -> field dilaporkan tidak ditemukan
        blank = self.tmp / "kosong.png"
        Image.new("RGB", (400, 300), (240, 240, 240)).save(blank)
        with patch("redaksi.redact.ocr_boxes", return_value=[]):
            res = redact_image(blank, preset="nik")
        self.assertEqual(res.not_found, ["nik"])

    def test_report_written(self):
        rp = self.tmp / "rep.json"
        res = redact_image(self.src, preset="nik", report_path=rp)
        import json

        data = json.loads(rp.read_text(encoding="utf-8"))
        self.assertEqual(data["output"], res.output)
        self.assertIn("nik", data["redacted"])
        self.assertGreater(data["ocr_boxes"], 0)


if __name__ == "__main__":
    unittest.main()
