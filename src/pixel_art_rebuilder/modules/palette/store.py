from __future__ import annotations

import json
from pathlib import Path

from pixel_art_rebuilder.interfaces.types import RGB
from pixel_art_rebuilder.modules.palette.dedup import merge_if_unique


class PaletteStore:
    def __init__(self) -> None:
        self._colors: list[RGB] = []

    def add(self, color: RGB) -> bool:
        return merge_if_unique(self._colors, color)

    def list(self) -> list[RGB]:
        return list(self._colors)

    def remove(self, index: int) -> None:
        if 0 <= index < len(self._colors):
            del self._colors[index]

    def clear(self) -> None:
        self._colors.clear()

    def replace(self, colors: list[RGB]) -> None:
        self._colors = [RGB(c.r, c.g, c.b) for c in colors]

    def save(self, path: Path) -> None:
        data = {
            "version": 1,
            "colors": [{"r": c.r, "g": c.g, "b": c.b} for c in self._colors],
        }
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    def load(self, path: Path) -> None:
        data = json.loads(path.read_text(encoding="utf-8"))
        self._colors.clear()
        for item in data.get("colors", []):
            self._colors.append(RGB(int(item["r"]), int(item["g"]), int(item["b"])))
