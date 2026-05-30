from __future__ import annotations

from typing import Protocol

from PIL import Image

from pixel_art_rebuilder.interfaces.types import RGB


class IRegionRestorer(Protocol):
  def restore_solid_color(self, region: Image.Image) -> RGB: ...
