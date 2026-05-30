from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PIL import Image


@dataclass(frozen=True, slots=True)
class RGB:
    r: int
    g: int
    b: int

    def __post_init__(self) -> None:
        for name, value in (("r", self.r), ("g", self.g), ("b", self.b)):
            if not 0 <= value <= 255:
                raise ValueError(f"{name} must be 0..255, got {value}")

    def as_tuple(self) -> tuple[int, int, int]:
        return (self.r, self.g, self.b)

    def hex_str(self) -> str:
        return f"#{self.r:02X}{self.g:02X}{self.b:02X}"

    def distance_sq(self, other: RGB) -> int:
        return (
            (self.r - other.r) ** 2
            + (self.g - other.g) ** 2
            + (self.b - other.b) ** 2
        )


@dataclass(frozen=True, slots=True)
class Rect:
    x0: int
    y0: int
    x1: int
    y1: int

    def normalized(self) -> Rect:
        return Rect(
            min(self.x0, self.x1),
            min(self.y0, self.y1),
            max(self.x0, self.x1),
            max(self.y0, self.y1),
        )

    def width(self) -> int:
        n = self.normalized()
        return max(0, n.x1 - n.x0)

    def height(self) -> int:
        n = self.normalized()
        return max(0, n.y1 - n.y0)


@dataclass(frozen=True, slots=True)
class ScreenGrab:
    """单显示器截图（物理像素）及其在虚拟桌面上的位置。"""

    image: Image.Image
    origin_x: int = 0
    origin_y: int = 0
    width: int = 0
    height: int = 0


@dataclass(frozen=True, slots=True)
class SourceInput:
    """已载入的待复原图片（可来自文件路径或拖入的内存图像）。"""

    image: Image.Image
    path: Path | None = None
    name: str = "image"

    @property
    def display_label(self) -> str:
        if self.path is not None:
            return str(self.path)
        return self.name

    @property
    def sprite_name(self) -> str:
        if self.path is not None:
            return self.path.stem
        return self.name
