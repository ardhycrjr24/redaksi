"""Tests for --dry-run: report what would be redacted, write no output file."""
import json
from unittest.mock import patch

import pytest
from PIL import Image

from redaksi.cli import main
from redaksi.redact import redact_image


def _image(tmp_path):
    src = tmp_path / "ktp.png"
    Image.new("RGB", (200, 120), "white").save(src)
    return src


def test_redact_image_dry_run_writes_no_file(tmp_path):
    src = _image(tmp_path)
    report = redact_image(src, sensor=[], manual=["10,10,60,40"], dry_run=True)
    assert report["dry_run"] is True
    assert report["output"] is None
    assert report["boxes"] == 1
    assert report["manual_boxes"] == 1
    assert list(tmp_path.iterdir()) == [src]


def test_redact_image_dry_run_rejects_destination(tmp_path):
    src = _image(tmp_path)
    with pytest.raises(ValueError):
        redact_image(src, tmp_path / "out.png", sensor=[], dry_run=True)
    assert not (tmp_path / "out.png").exists()


def test_cli_dry_run_reports_without_writing(tmp_path, capsys):
    src = _image(tmp_path)
    fake = {"input": str(src), "output": None, "dry_run": True,
            "redacted": ["nik", "nama"], "not_found": [], "boxes": 2}
    with patch("redaksi.cli.redact_image", return_value=fake) as redact:
        assert main(["ktp", str(src), "--dry-run", "--json"]) == 0
    assert redact.call_args.kwargs["dry_run"] is True
    assert json.loads(capsys.readouterr().out)[0]["output"] is None
    assert list(tmp_path.iterdir()) == [src]


def test_cli_dry_run_rejects_out(tmp_path, capsys):
    src = _image(tmp_path)
    out = tmp_path / "out.png"
    assert main(["ktp", str(src), "--dry-run", "--out", str(out)]) == 2
    assert "--dry-run" in capsys.readouterr().err
    assert not out.exists()
