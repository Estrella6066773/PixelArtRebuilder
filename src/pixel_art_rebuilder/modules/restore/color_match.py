from __future__ import annotations

from pixel_art_rebuilder.interfaces.algorithm import ColorMatchMode, RestoreSettings
from pixel_art_rebuilder.interfaces.types import RGB
from pixel_art_rebuilder.modules.restore.color_space import (
    delta_e_lab,
    delta_oklab,
    hue_distance,
    linear_rgb_distance_sq,
    rgb_to_hsl,
    rgb_to_hsv,
)


def match_palette_index(
    rgb: tuple[int, int, int],
    palette: list[RGB],
    settings: RestoreSettings | None = None,
) -> int:
    if not palette:
        return 0
    mode = settings.color_match if settings else ColorMatchMode.RGB

    if mode == ColorMatchMode.RGB:
        return _nearest_by_rgb(rgb, palette)
    if mode == ColorMatchMode.LINEAR_RGB:
        return _nearest_by_metric(rgb, palette, linear_rgb_distance_sq)
    if mode == ColorMatchMode.LAB:
        return _nearest_by_metric(rgb, palette, delta_e_lab)
    if mode == ColorMatchMode.OKLAB:
        return _nearest_by_metric(rgb, palette, delta_oklab)
    if mode == ColorMatchMode.HSL_WEIGHTED:
        return _match_hsl_weighted(rgb, palette, settings)
    if mode == ColorMatchMode.HSV_WEIGHTED:
        return _match_hsv_weighted(rgb, palette, settings)
    if mode == ColorMatchMode.HUE_ONLY:
        return _match_hue_only(rgb, palette)
    if mode == ColorMatchMode.HUE_LIGHTNESS:
        return _match_hue_lightness(rgb, palette)
    if mode == ColorMatchMode.HUE_SATURATION:
        return _match_hue_saturation(rgb, palette)
    if mode == ColorMatchMode.SATURATION_LIGHTNESS:
        return _match_saturation_lightness(rgb, palette)
    if mode == ColorMatchMode.HUE_BUCKET:
        return _match_hue_bucket(rgb, palette, settings.hue_buckets if settings else 12)
    if mode == ColorMatchMode.GRAYSCALE_FIRST:
        return _match_grayscale_first(rgb, palette, settings)

    return _nearest_by_rgb(rgb, palette)


def nearest_palette_index(rgb: tuple[int, int, int], palette: list[RGB]) -> int:
    return match_palette_index(rgb, palette, None)


def _nearest_by_rgb(rgb: tuple[int, int, int], palette: list[RGB]) -> int:
    r, g, b = rgb
    best_i = 0
    best_d = 1 << 30
    for i, c in enumerate(palette):
        d = (r - c.r) ** 2 + (g - c.g) ** 2 + (b - c.b) ** 2
        if d < best_d:
            best_d = d
            best_i = i
    return best_i


def _nearest_by_metric(
    rgb: tuple[int, int, int],
    palette: list[RGB],
    metric,
) -> int:
    best_i = 0
    best_d = float("inf")
    for i, c in enumerate(palette):
        d = metric(rgb, c.as_tuple())
        if d < best_d:
            best_d = d
            best_i = i
    return best_i


def _match_hsl_weighted(
    rgb: tuple[int, int, int],
    palette: list[RGB],
    settings: RestoreSettings | None,
) -> int:
    wh = settings.hsl_h_weight if settings else 2.0
    ws = settings.hsl_s_weight if settings else 1.0
    wl = settings.hsl_l_weight if settings else 1.0
    h0, s0, l0 = rgb_to_hsl(rgb)
    best_i = 0
    best_d = float("inf")
    for i, c in enumerate(palette):
        h1, s1, l1 = rgb_to_hsl(c.as_tuple())
        d = wh * hue_distance(h0, h1) + ws * abs(s0 - s1) + wl * abs(l0 - l1)
        if d < best_d:
            best_d = d
            best_i = i
    return best_i


def _match_hsv_weighted(
    rgb: tuple[int, int, int],
    palette: list[RGB],
    settings: RestoreSettings | None,
) -> int:
    wh = settings.hsv_h_weight if settings else 2.0
    ws = settings.hsv_s_weight if settings else 1.0
    wv = settings.hsv_v_weight if settings else 1.0
    h0, s0, v0 = rgb_to_hsv(rgb)
    best_i = 0
    best_d = float("inf")
    for i, c in enumerate(palette):
        h1, s1, v1 = rgb_to_hsv(c.as_tuple())
        d = wh * hue_distance(h0, h1) + ws * abs(s0 - s1) + wv * abs(v0 - v1)
        if d < best_d:
            best_d = d
            best_i = i
    return best_i


