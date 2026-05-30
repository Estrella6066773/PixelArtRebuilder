from __future__ import annotations

import numpy as np
from PIL import Image

from pixel_art_rebuilder.modules.restore.grid_detect import GridDetector


def _make_upscaled_sprite(
    canvas_w: int,
    canvas_h: int,
    scale: int,
    *,
    offset_x: int = 0,
    offset_y: int = 0,
    seed: int = 0,
) -> Image.Image:
    rng = np.random.default_rng(seed)
    logical = rng.integers(0, 6, (canvas_h, canvas_w, 3), dtype=np.uint8) * 40
    upscaled = np.repeat(np.repeat(logical, scale, axis=0), scale, axis=1)
    noise = rng.integers(-8, 9, upscaled.shape, dtype=np.int16)
    upscaled = np.clip(upscaled.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    if offset_x or offset_y:
        padded = np.zeros(
            (upscaled.shape[0] + offset_y, upscaled.shape[1] + offset_x, 3),
            dtype=np.uint8,
        )
        padded[offset_y:, offset_x:] = upscaled
        upscaled = padded
    return Image.fromarray(upscaled, mode="RGB")


def test_boundary_alignment_peaks_at_true_scale():
    detector = GridDetector()
    image = _make_upscaled_sprite(32, 32, 12, seed=3)
    arr = np.asarray(image.convert("RGB"))
    height, width = arr.shape[:2]
    vote_x, vote_y = detector._build_boundary_votes(arr)
    intervals = detector._interval_weights(arr)

    scores = {
        block_size: detector._grid_align_score(
            width, height, vote_x, vote_y, block_size, 0, 0, intervals
        )
        for block_size in range(4, 25)
    }
    assert scores[12] == max(scores.values())


def test_detects_common_upscale_factors_in_scan_range():
    detector = GridDetector()
    cases = [
        (16, 16, 8),
        (32, 32, 10),
        (48, 64, 12),
        (64, 48, 16),
        (20, 30, 6),
    ]
    for canvas_w, canvas_h, scale in cases:
        image = _make_upscaled_sprite(canvas_w, canvas_h, scale)
        detection = detector.detect(image)
        assert detection.block_size == scale, (
            f"{canvas_w}x{canvas_h}@{scale} got block {detection.block_size}"
        )
        assert detection.canvas_size == (canvas_w, canvas_h)


def test_block_size_hint_finds_offset_by_boundary():
    detector = GridDetector()
    image = _make_upscaled_sprite(24, 24, 6, offset_x=2, offset_y=4, seed=2)
    detection = detector.detect(image, block_size_hint=6)
    assert detection.block_size == 6
    assert detection.canvas_size == (24, 24)
    assert detection.offset_x == 2
    assert detection.offset_y == 4
