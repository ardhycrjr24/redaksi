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


def resolve_selection(sensor=None, keep=None, preset="semua"):
    if sensor is not None:
        names = F.parse_field_list(sensor) if isinstance(sensor, str) else list(sensor)
        return F.expand_fields(names)
    if keep:
        names = F.parse_field_list(keep) if isinstance(keep, str) else list(keep)
        return F.expand_fields([f for f in F.FIELD_ORDER if f not in set(names)])
    if preset not in F.PRESETS:
        raise ValueError(f"preset tidak dikenal: {preset}. Pilih: {', '.join(F.PRESETS)}")
    return list(F.PRESETS[preset])


def _fill_box(img, box, padding, fill):
    w, h = img.size
    x0 = max(0, int(box.x0) - padding)
    y0 = max(0, int(box.y0) - padding)
    x1 = min(w, int(round(box.x1)) + padding)
    y1 = min(h, int(round(box.y1)) + padding)
    if x1 <= x0 or y1 <= y0:
        return
    ImageDraw.Draw(img).rectangle([x0, y0, x1, y1], fill=fill)


def redact_image(src, out=None, *, sensor=None, keep=None, preset="semua", manual_boxes=None, foto=True, backend="auto", padding=DEFAULT_PADDING, fill=(0, 0, 0), dry_run=False, report_path=None):
    src_p = Path(src)
    if not src_p.exists():
        raise FileNotFoundError(f"gambar tidak ditemukan: {src_p}")
    if dry_run and out is not None:
        raise ValueError("out tidak dapat dipakai bersama dry_run")
    selected = resolve_selection(sensor=sensor, keep=keep, preset=preset)
    if "foto" in selected and not foto:
        selected = [f for f in selected if f != "foto"]
    manual = [item if isinstance(item, Box) else parse_manual_box(item) for item in manual_boxes or []]
    img = Image.open(src_p)
    img.load()
    size = img.size
    text_fields = [f for f in selected if f != "foto"]
    redacted = {}
    backend_used = "none"
    report = {}
    if text_fields:
        if not manual and backend == "none":
            raise RuntimeError("tidak ada OCR dan tidak ada kotak manual: tidak ada yang bisa dideteksi")
        boxes = ocr_boxes(img, backend=backend)
        backend_used = "rapidocr" if backend in ("auto", "rapidocr") else backend
        cls = classify(boxes)
        for f in text_fields:
            hits = cls.get(f)
            if hits:
                redacted[f] = hits
        report["ocr_boxes"] = len(boxes)
        report["unassigned_boxes"] = len(cls.unassigned)
    else:
        report["ocr_boxes"] = 0
    if "foto" in selected:
        fotobox = detect_foto_box(img)
        if fotobox is not None:
            redacted["foto"] = [fotobox]
        backend_used = backend_used if backend_used != "none" else "heuristik"
    out_p = None
    if not dry_run:
        canvas = Image.new(img.mode if img.mode in ("RGB", "L", "RGBA") else "RGB", img.size)
        canvas.paste(img)
        if canvas.mode == "RGBA":
            canvas = canvas.convert("RGB")
        for f in selected:
            for b in redacted.get(f, []):
                _fill_box(canvas, b, padding, fill)
        for b in manual:
            _fill_box(canvas, b, padding, fill)
        out_p = Path(out) if out else default_output_name(src_p)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        ext = out_p.suffix.lower()
        if ext in (".jpg", ".jpeg"):
            canvas.save(out_p, format="JPEG", quality=JPEG_QUALITY, optimize=True)
        else:
            canvas.save(out_p, format="PNG" if ext == ".png" else None)
    not_found = [f for f in selected if f not in redacted and not (f == "foto" and not foto)]
    if manual:
        not_found = [f for f in not_found if f != "manual"]
    report.update({"tool": "redaksi", "source": str(src_p), "output": str(out_p) if out_p else None, "dry_run": dry_run, "size": {"width": size[0], "height": size[1]}, "selected": selected, "redacted": {f: [b.as_dict() for b in boxes] for f, boxes in redacted.items()}, "manual": [b.as_dict() for b in manual], "not_found": not_found, "backend": backend_used, "padding": padding})
    if report_path:
        rp = Path(report_path)
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return RedactResult(source=str(src_p), output=str(out_p) if out_p else None, selected=selected, not_found=not_found, redacted=redacted, manual=manual, size=size, backend=backend_used, dry_run=dry_run, report=report)
