from __future__ import annotations

from pathlib import Path
from typing import Protocol

from PIL import Image

from pixel_art_rebuilder.interfaces.types import RGB, Rect, ScreenGrab


class IScreenCapture(Protocol):
  def grab_at_cursor(self, cursor_x: int, cursor_y: int) -> ScreenGrab: ...

  def sample_pixel(self, image: Image.Image, x: int, y: int) -> RGB: ...

  def crop_region(self, image: Image.Image, rect: Rect) -> Image.Image: ...


class IImageLoader(Protocol):
  def load(self, path: Path) -> Image.Image: ...
