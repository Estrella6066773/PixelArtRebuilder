from __future__ import annotations

from pathlib import Path

from PIL import Image


class PngWriter:
    """导出 1 像素 1 格的 RGB PNG。"""

    def export(self, image: Image.Image, path: Path) -> None:
        if image.mode != "RGB":
            rgb = image.convert("RGB")
        else:
            rgb = image
        path.parent.mkdir(parents=True, exist_ok=True)
        rgb.save(path, format="PNG")
