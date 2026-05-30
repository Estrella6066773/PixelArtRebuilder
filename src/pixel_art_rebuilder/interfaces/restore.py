from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from PIL import Image

from pixel_art_rebuilder.interfaces.algorithm import GridDetectMode, RestoreSettings
from pixel_art_rebuilder.interfaces.types import RGB


@dataclass(frozen=True)
class GridDetection:
    block_size: int
    canvas_size: tuple[int, int]
    offset_x: int = 0
    offset_y: int = 0


class IGridDetector(Protocol):
    def detect(
        self,
        image: Image.Image,
        *,
        block_size_hint: int | None = None,
        mode: GridDetectMode = GridDetectMode.BOUNDARY_ALIGN,
    ) -> GridDetection: ...


class IQuantizer(Protocol):
    def quantize(
        self,
        image: Image.Image,
        palette: list[RGB],
        block_size: int,
        *,
        offset_x: int = 0,
        offset_y: int = 0,
        settings: RestoreSettings | None = None,
    ) -> Image.Image: ...
