"""Deteksi kotak teks (OCR) dan klasifikasi field KTP."""

from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field as dc_field
from statistics import median

from PIL import Image

from .fields import FIELD_ORDER, label_at_start, labels_in_text, looks_like_nik


@dataclass
class Box:
    """Kotak teks dalam koordinat piksel gambar."""

    x0: int
    y0: int
    x1: int
    y1: int
    text: str = ""
    conf: float = 1.0

    @property
    def w(self) -> int:
        return self.x1 - self.x0

    @property
    def h(self) -> int:
        return self.y1 - self.y0

    @property
    def cx(self) -> float:
        return (self.x0 + self.x1) / 2

    @property
    def cy(self) -> float:
        return (self.y0 + self.y1) / 2

    def as_dict(self) -> dict:
        return {
            "x0": self.x0,
            "y0": self.y0,
            "x1": self.x1,
            "y1": self.y1,
            "text": self.text,
            "conf": self.conf,
        }


class OcrUnavailable(RuntimeError):
    """Tidak ada backend OCR yang terpasang."""


def _rapidocr_boxes(image: Image.Image) -> list[Box]:
    try:
        from rapidocr_onnxruntime import RapidOCR  # type: ignore
    except Exception as exc:  # pragma: no cover - tergantung lingkungan
        raise OcrUnavailable(
            'OCR belum terpasang. Jalankan: pip install "redaksi[ocr]" '
            f"(atau pakai --manual x0,y0,x1,y1). Detail: {exc}"
        ) from exc

    import numpy as np  # rapidocr sudah butuh numpy

    ocr = RapidOCR()
    arr = np.asarray(image.convert("RGB"))
    result, _ = ocr(arr)
    out: list[Box] = []
    for item in result or []:
        pts, text, score = item[0], item[1], float(item[2])
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        out.append(Box(int(min(xs)), int(min(ys)), int(max(xs)), int(max(ys)), str(text), score))
    return out


def ocr_boxes(image: Image.Image, backend: str = "auto") -> list[Box]:
    """Jalankan OCR dan kembalikan kotak teks. Backend: 'auto' | 'rapidocr'."""
    if backend in ("auto", "rapidocr"):
        return _rapidocr_boxes(image)
    raise ValueError(f"backend OCR tidak dikenal: {backend}")


# ---------- pengelompokan baris ----------


def group_rows(boxes: list[Box]) -> list[list[Box]]:
    """Kelompokkan kotak ke baris berdasarkan tumpang tindih vertikal, lalu urutkan kiri ke kanan."""
    if not boxes:
        return []
    ordered = sorted(boxes, key=lambda b: b.cy)
    rows: list[list[Box]] = []
    for b in ordered:
        placed = False
        for row in rows:
            ref = median([x.cy for x in row])
            ref_h = median([x.h for x in row])
            if abs(b.cy - ref) <= max(ref_h, b.h) * 0.6:
                row.append(b)
                placed = True
                break
        if not placed:
            rows.append([b])
    for row in rows:
        row.sort(key=lambda b: b.x0)
    rows.sort(key=lambda r: median([b.cy for b in r]))
    return rows


@dataclass
class Classification:
    hits: dict[str, list[Box]] = dc_field(default_factory=dict)
    unassigned: list[Box] = dc_field(default_factory=list)

    def get(self, field_name: str) -> list[Box]:
        return self.hits.get(field_name, [])


def classify(boxes: list[Box]) -> Classification:
    """Petakan kotak teks OCR ke field KTP.

    Aturan:
    - teks yang diawali label ("Nama", "Tempat/Tgl Lahir", ...) menjadi label; kotak di kanannya
      dalam baris yang sama dianggap nilainya
    - bila label dan nilai menyatu dalam satu kotak ("Kel/Desa : BABAKAN"), kotak itu langsung
      dianggap nilai
    - kotak berisi label di tengah teks (mis. "... Gol. Darah : O") dianggap nilai untuk label itu
    - kotak berisi 16 digit dengan kode provinsi wajar dianggap NIK walau tanpa label
    """
    cls = Classification()
    for row in group_rows(boxes):
        pending: str | None = None
        last: Box | None = None
        for b in row:
            # kotak yang jauh di kanan (bukan lanjutan nilai) tidak boleh ikut field sebelumnya
            if pending is not None and last is not None and (b.x0 - last.x1) > 1.5 * max(b.h, last.h):
                pending, last = None, None

            start = label_at_start(b.text)
            if start is not None:
                fname, rest = start
                pending, last = None, None
                if rest:
                    # label + nilai menyatu; kotak ini mencakup nilai (dan labelnya)
                    cls.hits.setdefault(fname, []).append(b)
                else:
                    pending = fname
                continue
            inside = labels_in_text(b.text)
            if inside:
                # kotak nilai yang kebetulan memuat label lain (mis. "LAKI-LAKI  Gol. Darah : O")
                # tetap dihitung milik label yang sedang menunggu di kirinya
                if pending is not None:
                    cls.hits.setdefault(pending, []).append(b)
                for fname in inside:
                    cls.hits.setdefault(fname, []).append(b)
                pending, last = None, None
                continue
            if looks_like_nik(b.text):
                cls.hits.setdefault("nik", []).append(b)
                pending, last = None, None
                continue
            if pending is not None:
                cls.hits.setdefault(pending, []).append(b)
                last = b
                continue
            cls.unassigned.append(b)
    return cls


