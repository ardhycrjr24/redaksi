"""CLI redaksi."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from . import fields as F
from .detect import OcrUnavailable
from .redact import redact_image

HELP_EPILOG = """Contoh:
  redaksi ktp foto.jpg
  redaksi ktp foto.jpg --sensor nik,alamat
  redaksi ktp foto.jpg --biarkan nama,foto
  redaksi ktp foto.jpg --preset nik
  redaksi ktp foto.jpg --dry-run
  redaksi ktp *.jpg --json
  redaksi fields
"""


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="redaksi",
        description="Tutup data pribadi (NIK, nama, alamat, ...) di foto KTP, offline.",
        epilog=HELP_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--version", action="version", version=f"redaksi {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    k = sub.add_parser("ktp", help="sensor foto KTP")
    k.add_argument("files", nargs="+", help="file gambar (jpg/png)")
    k.add_argument("--out", help="nama file output (hanya bila 1 input)")
    k.add_argument("--sensor", help="daftar field yang disensor, pisah koma: nik,nama,alamat")
    k.add_argument("--biarkan", help="daftar field yang TIDAK disensor: nama,foto")
    k.add_argument("--preset", choices=sorted(F.PRESETS), default="semua", help="default: semua")
    k.add_argument("--manual", action="append", metavar="X0,Y0,X1,Y1",
                   help="kotak manual yang selalu ditutup (boleh berulang; tanpa OCR)")
    k.add_argument("--no-foto", action="store_true", help="jangan sentuh area foto")
    k.add_argument("--padding", type=int, default=4, help="tambah piksel di sekeliling kotak (default 4)")
    k.add_argument("--backend", choices=["auto", "rapidocr"], default="auto", help="backend OCR")
    k.add_argument("--dry-run", action="store_true",
                   help="tampilkan field yang akan disensor tanpa menulis file output")
    k.add_argument("--report", help="tulis laporan JSON ke file ini")
    k.add_argument("--json", action="store_true", help="cetak laporan JSON ke stdout")

    f = sub.add_parser("fields", help="daftar field yang dikenali")
    f.add_argument("--json", action="store_true")

    def _fields(a) -> int:
        if a.json:
            print(json.dumps({"fields": list(F.FIELD_ORDER), "presets": F.PRESETS, "descriptions": F.FIELD_DESCRIPTIONS},
                             ensure_ascii=False, indent=2))
            return 0
        print("Field yang dikenali:")
        for name in F.FIELD_ORDER:
            print(f"  {name:<16} {F.FIELD_DESCRIPTIONS.get(name, '')}")
        print("\nPreset:")
        for name, members in F.PRESETS.items():
            print(f"  {name:<8} {', '.join(members)}")
        print("\n'alamat' otomatis mencakup:", ", ".join(F.ALAMAT_GROUP))
        return 0

    k.set_defaults(func=_ktp)
    f.set_defaults(func=_fields)
    return p


def _ktp(a) -> int:
    if a.out and len(a.files) > 1:
        print("error: --out hanya boleh untuk 1 file input", file=sys.stderr)
        return 2
    if a.dry_run and a.out:
        print("error: --out tidak dapat dipakai bersama --dry-run", file=sys.stderr)
        return 2
    if a.sensor and a.biarkan:
        print("error: pilih --sensor atau --biarkan, jangan dua-duanya", file=sys.stderr)
        return 2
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
            res = redact_image(
                src,
                out=a.out,
                sensor=sensor_arg,
                keep=a.biarkan,
                preset=a.preset,
                manual_boxes=a.manual,
                foto=not a.no_foto,
                padding=a.padding,
                backend=a.backend,
                dry_run=a.dry_run,
                report_path=a.report if len(a.files) == 1 else None,
            )
        except OcrUnavailable as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        except (ValueError, FileNotFoundError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        if a.json:
            print(json.dumps(res.report, ensure_ascii=False, indent=2))
        else:
            got = ", ".join(res.redacted.keys()) or "-"
            if a.dry_run:
                print(f"[dry-run] {src}: tidak ada file yang ditulis")
                print(f"  akan disensor: {got}")
            else:
                print(f"{src} -> {res.output}")
                print(f"  disensor     : {got}")
            if res.not_found:
                print(f"  tidak ditemukan: {', '.join(res.not_found)}")
            if res.manual:
                print(f"  kotak manual : {len(res.manual)}")
    return rc


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args) or 0


if __name__ == "__main__":
    raise SystemExit(main())
