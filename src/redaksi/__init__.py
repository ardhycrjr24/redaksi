"""redaksi - tutup data pribadi (NIK, nama, alamat) di foto KTP, offline."""

__version__ = "0.2.0"

from .detect import Box, OcrUnavailable, classify, detect_foto_box, group_rows, ocr_boxes, ocr_boxes_auto  # noqa: F401
from .redact import (  # noqa: F401
    RedactResult,
    default_output_name,
    redact_any,
    redact_image,
    redact_image_bytes,
    redact_pdf,
    resolve_selection,
)

__all__ = [
    "__version__",
    "Box",
    "OcrUnavailable",
    "classify",
    "detect_foto_box",
    "group_rows",
    "ocr_boxes",
    "ocr_boxes_auto",
    "RedactResult",
    "redact_image",
    "redact_image_bytes",
    "redact_pdf",
    "redact_any",
    "resolve_selection",
    "default_output_name",
]
