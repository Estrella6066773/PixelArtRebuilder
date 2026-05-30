from __future__ import annotations

import numpy as np
from PIL import Image

from pixel_art_rebuilder.interfaces.types import RGB


class SolidColorRestorer:
    """将压缩杂色区域还原为代表纯色（粗量化众数）。"""

    def __init__(self, quant_bits: int = 4) -> None:
        self._shift = quant_bits

    def restore_solid_color(self, region: Image.Image) -> RGB:
        arr = np.asarray(region.convert("RGB"), dtype=np.uint8)
        if arr.size == 0:
            return RGB(0, 0, 0)

        flat = arr.reshape(-1, 3)
        q = flat >> self._shift
        packed = (q[:, 0].astype(np.uint32) << 16) | (q[:, 1].astype(np.uint32) << 8) | q[:, 2]
        bucket, counts = np.unique(packed, return_counts=True)
        dominant = int(bucket[int(counts.argmax())])
        r = ((dominant >> 16) & 0xFF) << self._shift
        g = ((dominant >> 8) & 0xFF) << self._shift
        b = (dominant & 0xFF) << self._shift

        mask = packed == dominant
        subset = flat[mask]
        if len(subset) == 0:
            return RGB(r, g, b)
        med = np.median(subset, axis=0).astype(int)
        return RGB(int(med[0]), int(med[1]), int(med[2]))
