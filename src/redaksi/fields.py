"""Definisi field KTP, label yang dikenali, dan preset.

Semua nama field memakai huruf kecil dengan garis bawah, supaya mudah diketik di CLI.
"""

from __future__ import annotations

import re

# urutan tampil di laporan & bantuan
FIELD_ORDER: tuple[str, ...] = (
    "nik",
    "nama",
    "ttl",
    "jenis_kelamin",
    "gol_darah",
    "alamat",
    "rt_rw",
    "kel_desa",
    "kecamatan",
    "agama",
    "status_kawin",
    "pekerjaan",
    "kewarganegaraan",
    "berlaku",
    "foto",
)

# label teks yang dicari di hasil OCR (sudah dalam bentuk ternormalisasi)
LABELS: dict[str, tuple[str, ...]] = {
    "nik": ("nik",),
    "nama": ("nama",),
    "ttl": ("tempat/tgl lahir", "tempat/tanggal lahir", "tempat tgl lahir", "ttl"),
    "jenis_kelamin": ("jenis kelamin",),
    "gol_darah": ("gol. darah", "gol darah"),
    "alamat": ("alamat",),
    "rt_rw": ("rt/rw", "rt rw"),
    "kel_desa": ("kel/desa", "kelurahan/desa", "kel. desa"),
    "kecamatan": ("kecamatan",),
    "agama": ("agama",),
    "status_kawin": ("status perkawinan", "status kawin"),
    "pekerjaan": ("pekerjaan",),
    "kewarganegaraan": ("kewarganegaraan",),
    "berlaku": ("berlaku hingga",),
}

# "alamat" mencakup baris-baris di bawahnya
ALAMAT_GROUP: tuple[str, ...] = ("rt_rw", "kel_desa", "kecamatan")

PRESETS: dict[str, tuple[str, ...]] = {
    # semua field teks + foto
    "semua": tuple(f for f in FIELD_ORDER),
    # yang paling sering dipakai: sensor NIK & data lain, biarkan nama + foto terlihat
    "standar": tuple(f for f in FIELD_ORDER if f not in ("nama", "foto")),
    # cuma NIK
    "nik": ("nik",),
}

FIELD_DESCRIPTIONS: dict[str, str] = {
    "nik": "Nomor NIK (16 digit)",
    "nama": "Nama lengkap",
    "ttl": "Tempat/tanggal lahir",
    "jenis_kelamin": "Jenis kelamin",
    "gol_darah": "Golongan darah",
    "alamat": "Alamat (termasuk RT/RW, Kel/Desa, Kecamatan)",
    "rt_rw": "RT/RW",
    "kel_desa": "Kelurahan/Desa",
    "kecamatan": "Kecamatan",
    "agama": "Agama",
    "status_kawin": "Status perkawinan",
    "pekerjaan": "Pekerjaan",
    "kewarganegaraan": "Kewarganegaraan",
    "berlaku": "Berlaku hingga",
    "foto": "Area foto (heuristik kotak gelap di kanan)",
}

_NIK_DIGITS = re.compile(r"\D")


def normalize(text: str) -> str:
    """Huruf kecil, spasi dirapatkan, buang tanda baca yang tidak relevan."""
    t = (text or "").lower()
    t = t.replace("\u2013", "-").replace("\u2014", "-")
    t = re.sub(r"[^a-z0-9/.\-\s]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t.strip(" .-")


def label_at_start(text: str) -> tuple[str, str] | None:
    """Kalau teks diawali label field, kembalikan (field, sisa_teks).

    sisa_teks kosong berarti label berdiri sendiri (nilai ada di kotak sebelah kanannya).
    """
    t = normalize(text).lstrip(": ").strip()
    if not t:
        return None
    # label terpanjang dulu supaya "status perkawinan" tidak kalah oleh "status"
    pairs = sorted(
        ((lbl, field) for field, lbls in LABELS.items() for lbl in lbls),
        key=lambda p: -len(p[0]),
    )
    for lbl, field in pairs:
        if t == lbl:
            return field, ""
        if t.startswith(lbl + ":") or t.startswith(lbl + " "):
            rest = t[len(lbl) :].lstrip(" :").strip()
            return field, rest
    return None


def labels_in_text(text: str) -> list[str]:
    """Semua field yang labelnya muncul di mana pun dalam teks."""
    t = normalize(text)
    found: list[str] = []
    for field, lbls in LABELS.items():
        if any(lbl in t for lbl in lbls):
            found.append(field)
    return found


def digits_of(text: str) -> str:
    return _NIK_DIGITS.sub("", text or "")


def looks_like_nik(text: str) -> bool:
    """16 digit (boleh berspasi/tanda hubung) dan kode provinsi masuk akal (11-96)."""
    d = digits_of(text)
    if len(d) != 16:
        return False
    return 11 <= int(d[:2]) <= 96


def expand_fields(fields) -> list[str]:
    """Tambahkan anggota ALAMAT_GROUP bila 'alamat' dipilih. Urutan tetap FIELD_ORDER."""
    s = set(fields)
    if "alamat" in s:
        s.update(ALAMAT_GROUP)
    return [f for f in FIELD_ORDER if f in s]


def parse_field_list(value: str) -> list[str]:
    """'nik, alamat' -> ['nik','alamat']; error bila ada nama tak dikenal."""
    unknown = []
    out = []
    for part in (value or "").replace(" ", ",").split(","):
        p = part.strip().lower().replace("-", "_")
        if not p:
            continue
        if p not in FIELD_ORDER:
            unknown.append(p)
        elif p not in out:
            out.append(p)
    if unknown:
        raise ValueError(f"field tidak dikenal: {', '.join(unknown)}. Pilih: {', '.join(FIELD_ORDER)}")
    return out
