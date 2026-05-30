from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class GridDetectMode(str, Enum):
    BOUNDARY_ALIGN = "boundary_align"
    VARIANCE_RATIO = "variance_ratio"
    INTERVAL_PEAK = "interval_peak"


class BlockAggregateMode(str, Enum):
    MEAN = "mean"
    MEDIAN = "median"
    MODE = "mode"
    CENTER = "center"
    NEAREST_TOPLEFT = "nearest_topleft"
    WEIGHTED_MEAN = "weighted_mean"
    DOMINANT = "dominant"


class ColorMatchMode(str, Enum):
    RGB = "rgb"
    LINEAR_RGB = "linear_rgb"
    LAB = "lab"
    OKLAB = "oklab"
    HSL_WEIGHTED = "hsl_weighted"
    HSV_WEIGHTED = "hsv_weighted"
    HUE_ONLY = "hue_only"
    HUE_LIGHTNESS = "hue_lightness"
    HUE_SATURATION = "hue_saturation"
    SATURATION_LIGHTNESS = "saturation_lightness"
    HUE_BUCKET = "hue_bucket"
    GRAYSCALE_FIRST = "grayscale_first"


class DitherMode(str, Enum):
    NONE = "none"
    FLOYD_STEINBERG = "floyd_steinberg"
    BAYER_4X4 = "bayer_4x4"


@dataclass(frozen=True, slots=True)
class RestoreSettings:
    grid_detect: GridDetectMode = GridDetectMode.BOUNDARY_ALIGN
    block_aggregate: BlockAggregateMode = BlockAggregateMode.MEAN
    color_match: ColorMatchMode = ColorMatchMode.RGB
    dither: DitherMode = DitherMode.NONE
    hue_buckets: int = 12
    hsl_h_weight: float = 2.0
    hsl_s_weight: float = 1.0
    hsl_l_weight: float = 1.0
    hsv_h_weight: float = 2.0
    hsv_s_weight: float = 1.0
    hsv_v_weight: float = 1.0
    gray_sat_threshold: float = 0.08

    def label_grid_detect(self) -> str:
        return _GRID_LABELS[self.grid_detect]

    def label_block_aggregate(self) -> str:
        return _BLOCK_LABELS[self.block_aggregate]

    def label_color_match(self) -> str:
        return _MATCH_LABELS[self.color_match]

    def label_dither(self) -> str:
        return _DITHER_LABELS[self.dither]

    def to_dict(self) -> dict:
        return {
            "grid_detect": self.grid_detect.value,
            "block_aggregate": self.block_aggregate.value,
            "color_match": self.color_match.value,
            "dither": self.dither.value,
            "hue_buckets": self.hue_buckets,
            "hsl_h_weight": self.hsl_h_weight,
            "hsl_s_weight": self.hsl_s_weight,
            "hsl_l_weight": self.hsl_l_weight,
            "hsv_h_weight": self.hsv_h_weight,
            "hsv_s_weight": self.hsv_s_weight,
            "hsv_v_weight": self.hsv_v_weight,
            "gray_sat_threshold": self.gray_sat_threshold,
        }

    @staticmethod
    def from_dict(data: dict) -> RestoreSettings:
        def enum_value(enum_cls, key: str, default):
            raw = data.get(key, default.value if hasattr(default, "value") else default)
            if isinstance(raw, enum_cls):
                return raw
            return enum_cls(raw)

        return RestoreSettings(
            grid_detect=enum_value(GridDetectMode, "grid_detect", GridDetectMode.BOUNDARY_ALIGN),
            block_aggregate=enum_value(
                BlockAggregateMode, "block_aggregate", BlockAggregateMode.MEAN
            ),
            color_match=enum_value(ColorMatchMode, "color_match", ColorMatchMode.RGB),
            dither=enum_value(DitherMode, "dither", DitherMode.NONE),
            hue_buckets=int(data.get("hue_buckets", 12)),
            hsl_h_weight=float(data.get("hsl_h_weight", 2.0)),
            hsl_s_weight=float(data.get("hsl_s_weight", 1.0)),
            hsl_l_weight=float(data.get("hsl_l_weight", 1.0)),
            hsv_h_weight=float(data.get("hsv_h_weight", 2.0)),
            hsv_s_weight=float(data.get("hsv_s_weight", 1.0)),
            hsv_v_weight=float(data.get("hsv_v_weight", 1.0)),
            gray_sat_threshold=float(data.get("gray_sat_threshold", 0.08)),
        )


_GRID_LABELS = {
    GridDetectMode.BOUNDARY_ALIGN: "边界对齐（默认）",
    GridDetectMode.VARIANCE_RATIO: "块内外方差比",
    GridDetectMode.INTERVAL_PEAK: "边界间距峰值",
}

_BLOCK_LABELS = {
    BlockAggregateMode.MEAN: "算术平均",
    BlockAggregateMode.MEDIAN: "中位数",
    BlockAggregateMode.MODE: "众数（最多颜色）",
    BlockAggregateMode.CENTER: "中心像素",
    BlockAggregateMode.NEAREST_TOPLEFT: "左上最近邻采样",
    BlockAggregateMode.WEIGHTED_MEAN: "中心加权平均",
    BlockAggregateMode.DOMINANT: "主色簇（k=2 最大簇）",
}

_MATCH_LABELS = {
    ColorMatchMode.RGB: "RGB 欧氏距离",
    ColorMatchMode.LINEAR_RGB: "线性 RGB 距离",
    ColorMatchMode.LAB: "CIE LAB（ΔE）",
    ColorMatchMode.OKLAB: "OKLab 感知距离",
    ColorMatchMode.HSL_WEIGHTED: "HSL 加权混合",
    ColorMatchMode.HSV_WEIGHTED: "HSV 加权混合",
    ColorMatchMode.HUE_ONLY: "仅色相",
    ColorMatchMode.HUE_LIGHTNESS: "色相 + 明度",
    ColorMatchMode.HUE_SATURATION: "色相 + 饱和度",
    ColorMatchMode.SATURATION_LIGHTNESS: "饱和度 + 明度",
    ColorMatchMode.HUE_BUCKET: "色相分桶 + 明度",
    ColorMatchMode.GRAYSCALE_FIRST: "灰度优先（低饱和比明度）",
}

_DITHER_LABELS = {
    DitherMode.NONE: "无",
    DitherMode.FLOYD_STEINBERG: "Floyd-Steinberg",
    DitherMode.BAYER_4X4: "Bayer 4×4 有序抖动",
}
