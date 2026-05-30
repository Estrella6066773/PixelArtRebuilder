from __future__ import annotations

import numpy as np
from PIL import Image

from pixel_art_rebuilder.interfaces.algorithm import (
    BlockAggregateMode,
    ColorMatchMode,
    RestoreSettings,
)
from pixel_art_rebuilder.interfaces.types import RGB
from pixel_art_rebuilder.modules.restore.block_aggregate import aggregate_block_rgb
from pixel_art_rebuilder.modules.restore.color_match import match_palette_index
from pixel_art_rebuilder.modules.restore.color_space import delta_e_lab, rgb_to_hsl


def test_nearest_palette_index():
    palette = [RGB(0, 0, 0), RGB(255, 255, 255)]
    assert match_palette_index((10, 10, 10), palette) == 0
    assert match_palette_index((250, 250, 250), palette) == 1


def test_block_aggregate_mode():
    block = np.full((4, 4, 3), (200, 50, 50), dtype=np.uint8)
    block[0, 0] = (10, 10, 10)
    assert aggregate_block_rgb(block, BlockAggregateMode.MODE) == (200, 50, 50)
    assert aggregate_block_rgb(block, BlockAggregateMode.CENTER) == (200, 50, 50)


def test_color_match_lab():
    palette = [RGB(255, 0, 0), RGB(0, 0, 255)]
    settings = RestoreSettings(color_match=ColorMatchMode.LAB)
    idx = match_palette_index((240, 10, 10), palette, settings)
    assert idx == 0


def test_color_match_hue_bucket():
    palette = [
        RGB(200, 40, 40),
        RGB(40, 40, 200),
        RGB(200, 80, 80),
    ]
    settings = RestoreSettings(color_match=ColorMatchMode.HUE_BUCKET, hue_buckets=12)
    idx = match_palette_index((190, 50, 50), palette, settings)
    assert idx in (0, 2)


def test_hsl_helpers():
    h, s, l = rgb_to_hsl((255, 0, 0))
    assert h < 0.05 or h > 0.95
    assert delta_e_lab((255, 0, 0), (255, 0, 0)) == 0.0


def test_weighted_mean_aggregate():
    block = np.zeros((4, 4, 3), dtype=np.uint8)
    block[:, :] = (100, 100, 100)
    block[1:3, 1:3] = (200, 50, 50)
    rgb = aggregate_block_rgb(block, BlockAggregateMode.WEIGHTED_MEAN)
    assert rgb[0] > 120


def test_grayscale_first_match():
    palette = [RGB(40, 40, 40), RGB(200, 40, 40), RGB(220, 220, 220)]
    settings = RestoreSettings(color_match=ColorMatchMode.GRAYSCALE_FIRST)
    idx = match_palette_index((180, 180, 182), palette, settings)
    assert idx in (0, 2)

