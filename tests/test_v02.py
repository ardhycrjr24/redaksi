"""Tes fitur v0.2: mosaik, dry-run, auto-rotate, laporan CSV, PDF, contoh, web UI."""

from __future__ import annotations

import base64
import csv
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ktp_fixture import draw_ktp, fake_ocr_boxes, text_bbox  # noqa: E402

from redaksi import redact_image, redact_pdf  # noqa: E402
from redaksi.detect import Box  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def _run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "redaksi", *args],
        capture_output=True,
        text=True,
        cwd=ROOT,
        env={"PYTHONPATH": str(ROOT / "src"), "PATH": os.environ.get("PATH", "/usr/bin:/bin")},
    )


def _has_fitz() -> bool:
    try:
        import fitz  # noqa: F401

        return True
    except Exception:
        return False


class TestV02(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="redaksi-v02-"))
        self.src = draw_ktp(self.tmp / "ktp.png")
        self.boxes = fake_ocr_boxes()
        self.patch = patch("redaksi.redact.ocr_boxes", return_value=self.boxes)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()

    # ---------- mosaik ----------
    def test_fill_mosaik_bukan_hitam_pekat(self):
        res = redact_image(self.src, preset="nik", fill_mode="mosaik")
        out = Image.open(res.output)
        x0, y0, x1, y1 = text_bbox("nik")
        crop = out.crop((x0, y0, x1, y1)).convert("L")
        data = (
            list(crop.get_flattened_data()) if hasattr(crop, "get_flattened_data") else list(crop.getdata())
        )
        dark = sum(1 for p in data if p < 25)
        self.assertLess(dark / len(data), 0.95, "mosaik tidak boleh jadi hitam pekat")
        self.assertEqual(res.report["fill"], "mosaik")

    def test_fill_mode_invalid(self):
        with self.assertRaises(ValueError):
            redact_image(self.src, preset="nik", fill_mode="hantu")

    # ---------- dry-run ----------
    def test_dry_run_tidak_menulis_file(self):
        out = self.tmp / "tidak-ada.jpg"
        res = redact_image(self.src, preset="nik", out=out, dry_run=True)
        self.assertFalse(out.exists())
        self.assertFalse(res.report["written"])
        self.assertIn("nik", res.redacted)

    def test_cli_dry_run(self):
        r = _run("ktp", str(self.src), "--manual", "1,1,2,2", "--dry-run", "--out", str(self.tmp / "x.png"))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("dry-run", r.stdout)
        self.assertFalse((self.tmp / "x.png").exists())

    # ---------- auto-rotate ----------
    def test_auto_rotate_memilih_orientasi_benar(self):
        # OCR palsu: gambar lanskap (normal) hanya sedikit kotak, gambar potret (terputar) banyak kotak
        def fake_ocr(img, backend="auto"):
            w, h = img.size
            if w > h:
                return [Box(0, 0, 10, 10, "x", 0.9)]
            return [Box(0, i * 20, 100, i * 20 + 15, f"baris{i}", 0.9) for i in range(8)]

        with patch("redaksi.redact.ocr_boxes", side_effect=fake_ocr):
            res = redact_image(self.src, sensor="nik", out=self.tmp / "r.png")
        self.assertEqual(res.report["rotated"], 90)
        # hasil diputar: lebar dan tinggi bertukar
        self.assertEqual(res.size, (630, 1000))

    def test_no_rotate_melewati_orientasi_lain(self):
        def fake_ocr(img, backend="auto"):
            w, h = img.size
            if w > h:
                return [Box(0, 0, 10, 10, "x", 0.9)]
            return [Box(0, i * 20, 100, i * 20 + 15, f"baris{i}", 0.9) for i in range(8)]

        with patch("redaksi.redact.ocr_boxes", side_effect=fake_ocr):
            res = redact_image(self.src, sensor="nik", out=self.tmp / "r2.png", auto_rotate=False)
        self.assertEqual(res.report["rotated"], 0)
        self.assertEqual(res.size, (1000, 630))

    # ---------- laporan CSV ----------
    def test_cli_report_csv(self):
        a = self.tmp / "a.png"
        b = self.tmp / "b.png"
        Image.new("RGB", (200, 100), (235, 235, 235)).save(a)
        Image.new("RGB", (200, 100), (230, 230, 230)).save(b)
        csv_path = self.tmp / "lap.csv"
        r = _run("ktp", str(a), str(b), "--manual", "5,5,50,40", "--dry-run", "--report-csv", str(csv_path))
        self.assertEqual(r.returncode, 0, r.stderr)
        rows = list(csv.DictReader(csv_path.open(encoding="utf-8")))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["written"], "no")
        self.assertEqual(rows[0]["fill"], "hitam")
        self.assertIn("ocr_boxes", rows[0])

    # ---------- webp ----------
    def test_webp_masuk_dan_keluar(self):
        src = self.tmp / "ktp.webp"
        Image.new("RGB", (240, 140), (235, 235, 235)).save(src, "WEBP")
        res = redact_image(src, sensor=[], manual_boxes=["10,10,70,60"])
        out = Path(res.output)
        self.assertEqual(out.suffix, ".webp")
        self.assertTrue(out.exists())
        self.assertEqual(Image.open(out).getpixel((30, 30))[:3], (0, 0, 0))

    # ---------- contoh ----------
    def test_cli_contoh(self):
        out = self.tmp / "ktp-sintetis.png"
        r = _run("contoh", str(out))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(out.exists())
        self.assertEqual(Image.open(out).size, (1000, 630))

    # ---------- PDF ----------
    @unittest.skipUnless(_has_fitz(), "pymupdf tidak terpasang")
    def test_pdf_dua_halaman(self):
        import fitz

        pdf = self.tmp / "scan.pdf"
        doc = fitz.open()
        for _ in range(2):
            page = doc.new_page(width=595, height=420)
            page.insert_image(page.rect, filename=str(self.src))
        doc.save(str(pdf))
        doc.close()

        res = redact_pdf(pdf, preset="standar")
        out = Path(res.output)
        self.assertTrue(out.exists())
        with fitz.open(str(out)) as d:
            self.assertEqual(d.page_count, 2)
        self.assertEqual(len(res.report["pages"]), 2)
        self.assertIn("nik", res.redacted)
        self.assertNotIn("nama", res.redacted)

    def test_pdf_tanpa_pymupdf_pesan_jelas(self):
        src = self.tmp / "x.pdf"
        src.write_bytes(b"%PDF-1.4\n")
        with patch.dict(sys.modules, {"fitz": None}), self.assertRaises(RuntimeError) as cm:
            redact_pdf(src)
        self.assertIn("redaksi[pdf]", str(cm.exception))


