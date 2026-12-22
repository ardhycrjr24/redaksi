"""redaksi - tutup data pribadi (NIK, nama, alamat) di foto KTP, offline."""
__version__ = "0.1.0"

from .detect import Box, OcrUnavailable, classify, detect_foto_box, group_rows, ocr_boxes  # noqa: F401
from .redact import RedactResult, default_output_name, redact_image, resolve_selection  # noqa: F401

__all__ = [
    "__version__", "Box", "OcrUnavailable", "classify", "detect_foto_box", "group_rows",
    "ocr_boxes", "RedactResult", "redact_image", "resolve_selection", "default_output_name",
]
