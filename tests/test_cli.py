import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ktp_fixture import draw_ktp  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "redaksi", *args],
        capture_output=True,
        text=True,
        cwd=ROOT,
        env={"PYTHONPATH": str(ROOT / "src"), "PATH": os.environ.get("PATH", "/usr/bin:/bin")},
    )


class TestCli(unittest.TestCase):
    def test_fields_list(self):
        r = run("fields")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("nik", r.stdout)
        self.assertIn("standar", r.stdout)

    def test_fields_json(self):
        r = run("fields", "--json")
        data = json.loads(r.stdout)
        self.assertIn("foto", data["fields"])
        self.assertEqual(data["presets"]["nik"], ["nik"])

    def test_manual_redact(self):
        tmp = Path(tempfile.mkdtemp(prefix="redaksi-cli-"))
        src = tmp / "ktp.png"
        Image.new("RGB", (400, 300), (235, 235, 235)).save(src)
        out = tmp / "hasil.png"
        r = run("ktp", str(src), "--manual", "50,50,150,100", "--out", str(out))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(out.exists())
        px = Image.open(out).getpixel((100, 75))
        self.assertEqual(px, (0, 0, 0))
        self.assertEqual(Image.open(out).getpixel((10, 10)), (235, 235, 235))

    def test_unknown_field_exit_2(self):
        tmp = Path(tempfile.mkdtemp(prefix="redaksi-cli-"))
        src = draw_ktp(tmp / "ktp.png")
        r = run("ktp", str(src), "--sensor", "nik,hantu")
        self.assertEqual(r.returncode, 2)
        self.assertIn("tidak dikenal", r.stderr)

    def test_missing_file_exit_2(self):
        r = run("ktp", "/tidak/ada.jpg", "--manual", "1,1,2,2")
        self.assertEqual(r.returncode, 2)

    def test_out_with_multiple_inputs_rejected(self):
        tmp = Path(tempfile.mkdtemp(prefix="redaksi-cli-"))
        a = draw_ktp(tmp / "a.png")
        b = draw_ktp(tmp / "b.png")
        r = run("ktp", str(a), str(b), "--manual", "1,1,2,2", "--out", str(tmp / "x.png"))
        self.assertEqual(r.returncode, 2)
        self.assertIn("--out", r.stderr)

    def test_version(self):
        r = run("--version")
        self.assertEqual(r.returncode, 0)
        self.assertIn("redaksi 0.2.0", r.stdout)


if __name__ == "__main__":
    unittest.main()
