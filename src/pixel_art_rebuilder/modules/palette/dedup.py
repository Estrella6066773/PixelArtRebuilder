from __future__ import annotations

from pixel_art_rebuilder.interfaces.types import RGB

DEFAULT_MERGE_DISTANCE_SQ = 36


def is_near_duplicate(a: RGB, b: RGB, threshold_sq: int = DEFAULT_MERGE_DISTANCE_SQ) -> bool:
    return a.distance_sq(b) <= threshold_sq


def merge_if_unique(colors: list[RGB], color: RGB, threshold_sq: int = DEFAULT_MERGE_DISTANCE_SQ) -> bool:
    for existing in colors:
        if is_near_duplicate(existing, color, threshold_sq):
            return False
    colors.append(color)
    return True
