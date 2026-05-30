from __future__ import annotations

from pathlib import Path

from PIL import Image

_SUFFIX_TO_FORMAT: dict[str, str] = {
    ".png": "PNG",
    ".bmp": "BMP",
    ".gif": "GIF",
    ".webp": "WEBP",
    ".jpg": "JPEG",
    ".jpeg": "JPEG",
}


class RasterWriter:
    """按路径后缀导出 RGB 栅格图。"""

    def export(self, image: Image.Image, path: Path) -> None:
        rgb = image.convert("RGB") if image.mode != "RGB" else image
        ext = path.suffix.lower()
        fmt = _SUFFIX_TO_FORMAT.get(ext)
        if fmt is None:
            raise ValueError(f"不支持的栅格格式: {ext or '(无后缀)'}")
        path.parent.mkdir(parents=True, exist_ok=True)
        rgb.save(path, format=fmt)
