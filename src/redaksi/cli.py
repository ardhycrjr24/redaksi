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
    return p


def _fields(a) -> int:
    if a.json:
        print(json.dumps({"fields": list(F.FIELD_ORDER), "presets": F.PRESETS,
                          "descriptions": F.FIELD_DESCRIPTIONS}, ensure_ascii=False, indent=2))
        return 0
    print("Field yang dikenali:")
    for name in F.FIELD_ORDER:
        print(f"  {name:<16}{F.FIELD_DESCRIPTIONS.get(name, '')}")
    print("\nPreset:")
    for name, members in F.PRESETS.items():
        print(f"  {name:<8}{', '.join(members)}")
    print("\n'alamat' otomatis mencakup:", ", ".join(F.ALAMAT_GROUP))
    return 0


def _ktp(a) -> int:
    if a.out and len(a.files) > 1:
        print("--out hanya untuk 1 file input.", file=sys.stderr)
        return 2
    if a.dry_run and a.out:
        print("--out tidak dapat dipakai bersama --dry-run.", file=sys.stderr)
        return 2
    sensor = a.sensor.split(",") if a.sensor else None
    biarkan = a.biarkan.split(",") if a.biarkan else None
    reports = []
    failed = 0
    for name in a.files:
        src = Path(name)
        try:
            rep = redact_image(src, a.out, sensor=sensor, biarkan=biarkan,
                               preset=a.preset, manual=a.manual, no_foto=a.no_foto,
                               padding=a.padding, backend=a.backend, dry_run=a.dry_run)
        except FileNotFoundError:
            print(f"{name}: file tidak ditemukan", file=sys.stderr)
            failed += 1
            continue
        except OcrUnavailable as e:
            print(f"{name}: {e}", file=sys.stderr)
            failed += 1
            continue
        except ValueError as e:
            print(f"{name}: {e}", file=sys.stderr)
            failed += 1
            continue
        reports.append(rep)
        if not a.json:
            tertutup = ", ".join(rep["redacted"]) or "-"
            if a.dry_run:
                print(f"[dry-run] {rep['input']}: akan disensor: {tertutup} "
                      f"({rep['boxes']} kotak); tidak ada file yang ditulis")
            else:
                print(f"{rep['output']}: disensor: {tertutup} ({rep['boxes']} kotak)")
            if rep["not_found"]:
                print(f"  tidak ketemu: {', '.join(rep['not_found'])}")
    if a.report:
        Path(a.report).write_text(json.dumps(reports, ensure_ascii=False, indent=2), encoding="utf-8")
    if a.json:
        print(json.dumps(reports, ensure_ascii=False, indent=2))
    return 1 if failed else 0


def main(argv=None) -> int:
    a = build_parser().parse_args(argv)
    if a.cmd == "fields":
        return _fields(a)
    return _ktp(a)


if __name__ == "__main__":
    sys.exit(main())
