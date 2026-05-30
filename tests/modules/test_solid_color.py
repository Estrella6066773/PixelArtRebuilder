from __future__ import annotations

import numpy as np
from PIL import Image

from pixel_art_rebuilder.interfaces.types import RGB
from pixel_art_rebuilder.modules.region.solid_color import SolidColorRestorer


def test_restore_solid_color_on_noisy_block():
    base = np.full((20, 20, 3), (120, 80, 200), dtype=np.uint8)
    noise = np.random.default_rng(0).integers(-12, 13, size=base.shape, dtype=np.int16)
    arr = np.clip(base.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    region = Image.fromarray(arr, mode="RGB")

    color = SolidColorRestorer().restore_solid_color(region)
    assert color.distance_sq(RGB(120, 80, 200)) < 30 * 30
