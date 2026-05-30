from __future__ import annotations

import numpy as np
from PIL import Image

from pixel_art_rebuilder.interfaces.algorithm import RestoreSettings
from pixel_art_rebuilder.interfaces.types import RGB
from pixel_art_rebuilder.modules.restore.block_aggregate import aggregate_block_rgb
from pixel_art_rebuilder.modules.restore.color_match import match_palette_index, nearest_palette_index
from pixel_art_rebuilder.modules.restore.dither import apply_dither

__all__ = ["BlockQuantizer", "nearest_palette_index", "match_palette_index"]


class BlockQuantizer:
    def quantize(
        self,
        image: Image.Image,
        palette: list[RGB],
        block_size: int,
        *,
        offset_x: int = 0,
        offset_y: int = 0,
        settings: RestoreSettings | None = None,
    ) -> Image.Image:
        if not palette:
            raise ValueError("色卡不能为空")

        cfg = settings or RestoreSettings()
        block_size = max(1, block_size)
        offset_x = max(0, offset_x)
        offset_y = max(0, offset_y)
        src = image.convert("RGB")
        w, h = src.size
        if offset_x >= w or offset_y >= h:
            raise ValueError("网格偏移超出图片范围")

        cropped_w = w - offset_x
        cropped_h = h - offset_y
        out_w = cropped_w // block_size
        out_h = cropped_h // block_size
        if out_w < 1 or out_h < 1:
            raise ValueError("图片尺寸不足以按给定像素块边长分块")

        arr = np.asarray(src, dtype=np.uint8)
        arr = arr[offset_y : offset_y + out_h * block_size, offset_x : offset_x + out_w * block_size]
        out = Image.new("P", (out_w, out_h))
        flat_palette = [c.as_tuple() for c in palette]
        pil_palette = [v for rgb in flat_palette for v in rgb]
        pil_palette += [0] * (768 - len(pil_palette))
        out.putpalette(pil_palette[:768])

        pixels = out.load()
        for oy in range(out_h):
            for ox in range(out_w):
                block = arr[
                    oy * block_size : (oy + 1) * block_size,
                    ox * block_size : (ox + 1) * block_size,
                    :,
                ]
                rep = aggregate_block_rgb(block, cfg.block_aggregate)
                idx = match_palette_index(rep, palette, cfg)
                pixels[ox, oy] = idx

        return apply_dither(out, palette, cfg)