def _match_hue_saturation(rgb: tuple[int, int, int], palette: list[RGB]) -> int:
    h0, s0, _ = rgb_to_hsl(rgb)
    best_i = 0
    best_d = float("inf")
    for i, c in enumerate(palette):
        h1, s1, _ = rgb_to_hsl(c.as_tuple())
        d = 2.0 * hue_distance(h0, h1) + abs(s0 - s1)
        if d < best_d:
            best_d = d
            best_i = i
    return best_i


def _match_saturation_lightness(rgb: tuple[int, int, int], palette: list[RGB]) -> int:
    _, s0, l0 = rgb_to_hsl(rgb)
    best_i = 0
    best_d = float("inf")
    for i, c in enumerate(palette):
        _, s1, l1 = rgb_to_hsl(c.as_tuple())
        d = abs(s0 - s1) + abs(l0 - l1)
        if d < best_d:
            best_d = d
            best_i = i
    return best_i


def _match_grayscale_first(
    rgb: tuple[int, int, int],
    palette: list[RGB],
    settings: RestoreSettings | None,
) -> int:
    threshold = settings.gray_sat_threshold if settings else 0.08
    _, s0, l0 = rgb_to_hsl(rgb)
    if s0 < threshold:
        gray_indices = [
            i for i, c in enumerate(palette) if rgb_to_hsl(c.as_tuple())[1] < threshold
        ]
        if gray_indices:
            best_i = gray_indices[0]
            best_d = float("inf")
            for i in gray_indices:
                _, _, l1 = rgb_to_hsl(palette[i].as_tuple())
                d = abs(l0 - l1)
                if d < best_d:
                    best_d = d
                    best_i = i
            return best_i
    return _nearest_by_metric(rgb, palette, delta_e_lab)


def _match_hue_only(rgb: tuple[int, int, int], palette: list[RGB]) -> int:
    h0, s0, _ = rgb_to_hsl(rgb)
    best_i = 0
    best_d = float("inf")
    for i, c in enumerate(palette):
        h1, s1, _ = rgb_to_hsl(c.as_tuple())
        d = hue_distance(h0, h1) + 0.15 * abs(s0 - s1)
        if d < best_d:
            best_d = d
            best_i = i
    return best_i


def _match_hue_lightness(rgb: tuple[int, int, int], palette: list[RGB]) -> int:
    h0, _, l0 = rgb_to_hsl(rgb)
    best_i = 0
    best_d = float("inf")
    for i, c in enumerate(palette):
        h1, _, l1 = rgb_to_hsl(c.as_tuple())
        d = 2.0 * hue_distance(h0, h1) + abs(l0 - l1)
        if d < best_d:
            best_d = d
            best_i = i
    return best_i


def _match_hue_bucket(rgb: tuple[int, int, int], palette: list[RGB], buckets: int) -> int:
    buckets = max(1, buckets)
    h0, _, l0 = rgb_to_hsl(rgb)
    src_bucket = int(h0 * buckets) % buckets

    bucket_map: dict[int, list[int]] = {}
    for i, c in enumerate(palette):
        h, s, _ = rgb_to_hsl(c.as_tuple())
        if s < 0.08:
            bucket_map.setdefault(-1, []).append(i)
            continue
        b = int(h * buckets) % buckets
        bucket_map.setdefault(b, []).append(i)

    candidates = bucket_map.get(src_bucket, [])
    if not candidates and src_bucket in bucket_map:
        candidates = bucket_map[src_bucket]
    if not candidates:
        for delta in (1, -1, 2, -2):
            candidates = bucket_map.get((src_bucket + delta) % buckets, [])
            if candidates:
                break
    if not candidates:
        candidates = bucket_map.get(-1, list(range(len(palette))))

    best_i = candidates[0]
    best_d = float("inf")
    for i in candidates:
        _, _, l1 = rgb_to_hsl(palette[i].as_tuple())
        d = abs(l0 - l1)
        if d < best_d:
            best_d = d
            best_i = i
    return best_i
