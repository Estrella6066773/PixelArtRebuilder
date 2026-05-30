from __future__ import annotations

import numpy as np
from PIL import Image

from pixel_art_rebuilder.interfaces.algorithm import DitherMode, RestoreSettings
from pixel_art_rebuilder.interfaces.types import RGB
from pixel_art_rebuilder.modules.restore.color_match import match_palette_index

_BAYER_4X4 = np.array(
    [
        [0, 8, 2, 10],
        [12, 4, 14, 6],
        [3, 11, 1, 9],
        [15, 7, 13, 5],
    ],
    dtype=np.float64,
) / 16.0 - 0.5


def apply_dither(
    indexed: Image.Image,
    palette: list[RGB],
    settings: RestoreSettings,
) -> Image.Image:
    if settings.dither == DitherMode.NONE:
        return indexed

    w, h = indexed.size
    flat_palette = [c.as_tuple() for c in palette]
    arr = np.array(indexed, dtype=np.uint8).astype(np.float64)
    rgb_grid = np.zeros((h, w, 3), dtype=np.float64)
    for y in range(h):
        for x in range(w):
            rgb_grid[y, x] = flat_palette[int(arr[y, x])]

    if settings.dither == DitherMode.FLOYD_STEINBERG:
        out_idx = _floyd_steinberg(rgb_grid, palette, settings)
    elif settings.dither == DitherMode.BAYER_4X4:
        out_idx = _bayer_ordered(rgb_grid, palette, settings)
    else:
        return indexed

    result = Image.new("P", (w, h))
    pil_palette = [v for rgb in flat_palette for v in rgb]
    pil_palette += [0] * (768 - len(pil_palette))
    result.putpalette(pil_palette[:768])
    result.putdata(out_idx.ravel().tolist())
    return result


def _floyd_steinberg(
    rgb: np.ndarray,
    palette: list[RGB],
    settings: RestoreSettings,
) -> np.ndarray:
    h, w = rgb.shape[:2]
    work = rgb.copy()
    out = np.zeros((h, w), dtype=np.uint8)

    for y in range(h):
        for x in range(w):
            old = work[y, x].copy()
            old_clamped = tuple(int(np.clip(v, 0, 255)) for v in old)
            idx = match_palette_index(old_clamped, palette, settings)
            new = np.array(palette[idx].as_tuple(), dtype=np.float64)
            out[y, x] = idx
            work[y, x] = new
            err = old - new
            if x + 1 < w:
                work[y, x + 1] += err * (7 / 16)
            if y + 1 < h:
                if x > 0:
                    work[y + 1, x - 1] += err * (3 / 16)
                work[y + 1, x] += err * (5 / 16)
                if x + 1 < w:
                    work[y + 1, x + 1] += err * (1 / 16)

    return out


def _bayer_ordered(
    rgb: np.ndarray,
    palette: list[RGB],
    settings: RestoreSettings,
) -> np.ndarray:
    h, w = rgb.shape[:2]
    out = np.zeros((h, w), dtype=np.uint8)
    spread = 32.0

    for y in range(h):
        for x in range(w):
            threshold = _BAYER_4X4[y % 4, x % 4] * spread
            adjusted = rgb[y, x] + threshold
            old_clamped = tuple(int(np.clip(v, 0, 255)) for v in adjusted)
            out[y, x] = match_palette_index(old_clamped, palette, settings)

    return out
