#!/usr/bin/env python3
"""Buat docs/demo.gif: KTP sintetis -> dipindai -> disensor (preset standar).

Butuh Pillow + OCR (pip install "redaksi[ocr]").

    python scripts/make_demo.py
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from redaksi.contoh import draw_ktp  # noqa: E402
from redaksi.redact import redact_image  # noqa: E402

OUT_DIR = ROOT / "docs"
GIF = OUT_DIR / "demo.gif"
BEFORE = OUT_DIR / "ktp-asli-sintetis.png"
AFTER = OUT_DIR / "ktp-redaksi.png"

WIDTH = 700


def fit(img: Image.Image, width: int) -> Image.Image:
    h = int(round(img.height * width / img.width))
    return img.resize((width, h), Image.LANCZOS)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    src = OUT_DIR / "_ktp_sementara.png"
    draw_ktp(src)

    res = redact_image(src, out=AFTER, preset="standar")
    print("field disensor:", ", ".join(res.redacted))
    if res.not_found:
        print("tidak ditemukan:", res.not_found)

    before_full = Image.open(src).convert("RGB")
    after_full = Image.open(AFTER).convert("RGB")
    before_full.save(BEFORE)
    src.unlink()

    before = fit(before_full, WIDTH)
    after = fit(after_full, WIDTH)
    w, h = after.size

    frames: list[Image.Image] = []
    durations: list[int] = []

    # 1) gambar asli diam sebentar (5 frame x 200ms = 1s)
    for _ in range(4):
        frames.append(before.copy())
        durations.append(220)

    # 2) garis pindai bergerak kiri ke kanan: kiri = hasil sensor, kanan = asli
    steps = 18
    for i in range(steps + 1):
        x = int(w * i / steps)
        frame = before.copy()
        frame.paste(after.crop((0, 0, x, h)), (0, 0))
        d = ImageDraw.Draw(frame)
        if 0 < x < w:
            d.rectangle([x - 2, 0, x + 2, h], fill=(46, 204, 113))
        frames.append(frame)
        durations.append(55)

    # 3) hasil akhir tahan sebentar (5 frame x 300ms = 1.5s)
    for _ in range(4):
        frames.append(after.copy())
        durations.append(330)

    # kuantisasi supaya file GIF kecil
    pal = after.quantize(colors=32, method=Image.MEDIANCUT, dither=Image.NONE)
    q = [f.quantize(palette=pal, dither=Image.NONE) for f in frames]
    q[0].save(GIF, save_all=True, append_images=q[1:], duration=durations, loop=0, optimize=True, disposal=2)
    print(f"ditulis: {GIF.relative_to(ROOT)} ({GIF.stat().st_size // 1024} KB, {len(frames)} frame)")


if __name__ == "__main__":
    main()
