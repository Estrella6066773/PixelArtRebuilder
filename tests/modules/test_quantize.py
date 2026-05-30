from __future__ import annotations

import numpy as np
from PIL import Image

from pixel_art_rebuilder.interfaces.types import RGB
from pixel_art_rebuilder.modules.restore.quantize import BlockQuantizer, nearest_palette_index


def test_nearest_palette_index():
    palette = [RGB(0, 0, 0), RGB(255, 255, 255)]
    assert nearest_palette_index((10, 10, 10), palette) == 0
    assert nearest_palette_index((250, 250, 250), palette) == 1


def test_block_quantizer_downscales():
    palette = [RGB(255, 0, 0), RGB(0, 0, 255)]
    arr = np.zeros((8, 8, 3), dtype=np.uint8)
    arr[:4, :4] = (255, 0, 0)
    arr[4:, 4:] = (0, 0, 255)
    image = Image.fromarray(arr, mode="RGB")

    out = BlockQuantizer().quantize(image, palette, block_size=4)
    assert out.size == (2, 2)
    data = list(out.getdata())
    assert data[0] == 0
    assert data[-1] == 1


def test_block_quantizer_rgb_matches_palette():
    palette = [RGB(255, 0, 0), RGB(0, 255, 0), RGB(0, 0, 255)]
    arr = np.zeros((8, 8, 3), dtype=np.uint8)
    arr[:4, :4] = (255, 0, 0)
    arr[4:, 4:] = (0, 0, 255)
    image = Image.fromarray(arr, mode="RGB")

    out = BlockQuantizer().quantize(image, palette, block_size=4)
    rgb = out.convert("RGB")
    allowed = {c.as_tuple() for c in palette}
    assert set(rgb.get_flattened_data()) <= allowed
    assert (255, 0, 0) in rgb.get_flattened_data()
    assert (0, 0, 255) in rgb.get_flattened_data()
