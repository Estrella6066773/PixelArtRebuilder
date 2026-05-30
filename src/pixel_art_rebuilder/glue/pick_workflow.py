from __future__ import annotations

from dataclasses import dataclass

from pixel_art_rebuilder.interfaces.capture import IScreenCapture
from pixel_art_rebuilder.interfaces.palette import IPaletteStore
from pixel_art_rebuilder.interfaces.region import IRegionRestorer
from pixel_art_rebuilder.interfaces.types import RGB, Rect, ScreenGrab


@dataclass
class PickResult:
    color: RGB
    added: bool


class PickWorkflow:
    def __init__(
        self,
        capture: IScreenCapture,
        restorer: IRegionRestorer,
        palette: IPaletteStore,
    ) -> None:
        self._capture = capture
        self._restorer = restorer
        self._palette = palette
        self._frozen: ScreenGrab | None = None

    @property
    def is_active(self) -> bool:
        return self._frozen is not None

    def on_alt_pressed(self, cursor_x: int, cursor_y: int) -> ScreenGrab:
        self._frozen = self._capture.grab_at_cursor(cursor_x, cursor_y)
        return self._frozen

    def on_alt_released(self) -> None:
        self._frozen = None

    def preview_region(self, rect: Rect) -> RGB:
        if self._frozen is None:
            raise RuntimeError("取色模式未激活")
        region = self._capture.crop_region(self._frozen.image, rect)
        return self._restorer.restore_solid_color(region)

    def on_click(self, x: int, y: int) -> PickResult:
        if self._frozen is None:
            raise RuntimeError("取色模式未激活")
        color = self._capture.sample_pixel(self._frozen.image, x, y)
        added = self._palette.add(color)
        return PickResult(color=color, added=added)

    def on_region_selected(self, rect: Rect) -> PickResult:
        if self._frozen is None:
            raise RuntimeError("取色模式未激活")
        region = self._capture.crop_region(self._frozen.image, rect)
        color = self._restorer.restore_solid_color(region)
        added = self._palette.add(color)
        return PickResult(color=color, added=added)
