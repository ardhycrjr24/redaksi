"""CLI redaksi."""

from __future__ import annotations

import argparse
import contextlib
import csv
import json
import sys
from pathlib import Path

from . import __version__
from . import fields as F
from .detect import OcrUnavailable
from .redact import FILL_MODES, redact_any

HELP_EPILOG = """Contoh:
  redaksi ktp foto.jpg
  redaksi ktp foto.jpg --sensor nik,alamat
  redaksi ktp foto.jpg --biarkan nama,foto
  redaksi ktp foto.jpg --preset nik --fill mosaik
  redaksi ktp scan.pdf --preset standar
  redaksi ktp *.jpg --report-csv laporan.csv
  redaksi web
  redaksi contoh contoh-ktp.png
  redaksi fields
"""

CSV_COLUMNS = [
    "source",
    "output",
    "written",
    "redacted",
    "not_found",
    "ocr_boxes",
    "rotated",
    "fill",
    "backend",
]


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="redaksi",
        description="Tutup data pribadi (NIK, nama, alamat, ...) di foto KTP, offline.",
        epilog=HELP_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--version", action="version", version=f"redaksi {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    k = sub.add_parser("ktp", help="sensor foto/PDF KTP")
    k.add_argument("files", nargs="+", help="file gambar (jpg/png/webp) atau PDF")
    k.add_argument("--out", help="nama file output (hanya bila 1 input)")
    k.add_argument("--sensor", help="daftar field yang disensor, pisah koma: nik,nama,alamat")
    k.add_argument("--biarkan", help="daftar field yang TIDAK disensor: nama,foto")
    k.add_argument("--preset", choices=sorted(F.PRESETS), default="semua", help="default: semua")
    k.add_argument(
        "--manual",
        action="append",
        metavar="X0,Y0,X1,Y1",
        help="kotak manual yang selalu ditutup (boleh berulang; tanpa OCR)",
    )
    k.add_argument("--no-foto", action="store_true", help="jangan sentuh area foto")
    k.add_argument("--fill", choices=FILL_MODES, default="hitam", help="cara menutup: hitam atau mosaik")
    k.add_argument("--no-rotate", action="store_true", help="jangan coba orientasi lain saat OCR sedikit")
    k.add_argument("--padding", type=int, default=4, help="tambah piksel di sekeliling kotak (default 4)")
    k.add_argument("--backend", choices=["auto", "rapidocr"], default="auto", help="backend OCR")
    k.add_argument("--dry-run", action="store_true", help="tampilkan hasil deteksi tanpa menulis gambar")
    k.add_argument("--report", help="tulis laporan JSON ke file ini (1 input)")
    k.add_argument("--report-csv", help="tulis laporan CSV untuk semua input")
    k.add_argument("--json", action="store_true", help="cetak laporan JSON ke stdout")

    f = sub.add_parser("fields", help="daftar field yang dikenali")
    f.add_argument("--json", action="store_true")

    w = sub.add_parser("web", help="buka web UI lokal (drag-and-drop)")
    w.add_argument("--host", default="127.0.0.1", help="default 127.0.0.1 (hanya komputer ini)")
    w.add_argument("--port", type=int, default=8000, help="default 8000")

    c = sub.add_parser("contoh", help="tulis KTP sintetis untuk mencoba")
    c.add_argument(
        "out", nargs="?", default="ktp-sintetis.png", help="path tujuan (default ktp-sintetis.png)"
    )

    k.set_defaults(func=_ktp)
    f.set_defaults(func=_fields)
    w.set_defaults(func=_web)
    c.set_defaults(func=_contoh)
    return p


def _fields(a) -> int:
    if a.json:
        print(
            json.dumps(
                {"fields": list(F.FIELD_ORDER), "presets": F.PRESETS, "descriptions": F.FIELD_DESCRIPTIONS},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    print("Field yang dikenali:")
    for name in F.FIELD_ORDER:
        print(f"  {name:<16} {F.FIELD_DESCRIPTIONS.get(name, '')}")
    print("\nPreset:")
    for name, members in F.PRESETS.items():
        print(f"  {name:<8} {', '.join(members)}")
    print("\n'alamat' otomatis mencakup:", ", ".join(F.ALAMAT_GROUP))
    return 0


def _web(a) -> int:
    from .web import serve

    serve(host=a.host, port=a.port)
    return 0


def _contoh(a) -> int:
    from .contoh import draw_ktp

    p = draw_ktp(a.out)
    print(f"KTP sintetis ditulis ke {p}")
    print("Coba: redaksi ktp " + str(p) + " --preset standar")
    return 0


def _ktp(a) -> int:
    if a.out and len(a.files) > 1:
        print("error: --out hanya boleh untuk 1 file input", file=sys.stderr)
        return 2
    if a.sensor and a.biarkan:
        print("error: pilih --sensor atau --biarkan, jangan dua-duanya", file=sys.stderr)
        return 2

    rows: list[dict] = []
    rc = 0
    for f in a.files:
        src = Path(f)
        if not src.exists():
            print(f"error: tidak ditemukan: {src}", file=sys.stderr)
            rc = 2
            continue
        try:
            # --manual tanpa --sensor/--biarkan = hanya tutup kotak manual (tanpa OCR)
            sensor_arg = a.sensor if a.sensor else ([] if (a.manual and not a.biarkan) else None)
            res = redact_any(
                src,
                out=a.out,
                sensor=sensor_arg,
                keep=a.biarkan,
                preset=a.preset,
                manual_boxes=a.manual,
                foto=not a.no_foto,
                padding=a.padding,
                fill_mode=a.fill,
                auto_rotate=not a.no_rotate,
                dry_run=a.dry_run,
                backend=a.backend,
                report_path=a.report if len(a.files) == 1 else None,
            )
        except OcrUnavailable as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        except (ValueError, FileNotFoundError, RuntimeError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2

        if a.json:
            print(json.dumps(res.report, ensure_ascii=False, indent=2))
        else:
            got = ", ".join(res.redacted.keys()) or "-"
            arrow = "->" if not a.dry_run else "(dry-run)"
            print(f"{src} {arrow} {res.output}")
            print(f"  disensor     : {got}")
            if res.not_found:
                print(f"  tidak ditemukan: {', '.join(res.not_found)}")
            if res.manual:
                print(f"  kotak manual : {len(res.manual)}")

        rows.append(
            {
                "source": res.source,
                "output": res.output,
                "written": "no" if a.dry_run else "yes",
                "redacted": ";".join(res.redacted.keys()),
                "not_found": ";".join(res.not_found),
                "ocr_boxes": res.report.get("ocr_boxes", 0),
                "rotated": res.report.get("rotated", 0),
                "fill": a.fill,
                "backend": res.backend,
            }
        )

    if a.report_csv:
        rp = Path(a.report_csv)
        rp.parent.mkdir(parents=True, exist_ok=True)
        with rp.open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=CSV_COLUMNS)
            w.writeheader()
            w.writerows(rows)
    return rc


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args) or 0
    except BrokenPipeError:
        # mis. `redaksi fields | head`: keluar tenang tanpa traceback
        with contextlib.suppress(Exception):
            sys.stdout.close()
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
