"""Decode one uploaded photo and keep a bounded JPEG without original metadata."""

from base64 import b64decode
from io import BytesIO

from fastapi import HTTPException
from PIL import Image, ImageOps

MAX_BYTES = 5 * 1024 * 1024
MAX_ENCODED = 4 * ((MAX_BYTES + 2) // 3)


def process_cover(encoded: str) -> bytes:
    try:
        raw = b64decode(encoded, validate=True)
        if len(raw) > MAX_BYTES:
            raise ValueError
        with Image.open(BytesIO(raw), formats=("JPEG", "PNG", "WEBP")) as image:
            if image.width * image.height > 20_000_000 or getattr(
                image, "is_animated", False
            ):
                raise ValueError
            image.thumbnail((1600, 1600))
            photo = ImageOps.exif_transpose(image).convert("RGB")
            result = BytesIO()
            photo.save(result, format="JPEG", quality=85)
    except (ValueError, OSError, SyntaxError, Image.DecompressionBombError):
        raise HTTPException(
            422,
            "Choose a valid still JPEG, PNG or WebP photo up to 5 MB and 20 megapixels.",
        ) from None
    return result.getvalue()
