from __future__ import annotations

import numpy as np

from pixel_art_rebuilder.interfaces.algorithm import BlockAggregateMode
from pixel_art_rebuilder.modules.restore.color_space import block_mean_rgb


def aggregate_block_rgb(block: np.ndarray, mode: BlockAggregateMode) -> tuple[int, int, int]:
    flat = block.reshape(-1, 3)
    if flat.size == 0:
        return 0, 0, 0

    if mode == BlockAggregateMode.MEAN:
        return block_mean_rgb(block)

    if mode == BlockAggregateMode.MEDIAN:
        med = np.median(flat, axis=0)
        return int(med[0]), int(med[1]), int(med[2])

    if mode == BlockAggregateMode.MODE:
        return _mode_rgb(flat)

    if mode == BlockAggregateMode.CENTER:
        cy, cx = block.shape[0] // 2, block.shape[1] // 2
        c = block[cy, cx]
        return int(c[0]), int(c[1]), int(c[2])

    if mode == BlockAggregateMode.NEAREST_TOPLEFT:
        c = block[0, 0]
        return int(c[0]), int(c[1]), int(c[2])

    if mode == BlockAggregateMode.WEIGHTED_MEAN:
        return _weighted_mean_rgb(block)

    if mode == BlockAggregateMode.DOMINANT:
        return _dominant_cluster_rgb(flat)

    return block_mean_rgb(block)


def _mode_rgb(flat: np.ndarray) -> tuple[int, int, int]:
    packed = (
        flat[:, 0].astype(np.uint32) << 16
        | flat[:, 1].astype(np.uint32) << 8
        | flat[:, 2].astype(np.uint32)
    )
    values, counts = np.unique(packed, return_counts=True)
    best = values[int(counts.argmax())]
    return int(best >> 16), int((best >> 8) & 255), int(best & 255)


def _dominant_cluster_rgb(flat: np.ndarray) -> tuple[int, int, int]:
    if flat.shape[0] == 1:
        c = flat[0]
        return int(c[0]), int(c[1]), int(c[2])

    seed_a = flat[0].astype(np.float64)
    diffs = np.sum((flat.astype(np.float64) - seed_a) ** 2, axis=1)
    seed_b = flat[int(diffs.argmax())].astype(np.float64)

    dist_a = np.sum((flat.astype(np.float64) - seed_a) ** 2, axis=1)
    dist_b = np.sum((flat.astype(np.float64) - seed_b) ** 2, axis=1)
    mask_a = dist_a <= dist_b
    cluster_a = flat[mask_a]
    cluster_b = flat[~mask_a]
    chosen = cluster_a if cluster_a.shape[0] >= cluster_b.shape[0] else cluster_b
    mean = chosen.mean(axis=0)
    return int(mean[0]), int(mean[1]), int(mean[2])


def _weighted_mean_rgb(block: np.ndarray) -> tuple[int, int, int]:
    h, w = block.shape[:2]
    cy, cx = (h - 1) / 2.0, (w - 1) / 2.0
    ys = np.arange(h, dtype=np.float64)
    xs = np.arange(w, dtype=np.float64)
    wy = np.maximum(1.0 - np.abs(ys - cy) / max(cy, 1.0), 0.05)
    wx = np.maximum(1.0 - np.abs(xs - cx) / max(cx, 1.0), 0.05)
    weights = np.outer(wy, wx)
    flat = block.reshape(-1, 3).astype(np.float64)
    w_flat = weights.reshape(-1)
    total = w_flat.sum()
    if total <= 0:
        return block_mean_rgb(block)
    mean = (flat * w_flat[:, None]).sum(axis=0) / total
    return int(mean[0]), int(mean[1]), int(mean[2])
