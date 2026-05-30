from __future__ import annotations

import pytest
from PIL import Image

from pixel_art_rebuilder.modules.capture.decode import decode_image_bytes


def test_decode_image_bytes_from_png():
    image = Image.new("RGB", (2, 2), (255, 0, 0))
    from io import BytesIO

    buf = BytesIO()
    image.save(buf, format="PNG")
    decoded = decode_image_bytes(buf.getvalue())
    assert decoded.size == (2, 2)
    assert decoded.getpixel((0, 0)) == (255, 0, 0)


def test_decode_image_bytes_empty_raises():
    with pytest.raises(ValueError):
        decode_image_bytes(b"")