class TestWeb(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from redaksi.web import make_server

        cls.server = make_server("127.0.0.1", 0)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def _get(self, path: str) -> tuple[int, bytes]:
        with urllib.request.urlopen(self.base + path, timeout=15) as r:
            return r.status, r.read()

    def test_index_dan_fields(self):
        st, body = self._get("/")
        self.assertEqual(st, 200)
        self.assertIn("redaksi", body.decode("utf-8"))
        st, body = self._get("/api/fields")
        data = json.loads(body)
        self.assertIn("nik", data["fields"])

    def test_contoh_endpoint(self):
        st, body = self._get("/api/contoh")
        self.assertEqual(st, 200)
        self.assertEqual(Image.open(io.BytesIO(body)).size, (1000, 630))

    def test_redact_endpoint(self):
        tmp = Path(tempfile.mkdtemp(prefix="redaksi-web-"))
        src = draw_ktp(tmp / "ktp.png")
        raw = src.read_bytes()
        payload = {
            "image": "data:image/png;base64," + base64.b64encode(raw).decode(),
            "preset": "standar",
            "fill": "hitam",
        }
        req = urllib.request.Request(
            self.base + "/api/redact",
            data=json.dumps(payload).encode(),
            headers={"content-type": "application/json"},
            method="POST",
        )
        with patch("redaksi.redact.ocr_boxes", return_value=fake_ocr_boxes()):  # noqa: SIM117
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.loads(r.read())
        self.assertTrue(data["ok"])
        self.assertTrue(data["image"].startswith("data:image/jpeg;base64,"))
        self.assertIn("nik", data["report"]["redacted"])
        self.assertNotIn("nama", data["report"]["redacted"])
        img = Image.open(io.BytesIO(base64.b64decode(data["image"].split(",", 1)[1])))
        x0, y0, x1, y1 = text_bbox("nik")
        r_, g_, b_ = img.getpixel((x0 + 5, y0 + 5))[:3]
        self.assertLess(r_ + g_ + b_, 45, "piksel NIK harus gelap (toleransi kompresi JPEG)")

    def test_redact_endpoint_field_salah(self):
        payload = {"image": "data:image/png;base64," + base64.b64encode(b"x").decode(), "sensor": "hantu"}
        req = urllib.request.Request(
            self.base + "/api/redact",
            data=json.dumps(payload).encode(),
            headers={"content-type": "application/json"},
            method="POST",
        )
        with self.assertRaises(urllib.error.HTTPError) as cm:
            urllib.request.urlopen(req, timeout=30)
        self.assertEqual(cm.exception.code, 400)

    def test_404(self):
        with self.assertRaises(urllib.error.HTTPError) as cm:
            self._get("/tidak-ada")
        self.assertEqual(cm.exception.code, 404)


import urllib.error  # noqa: E402  (dipakai di TestWeb)

if __name__ == "__main__":
    unittest.main()
