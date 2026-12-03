"""Local printed-text OCR, not mathematical handwriting recognition.

Optional Pillow and system Tesseract dependencies; no remote service.
"""
from io import BytesIO
import os
from pathlib import Path
import subprocess
import tempfile
import warnings

MAX_IMAGE = 2 * 1024 * 1024
MAX_PIXELS = 4_000_000
MAX_DIMENSION = 3000
TESSERACT = "/usr/bin/tesseract"


def recognize(raw, content_type):
    if type(raw) is not bytes or not 1 <= len(raw) <= MAX_IMAGE:
        raise ValueError("Image size outside limits")
    formats = {"image/png": "PNG", "image/jpeg": "JPEG"}
    if content_type not in formats:
        raise ValueError("Only PNG and JPEG images supported")
    try:
        from PIL import Image, ImageOps
    except ImportError as error:
        raise RuntimeError("Optional local OCR dependencies unavailable") from error
    if not Path(TESSERACT).is_file() or not os.access(TESSERACT, os.X_OK):
        raise RuntimeError("Local OCR unavailable")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(raw), formats=[formats[content_type]]) as image:
                w, h = image.size
                if (image.format != formats[content_type] or getattr(image, "n_frames", 1) != 1
                        or not 1 <= w <= MAX_DIMENSION or not 1 <= h <= MAX_DIMENSION
                        or w * h > MAX_PIXELS):
                    raise ValueError("Image dimensions or format outside limits")
                image.load()
                oriented = ImageOps.exif_transpose(image).convert("L")
                # Copy pixels only; discard EXIF, ICC and other metadata.
                cleaned = Image.new("L", oriented.size)
                cleaned.paste(oriented)
    except (OSError, SyntaxError, Image.DecompressionBombError, Image.DecompressionBombWarning) as error:
        raise ValueError("Invalid image") from error
    with tempfile.TemporaryDirectory(prefix="remetheon-ocr-") as tmp:
        encoded = BytesIO()
        cleaned.save(encoded, format="PNG")
        pixels = encoded.getvalue()
        cleaned.close()
        try:
            result = subprocess.run([TESSERACT, "stdin", "stdout", "-l", "eng", "--psm", "7"],
                                    cwd=tmp, env={"PATH": "/usr/bin:/bin", "HOME": tmp,
                                                  "TMPDIR": tmp, "OMP_THREAD_LIMIT": "1"},
                                    input=pixels, stdout=subprocess.PIPE,
                                    stderr=subprocess.DEVNULL, timeout=12, check=True)
        except (OSError, subprocess.SubprocessError) as error:
            raise RuntimeError("Local OCR failed") from error
        if len(result.stdout) > 4096:
            raise ValueError("OCR output exceeds limit")
        text = result.stdout.decode("utf-8", errors="strict").strip()
        if not text or len(text) > 512 or any(ord(c) < 32 and c not in "\t\n" for c in text):
            raise ValueError("No supported printed text recognized")
        return {"text": text, "confirmation_required": True, "verification_status": "unverified",
                "scope": "Printed single-line text; recognition may be incorrect"}