# ---------- area foto (heuristik) ----------


def _largest_block(mask: list[list[bool]], min_area: int):
    """Komponen 4-tetangga terbesar di sebuah mask. Kembalikan (area, x0, y0, x1, y1) atau None."""
    if not mask or not mask[0]:
        return None
    h = len(mask)
    w = len(mask[0])
    seen = [[False] * w for _ in range(h)]
    best = None
    for sy in range(h):
        for sx in range(w):
            if not mask[sy][sx] or seen[sy][sx]:
                continue
            stack = [(sx, sy)]
            seen[sy][sx] = True
            area = 0
            x0 = x1 = sx
            y0 = y1 = sy
            while stack:
                cx, cy = stack.pop()
                area += 1
                if cx < x0:
                    x0 = cx
                if cx > x1:
                    x1 = cx
                if cy < y0:
                    y0 = cy
                if cy > y1:
                    y1 = cy
                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if 0 <= nx < w and 0 <= ny < h and mask[ny][nx] and not seen[ny][nx]:
                        seen[ny][nx] = True
                        stack.append((nx, ny))
            if area >= min_area and (best is None or area > best[0]):
                best = (area, x0, y0, x1 + 1, y1 + 1)
    return best


def detect_foto_box(image: Image.Image) -> Box | None:
    """Cari kotak foto di sisi kanan KTP dengan heuristik blok gelap berukuran besar.

    Gambar diperkecil dulu (lebar 200 px), dicari blok gelap terbesar yang bentuknya
    kira-kira persegi panjang dan berada di separuh kanan. Heuristik ini bisa meleset pada
    foto miring/latar gelap; untuk kasus itu pakai --manual atau --no-foto.
    """
    g = image.convert("L")
    w, h = g.size
    sw = 200
    sh = max(1, int(round(h * sw / w)))
    small = g.resize((sw, sh))
    px = small.load()
    vals = list(small.get_flattened_data()) if hasattr(small, "get_flattened_data") else list(small.getdata())
    bg = median(vals)
    thresh = bg - 40

    mask = [[px[x, y] < thresh for x in range(sw)] for y in range(sh)]
    block = _largest_block(mask, min_area=int(sw * sh * 0.012))
    if block is None:
        return None
    area, x0, y0, x1, y1 = block
    # bentuk & posisi harus masuk akal untuk foto KTP
    bw, bh = x1 - x0, y1 - y0
    if bw < sw * 0.10 or bh < sh * 0.20:
        return None
    if not 0.6 <= (bh / bw) <= 1.8:
        return None
    if (x0 + x1) / 2 < sw * 0.5:
        return None

    scale_x, scale_y = w / sw, h / sh
    return Box(
        int(x0 * scale_x),
        int(y0 * scale_y),
        int(x1 * scale_x),
        int(y1 * scale_y),
        text="(foto)",
        conf=0.5,
    )


def score_boxes(boxes: list[Box]) -> float:
    """Skor kasar kualitas OCR: jumlah kotak + total keyakinan."""
    return len(boxes) + sum(b.conf for b in boxes)


def ocr_boxes_auto(image: Image.Image, backend: str = "auto") -> tuple[list[Box], int]:
    """OCR dengan coba beberapa orientasi bila hasilnya sedikit.

    Kembalikan (kotak, sudut_derajat_berlawanan_jarum_jam_untuk_memutar_gambar).
    Orientasi 0 dicoba dulu; kalau kotaknya < 6, coba 90/180/270 dan pilih yang skornya
    paling tinggi. Gambar tidak diubah di sini; pemanggil yang memutar.
    """
    best_boxes = ocr_boxes(image, backend)
    best_angle = 0
    best_score = score_boxes(best_boxes)
    if len(best_boxes) >= 6:
        return best_boxes, 0
    for angle in (90, 180, 270):
        # PIL rotate positif = berlawanan jarum jam; kita putar gambar lalu catat sudutnya
        rotated = image.rotate(angle, expand=True)
        boxes = ocr_boxes(rotated, backend)
        sc = score_boxes(boxes)
        if sc > best_score + 0.5:
            best_score, best_boxes, best_angle = sc, boxes, angle
    return best_boxes, best_angle


def order_fields(hits: dict[str, list[Box]]) -> dict[str, list[Box]]:
    return {f: hits[f] for f in FIELD_ORDER if f in hits}
