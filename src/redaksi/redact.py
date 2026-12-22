"""Inti redaksi: buka gambar, deteksi field, tutup kotaknya, simpan hasil + laporan."""
from __future__ import annotations

import json
from dataclasses import dataclass, field as dc_field
from pathlib import Path
from typing import Iterable

from PIL import Image, ImageDraw

from . import fields as F
from .detect import Box, Classification, classify, detect_foto_box, ocr_boxes

DEFAULT_PADDING = 4
JPEG_QUALITY = 92


@dataclass
class RedactResult:
    source: str
    output: str | None
    selected: list[str]
    not_found: list[str]
    redacted: dict[str, list[Box]] = dc_field(default_factory=dict)
    manual: list[Box] = dc_field(default_factory=list)
    size: tuple[int, int] = (0, 0)
    backend: str = "none"
    dry_run: bool = False
    report: dict = dc_field(default_factory=dict)


def default_output_name(src: Path) -> Path:
    """foto.jpg -> foto.redaksi.jpg"""
    suffix = src.suffix or ".jpg"
    return src.with_name(f"{src.stem}.redaksi{suffix}")


def parse_manual_box(value: str) -> Box:
    """'x0,y0,x1,y1' -> Box. Dipakai untuk mode manual tanpa OCR."""
    parts = [p.strip() for p in str(value).replace(" ", ",").split(",") if p.strip() != ""]
    if len(parts) != 4:
        raise ValueError(f"kotak manual harus 4 angka: x0,y0,x1,y1 (dapat: {value!r})")
    try:
        x0, y0, x1, y1 = (int(float(p)) for p in parts)
    except ValueError:
        raise ValueError(f"kotak manual harus angka: {value!r}") from None
    if x1 <= x0 or y1 <= y0:
        raise ValueError(f"kotak manual tidak valid (x1 harus > x0, y1 > y0): {value!r}")
    return Box(x0, y0, x1, y1, text="(manual)", conf=1.0)


def resolve_selection(
    sensor: str | Iterable[str] | None = None,
    keep: str | Iterable[str] | None = None,
    preset: str = "semua",
) -> list[str]:
    """Tentukan field yang akan disensor.

    Prioritas: `sensor` > `keep` > `preset`.
    `alamat` otomatis mencakup rt_rw, kel_desa, kecamatan.
    """
    if sensor is not None:
        # list kosong = tidak ada field otomatis (dipakai mode --manual saja)
        names = F.parse_field_list(sensor)
    elif keep is not None:
        drop = set(F.parse_field_list(keep))
        names = [f for f in F.FIELD_ORDER if f not in drop]
    else:
        names = list(F.PRESETS[preset])
    return F.expand(names)


def _save(img: Image.Image, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.suffix.lower() in (".jpg", ".jpeg"):
        img.convert("RGB").save(dst, quality=JPEG_QUALITY)
    else:
        img.save(dst)


def redact_image(
    src: str | Path,
    dst: str | Path | None = None,
    *,
    sensor: str | Iterable[str] | None = None,
    keep: str | Iterable[str] | None = None,
    biarkan: str | Iterable[str] | None = None,
    preset: str = "semua",
    manual: Iterable[str] | None = None,
    no_foto: bool = False,
    padding: int = DEFAULT_PADDING,
    backend: str = "auto",
    dry_run: bool = False,
) -> dict:
    """Sensor satu gambar. Mengembalikan laporan (dict) yang juga bisa ditulis ke JSON.

    Dengan ``dry_run=True`` deteksi tetap dijalankan, tetapi tidak ada file
    output yang ditulis dan ``output`` pada laporan bernilai ``None``.
    """
    src = Path(src)
    if not src.exists():
        raise FileNotFoundError(str(src))
    if dry_run and dst is not None:
        raise ValueError("dst tidak dapat dipakai bersama dry_run")
    dst = None if dry_run else (Path(dst) if dst else default_output_name(src))
    if dst is not None and dst.resolve() == src.resolve():
        raise ValueError("output tidak boleh menimpa file asli")
    selected = resolve_selection(sensor, keep if keep is not None else biarkan, preset)
    manual_boxes = [parse_manual_box(m) for m in (manual or [])]

    img = Image.open(src)
    img.load()
    w, h = img.size

    found: dict[str, list[Box]] = {}
    used_backend = "none"
    if selected:
        boxes, used_backend = ocr_boxes(img, backend=backend)
        cls: Classification = classify(boxes)
        for name in selected:
            if name == "foto":
                continue
            if cls.fields.get(name):
                found[name] = cls.fields[name]
        if "foto" in selected and not no_foto:
            fb = detect_foto_box(img)
            if fb is not None:
                found["foto"] = [fb]
    not_found = [f for f in selected if f not in found]

    if not dry_run:
        draw = ImageDraw.Draw(img)
        for boxes in found.values():
            for b in boxes:
                draw.rectangle(
                    [max(0, b.x0 - padding), max(0, b.y0 - padding),
                     min(w, b.x1 + padding), min(h, b.y1 + padding)],
                    fill="black",
                )
        for b in manual_boxes:
            draw.rectangle([b.x0, b.y0, b.x1, b.y1], fill="black")
        _save(img, dst)

    total = sum(len(v) for v in found.values()) + len(manual_boxes)
    report = {
        "input": str(src),
        "output": str(dst) if dst is not None else None,
        "dry_run": dry_run,
        "size": [w, h],
        "backend": used_backend,
        "selected": selected,
        "redacted": sorted(found),
        "not_found": not_found,
        "boxes": total,
        "manual_boxes": len(manual_boxes),
        "details": {k: [b.as_dict() for b in v] for k, v in sorted(found.items())},
    }
    return report


def write_report(report: dict, path: str | Path) -> None:
    Path(path).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
