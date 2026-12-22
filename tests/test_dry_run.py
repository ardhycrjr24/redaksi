"""Tests for --dry-run: report what would be redacted, write no output file."""
import json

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
    result = redact_image(src, sensor=[], manual_boxes=["10,10,60,40"], dry_run=True)
    assert result.dry_run is True
    assert result.output is None
    assert result.report["dry_run"] is True
    assert result.report["output"] is None
    assert len(result.manual) == 1
    assert list(tmp_path.iterdir()) == [src]


def test_redact_image_dry_run_rejects_out(tmp_path):
    src = _image(tmp_path)
    with pytest.raises(ValueError):
        redact_image(src, tmp_path / "out.png", sensor=[], dry_run=True)
    assert not (tmp_path / "out.png").exists()


def test_cli_dry_run_reports_without_writing(tmp_path, capsys):
    src = _image(tmp_path)
    rc = main(["ktp", str(src), "--manual", "10,10,60,40", "--dry-run", "--json"])
    assert rc == 0
    report = json.loads(capsys.readouterr().out)
    assert report["dry_run"] is True
    assert report["output"] is None
    assert len(report["manual"]) == 1
    assert list(tmp_path.iterdir()) == [src]


def test_cli_dry_run_rejects_out(tmp_path, capsys):
    src = _image(tmp_path)
    out = tmp_path / "out.png"
    assert main(["ktp", str(src), "--dry-run", "--out", str(out)]) == 2
    assert "--dry-run" in capsys.readouterr().err
    assert not out.exists()
