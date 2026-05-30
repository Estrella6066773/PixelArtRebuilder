from __future__ import annotations

from PIL import Image

from pixel_art_rebuilder.interfaces.types import RGB, Rect, ScreenGrab
from pixel_art_rebuilder.modules.capture.monitors import find_monitor_index


class ScreenCapture:
    def grab_at_cursor(self, cursor_x: int, cursor_y: int) -> ScreenGrab:
        import mss

        with mss.mss() as sct:
            index = find_monitor_index(sct.monitors, cursor_x, cursor_y)
            if index == 0:
                index = 1
            monitor = sct.monitors[index]
            shot = sct.grab(monitor)
            image = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
            return ScreenGrab(
                image=image,
                origin_x=int(monitor["left"]),
                origin_y=int(monitor["top"]),
                width=int(monitor["width"]),
                height=int(monitor["height"]),
            )

    def sample_pixel(self, image: Image.Image, x: int, y: int) -> RGB:
        w, h = image.size
        x = max(0, min(w - 1, x))
        y = max(0, min(h - 1, y))
        r, g, b = image.getpixel((x, y))[:3]
        return RGB(r, g, b)

    def crop_region(self, image: Image.Image, rect: Rect) -> Image.Image:
        n = rect.normalized()
        w, h = image.size
        x0 = max(0, min(w, n.x0))
        y0 = max(0, min(h, n.y0))
        x1 = max(0, min(w, n.x1))
        y1 = max(0, min(h, n.y1))
        if x1 <= x0 or y1 <= y0:
            return Image.new("RGB", (1, 1), (0, 0, 0))
        return image.crop((x0, y0, x1, y1))


class ImageLoader:
    def load(self, path) -> Image.Image:
        return Image.open(path).convert("RGB")
