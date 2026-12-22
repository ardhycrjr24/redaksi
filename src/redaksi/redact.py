"""Inti redaksi: buka gambar, deteksi field, tutup kotaknya, simpan hasil + laporan."""

from __future__ import annotations

import io
import json
from collections.abc import Iterable
from dataclasses import dataclass
from dataclasses import field as dc_field
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

from . import fields as F
from .detect import Box, Classification, classify, detect_foto_box, ocr_boxes

DEFAULT_PADDING = 4
JPEG_QUALITY = 92
FILL_MODES = ("hitam", "mosaik")
PDF_DPI = 200
IMAGE_SUFFIXES = (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff")


@dataclass
class RedactResult:
    source: str
    output: str
    selected: list[str]
    not_found: list[str]
    redacted: dict[str, list[Box]] = dc_field(default_factory=dict)
    manual: list[Box] = dc_field(default_factory=list)
    size: tuple[int, int] = (0, 0)
    backend: str = "none"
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
        names = F.parse_field_list(sensor) if isinstance(sensor, str) else list(sensor)
        return F.expand_fields(names)
    if keep:
        names = F.parse_field_list(keep) if isinstance(keep, str) else list(keep)
        return F.expand_fields([f for f in F.FIELD_ORDER if f not in set(names)])
    if preset not in F.PRESETS:
        raise ValueError(f"preset tidak dikenal: {preset}. Pilih: {', '.join(F.PRESETS)}")
    return list(F.PRESETS[preset])


def _parse_manual(manual_boxes: Iterable[Box | str] | None) -> list[Box]:
    out: list[Box] = []
    for item in manual_boxes or []:
        out.append(item if isinstance(item, Box) else parse_manual_box(item))
    return out


def _detect_boxes(img: Image.Image, backend: str, auto_rotate: bool) -> tuple[list[Box], int]:
    """Jalankan OCR; bila kotak sangat sedikit dan auto_rotate aktif, coba 3 orientasi lain."""
    boxes = ocr_boxes(img, backend=backend)
    angle = 0
    if auto_rotate and len(boxes) < 6:
        best = len(boxes) + sum(b.conf for b in boxes)
        for a in (90, 180, 270):
            cand = ocr_boxes(img.rotate(a, expand=True), backend=backend)
            sc = len(cand) + sum(b.conf for b in cand)
            if sc > best + 0.5:
                best, angle, boxes = sc, a, cand
    return boxes, angle


def _fill_box(
    img: Image.Image,
    box: Box,
    padding: int,
    fill: tuple[int, int, int] = (0, 0, 0),
    fill_mode: str = "hitam",
    mosaic_size: int = 12,
) -> None:
    w, h = img.size
    x0 = max(0, int(box.x0) - padding)
    y0 = max(0, int(box.y0) - padding)
    x1 = min(w, int(round(box.x1)) + padding)
    y1 = min(h, int(round(box.y1)) + padding)
    if x1 <= x0 or y1 <= y0:
        return
    if fill_mode == "mosaik":
        region = img.crop((x0, y0, x1, y1))
        rw, rh = region.size
        if rw < 2 or rh < 2:
            return
        m = max(2, mosaic_size)
        small = region.resize((max(1, rw // m), max(1, rh // m)), Image.BILINEAR)
        big = small.resize((rw, rh), Image.NEAREST)
        img.paste(big, (x0, y0))
        return
    ImageDraw.Draw(img).rectangle([x0, y0, x1, y1], fill=fill)


def _new_canvas(img: Image.Image) -> Image.Image:
    """Salinan bersih tanpa metadata (EXIF/GPS) untuk digambar."""
    mode = img.mode if img.mode in ("RGB", "L", "RGBA") else "RGB"
    canvas = Image.new(mode, img.size)
    canvas.paste(img)
    if canvas.mode == "RGBA":  # jadikan RGB supaya bisa disimpan JPEG
        canvas = canvas.convert("RGB")
    return canvas


def _save(canvas: Image.Image, out_p: Path) -> None:
    out_p.parent.mkdir(parents=True, exist_ok=True)
    ext = out_p.suffix.lower()
    if ext in (".jpg", ".jpeg"):
        canvas.save(out_p, format="JPEG", quality=JPEG_QUALITY, optimize=True)
    elif ext == ".webp":
        canvas.save(out_p, format="WEBP", quality=90)
    else:
        canvas.save(out_p, format="PNG" if ext == ".png" else None)


def _redact_pil(
    img: Image.Image,
    selected: list[str],
    manual: list[Box],
    *,
    foto: bool,
    backend: str,
    auto_rotate: bool,
    padding: int,
    fill: tuple[int, int, int],
    fill_mode: str,
    mosaic_size: int,
) -> tuple[Image.Image, dict[str, list[Box]], list[str], dict]:
    """Proses satu gambar PIL. Kembalikan (canvas, redacted, not_found, meta)."""
    if fill_mode not in FILL_MODES:
        raise ValueError(f"fill_mode tidak dikenal: {fill_mode}. Pilih: {', '.join(FILL_MODES)}")
    img = ImageOps.exif_transpose(img)  # hormati tag orientasi kamera

    text_fields = [f for f in selected if f != "foto"]
    redacted: dict[str, list[Box]] = {}
    meta: dict = {"ocr_boxes": 0, "unassigned_boxes": 0, "rotated": 0, "backend": "none"}

    if text_fields:
        boxes, angle = _detect_boxes(img, backend, auto_rotate)
        if angle:
            img = img.rotate(angle, expand=True)
            meta["rotated"] = angle
        meta["backend"] = "rapidocr" if backend in ("auto", "rapidocr") else backend
        cls: Classification = classify(boxes)
        for f in text_fields:
            hits = cls.get(f)
            if hits:
                redacted[f] = hits
        meta["ocr_boxes"] = len(boxes)
        meta["unassigned_boxes"] = len(cls.unassigned)

    if "foto" in selected:
        fotobox = detect_foto_box(img)
        if fotobox is not None:
            redacted["foto"] = [fotobox]
        if meta["backend"] == "none":
            meta["backend"] = "heuristik"

    canvas = _new_canvas(img)
    for f in selected:
        for b in redacted.get(f, []):
            _fill_box(canvas, b, padding, fill, fill_mode, mosaic_size)
    for b in manual:
        _fill_box(canvas, b, padding, fill, fill_mode, mosaic_size)

    found = set(redacted)
    not_found = [f for f in selected if f not in found and not (f == "foto" and not foto)]
    return canvas, redacted, not_found, meta


def redact_image(
    src: str | Path,
    out: str | Path | None = None,
    *,
    sensor: str | Iterable[str] | None = None,
    keep: str | Iterable[str] | None = None,
    preset: str = "semua",
    manual_boxes: Iterable[Box | str] | None = None,
    foto: bool = True,
    backend: str = "auto",
    auto_rotate: bool = True,
    padding: int = DEFAULT_PADDING,
    fill: tuple[int, int, int] = (0, 0, 0),
    fill_mode: str = "hitam",
    mosaic_size: int = 12,
    dry_run: bool = False,
    report_path: str | Path | None = None,
) -> RedactResult:
    """Sensor field KTP pada `src`, tulis ke `out` (default: <nama>.redaksi.<ext>).

    Bila OCR tidak tersedia, fungsi ini tetap jalan asal field yang disensor hanya 'foto'
    atau `manual_boxes` diisi. Selain itu akan melempar OcrUnavailable.
    """
    src_p = Path(src)
    if not src_p.exists():
        raise FileNotFoundError(f"gambar tidak ditemukan: {src_p}")

    selected = resolve_selection(sensor=sensor, keep=keep, preset=preset)
    if "foto" in selected and not foto:
        selected = [f for f in selected if f != "foto"]
    manual = _parse_manual(manual_boxes)

    img = Image.open(src_p)
    img.load()
    canvas, redacted, not_found, meta = _redact_pil(
        img,
        selected,
        manual,
        foto=foto,
        backend=backend,
        auto_rotate=auto_rotate,
        padding=padding,
        fill=fill,
        fill_mode=fill_mode,
        mosaic_size=mosaic_size,
    )

    out_p = Path(out) if out else default_output_name(src_p)
    if not dry_run:
        _save(canvas, out_p)

    report = {
        "tool": "redaksi",
        "source": str(src_p),
        "output": str(out_p),
        "written": not dry_run,
        "size": {"width": canvas.size[0], "height": canvas.size[1]},
        "selected": selected,
        "redacted": {f: [b.as_dict() for b in boxes] for f, boxes in redacted.items()},
        "manual": [b.as_dict() for b in manual],
        "not_found": not_found,
        "padding": padding,
        "fill": fill_mode,
        **meta,
    }
    if report_path:
        rp = Path(report_path)
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    return RedactResult(
        source=str(src_p),
        output=str(out_p),
        selected=selected,
        not_found=not_found,
        redacted=redacted,
        manual=manual,
        size=canvas.size,
        backend=meta["backend"],
        report=report,
    )


def redact_pdf(
    src: str | Path,
    out: str | Path | None = None,
    *,
    sensor: str | Iterable[str] | None = None,
    keep: str | Iterable[str] | None = None,
    preset: str = "semua",
    manual_boxes: Iterable[Box | str] | None = None,
    foto: bool = True,
    backend: str = "auto",
    auto_rotate: bool = True,
    padding: int = DEFAULT_PADDING,
    fill: tuple[int, int, int] = (0, 0, 0),
    fill_mode: str = "hitam",
    mosaic_size: int = 12,
    dry_run: bool = False,
    report_path: str | Path | None = None,
) -> RedactResult:
    """Sensor KTP di setiap halaman PDF. Butuh ekstra `redaksi[pdf]` (pymupdf)."""
    try:
        import fitz  # type: ignore
    except Exception as exc:  # pragma: no cover - tergantung lingkungan
        raise RuntimeError('Input PDF butuh pymupdf. Pasang: pip install "redaksi[pdf]"') from exc

    src_p = Path(src)
    if not src_p.exists():
        raise FileNotFoundError(f"PDF tidak ditemukan: {src_p}")

    selected = resolve_selection(sensor=sensor, keep=keep, preset=preset)
    if "foto" in selected and not foto:
        selected = [f for f in selected if f != "foto"]
    manual = _parse_manual(manual_boxes)

    src_doc = fitz.open(str(src_p))
    out_doc = fitz.open()
    pages_report: list[dict] = []
    merged: dict[str, list[Box]] = {}
    not_found_union: list[str] = []
    backend_used = "none"
    last_size = (0, 0)

    for i, page in enumerate(src_doc, start=1):
        pix = page.get_pixmap(dpi=PDF_DPI)
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        canvas, redacted, not_found, meta = _redact_pil(
            img,
            selected,
            manual,
            foto=foto,
            backend=backend,
            auto_rotate=auto_rotate,
            padding=padding,
            fill=fill,
            fill_mode=fill_mode,
            mosaic_size=mosaic_size,
        )
        backend_used = meta["backend"] if backend_used == "none" else backend_used
        last_size = canvas.size
        for f, boxes in redacted.items():
            merged.setdefault(f, []).extend(boxes)
        for f in not_found:
            if f not in not_found_union:
                not_found_union.append(f)
        pages_report.append(
            {
                "page": i,
                "size": {"width": canvas.size[0], "height": canvas.size[1]},
                "redacted": {f: [b.as_dict() for b in boxes] for f, boxes in redacted.items()},
                "not_found": not_found,
                "ocr_boxes": meta["ocr_boxes"],
                "rotated": meta["rotated"],
            }
        )
        buf = io.BytesIO()
        canvas.save(buf, format="PNG")
        new_page = out_doc.new_page(width=page.rect.width, height=page.rect.height)
        new_page.insert_image(new_page.rect, stream=buf.getvalue())

    out_p = Path(out) if out else default_output_name(src_p)
    if not dry_run:
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_doc.save(str(out_p))
    out_doc.close()
    src_doc.close()

    report = {
        "tool": "redaksi",
        "source": str(src_p),
        "output": str(out_p),
        "written": not dry_run,
        "kind": "pdf",
        "size": {"width": last_size[0], "height": last_size[1]},
        "selected": selected,
        "redacted": {f: [b.as_dict() for b in boxes] for f, boxes in merged.items()},
        "manual": [b.as_dict() for b in manual],
        "not_found": not_found_union,
        "padding": padding,
        "fill": fill_mode,
        "pages": pages_report,
        "ocr_boxes": sum(p["ocr_boxes"] for p in pages_report),
        "backend": backend_used,
    }
    if report_path:
        rp = Path(report_path)
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    return RedactResult(
        source=str(src_p),
        output=str(out_p),
        selected=selected,
        not_found=not_found_union,
        redacted=merged,
        manual=manual,
        size=last_size,
        backend=backend_used,
        report=report,
    )


def redact_any(src: str | Path, out: str | Path | None = None, **kw) -> RedactResult:
    """Pilih otomatis: PDF lewat redact_pdf, lainnya redact_image."""
    if str(src).lower().endswith(".pdf"):
        return redact_pdf(src, out, **kw)
    return redact_image(src, out, **kw)


def redact_image_bytes(
    data: bytes,
    *,
    sensor: str | Iterable[str] | None = None,
    keep: str | Iterable[str] | None = None,
    preset: str = "semua",
    foto: bool = True,
    backend: str = "auto",
    auto_rotate: bool = True,
    padding: int = DEFAULT_PADDING,
    fill: tuple[int, int, int] = (0, 0, 0),
    fill_mode: str = "hitam",
    mosaic_size: int = 12,
    out_format: str = "JPEG",
) -> tuple[bytes, dict]:
    """Seperti redact_image tetapi bekerja pada bytes gambar (dipakai web UI).

    Kembalikan (bytes_hasil, laporan). Metadata EXIF tidak pernah ikut keluar.
    """
    selected = resolve_selection(sensor=sensor, keep=keep, preset=preset)
    if "foto" in selected and not foto:
        selected = [f for f in selected if f != "foto"]
    img = Image.open(io.BytesIO(data))
    img.load()
    canvas, redacted, not_found, meta = _redact_pil(
        img,
        selected,
        [],
        foto=foto,
        backend=backend,
        auto_rotate=auto_rotate,
        padding=padding,
        fill=fill,
        fill_mode=fill_mode,
        mosaic_size=mosaic_size,
    )
    buf = io.BytesIO()
    if out_format.upper() in ("JPEG", "JPG"):
        canvas.convert("RGB").save(buf, format="JPEG", quality=JPEG_QUALITY, optimize=True)
    else:
        canvas.save(buf, format="PNG")
    report = {
        "tool": "redaksi",
        "size": {"width": canvas.size[0], "height": canvas.size[1]},
        "selected": selected,
        "redacted": {f: [b.as_dict() for b in boxes] for f, boxes in redacted.items()},
        "not_found": not_found,
        "padding": padding,
        "fill": fill_mode,
        **meta,
    }
    return buf.getvalue(), report
