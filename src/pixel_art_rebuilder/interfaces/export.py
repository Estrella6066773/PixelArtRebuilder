from __future__ import annotations

from pathlib import Path
from typing import Protocol

from PIL import Image

from pixel_art_rebuilder.interfaces.types import RGB


class IRasterExporter(Protocol):
    def export(self, image: Image.Image, path: Path) -> None: ...


class IAsepriteExporter(Protocol):
    def export(
        self,
        image: Image.Image,
        palette: list[RGB],
        path: Path,
        *,
        name: str = "restored",
    ) -> None: ...
