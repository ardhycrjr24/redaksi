"""Tes end-to-end dengan OCR sungguhan (rapidocr). Di-skip bila OCR tidak terpasang."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ktp_fixture import FOTO, draw_ktp, text_bbox  # noqa: E402

from redaksi import redact_image  # noqa: E402


def _ocr_available() -> bool:
    try:
        import rapidocr_onnxruntime  # noqa: F401

        return True
    except Exception:
        return False


def _dark_ratio(img: Image.Image, box) -> float:
    x0, y0, x1, y1 = (int(v) for v in box)
    crop = img.crop((x0, y0, x1, y1)).convert("L")
    d = list(crop.get_flattened_data()) if hasattr(crop, "get_flattened_data") else list(crop.getdata())
    return sum(1 for p in d if p < 25) / max(1, len(d))


@unittest.skipUnless(_ocr_available(), "rapidocr-onnxruntime tidak terpasang")
class TestOcrEndToEnd(unittest.TestCase):
    def test_semua_field_terbaca_dan_tertutup(self):
        tmp = Path(tempfile.mkdtemp(prefix="redaksi-ocr-"))
        src = draw_ktp(tmp / "ktp.png")
        res = redact_image(src, preset="standar")
        self.assertEqual(res.backend, "rapidocr")

        # field kunci harus terdeteksi dari OCR asli (preset standar: nama & foto dibiarkan)
        for f in ("nik", "alamat", "rt_rw", "kel_desa", "kecamatan", "ttl", "agama", "berlaku"):
            self.assertIn(f, res.redacted, f"tidak terdeteksi: {f}; not_found={res.not_found}")
        self.assertNotIn("nama", res.redacted)
        self.assertEqual(res.not_found, [])

        out = Image.open(res.output)
        self.assertGreater(_dark_ratio(out, text_bbox("nik")), 0.9, "NIK tidak tertutup")
        self.assertGreater(_dark_ratio(out, text_bbox("alamat")), 0.9, "alamat tidak tertutup")
        self.assertLess(_dark_ratio(out, text_bbox("nama")), 0.1, "nama ikut tertutup padahal preset standar")
        self.assertLess(_dark_ratio(out, FOTO), 0.1, "foto ikut tertutup padahal preset standar")

    def test_sensor_nik_saja(self):
        tmp = Path(tempfile.mkdtemp(prefix="redaksi-ocr-"))
        src = draw_ktp(tmp / "ktp.png")
        res = redact_image(src, sensor="nik")
        self.assertIn("nik", res.redacted)
        out = Image.open(res.output)
        self.assertGreater(_dark_ratio(out, text_bbox("nik")), 0.9)
        self.assertLess(_dark_ratio(out, text_bbox("nama")), 0.1)


if __name__ == "__main__":
    unittest.main()
