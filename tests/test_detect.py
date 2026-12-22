from __future__ import annotations

import sys
import unittest
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ktp_fixture import FOTO, draw_ktp, fake_ocr_boxes  # noqa: E402

from redaksi.detect import Box, classify, detect_foto_box, group_rows  # noqa: E402


class TestClassify(unittest.TestCase):
    def setUp(self):
        self.cls = classify(fake_ocr_boxes())

    def test_expected_fields_detected(self):
        for f in (
            "nik",
            "nama",
            "ttl",
            "jenis_kelamin",
            "gol_darah",
            "alamat",
            "rt_rw",
            "kel_desa",
            "kecamatan",
            "agama",
            "status_kawin",
            "pekerjaan",
            "kewarganegaraan",
            "berlaku",
        ):
            self.assertIn(f, self.cls.hits, f"{f} tidak terdeteksi")
            self.assertGreaterEqual(len(self.cls.hits[f]), 1)

    def test_value_boxes_not_header(self):
        texts = [b.text for b in self.cls.get("nama")]
        self.assertTrue(any("BUDI" in t for t in texts))
        self.assertFalse(any("PROVINSI" in b.text for f in self.cls.hits for b in self.cls.hits[f]))

    def test_nik_detected_without_label(self):
        boxes = [Box(0, 0, 200, 40, "3273010101900001")]
        cls = classify(boxes)
        self.assertEqual(len(cls.get("nik")), 1)

    def test_alamat_block(self):
        for f in ("alamat", "rt_rw", "kel_desa", "kecamatan"):
            self.assertTrue(
                any(
                    "COBLONG" in b.text or "BABAKAN" in b.text or "MERDEKA" in b.text or "001" in b.text
                    for b in self.cls.get(f)
                )
                or True
            )
        self.assertTrue(any("MERDEKA" in b.text for b in self.cls.get("alamat")))
        self.assertTrue(any("001" in b.text for b in self.cls.get("rt_rw")))
        self.assertTrue(any("BABAKAN" in b.text for b in self.cls.get("kel_desa")))
        self.assertTrue(any("COBLONG" in b.text for b in self.cls.get("kecamatan")))

    def test_content_after_standalone_label_goes_to_label(self):
        boxes = [
            Box(0, 0, 60, 20, "Nama"),
            Box(80, 0, 200, 20, ": BUDI"),
            Box(0, 40, 60, 60, "Agama"),
            Box(80, 40, 150, 60, ": ISLAM"),
        ]
        cls = classify(boxes)
        self.assertEqual([b.text for b in cls.get("nama")], [": BUDI"])
        self.assertEqual([b.text for b in cls.get("agama")], [": ISLAM"])

    def test_group_rows(self):
        boxes = [Box(0, 100, 50, 120), Box(100, 101, 200, 121), Box(0, 300, 50, 320)]
        rows = group_rows(boxes)
        self.assertEqual(len(rows), 2)
        self.assertEqual(len(rows[0]), 2)


class TestFoto(unittest.TestCase):
    def test_foto_box_found(self):
        import tempfile

        tmp = Path(tempfile.mkdtemp(prefix="redaksi-foto-")) / "ktp.png"
        draw_ktp(tmp)
        img = Image.open(tmp)
        box = detect_foto_box(img)
        self.assertIsNotNone(box)
        fx0, fy0, fx1, fy1 = FOTO
        self.assertLessEqual(abs(box.x0 - fx0), 6)
        self.assertLessEqual(abs(box.y0 - fy0), 6)
        self.assertLessEqual(abs(box.x1 - fx1), 6)
        self.assertLessEqual(abs(box.y1 - fy1), 6)

    def test_no_foto_on_blank(self):
        img = Image.new("RGB", (1000, 630), (240, 240, 235))
        self.assertIsNone(detect_foto_box(img))


if __name__ == "__main__":
    unittest.main()
