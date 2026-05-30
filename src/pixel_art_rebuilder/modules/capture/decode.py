from __future__ import annotations

from io import BytesIO

from PIL import Image


def decode_image_bytes(data: bytes) -> Image.Image:
    if not data:
        raise ValueError("图像数据为空")
    return Image.open(BytesIO(data)).convert("RGB")
