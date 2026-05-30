from __future__ import annotations

from dataclasses import dataclass

from PIL import Image

from pixel_art_rebuilder.interfaces.algorithm import RestoreSettings
from pixel_art_rebuilder.interfaces.restore import IGridDetector, IQuantizer
from pixel_art_rebuilder.interfaces.types import RGB, SourceInput


@dataclass
class RestoreResult:
    source: SourceInput
    block_size: int
    canvas_size: tuple[int, int]
    grid_offset: tuple[int, int]
    output_size: tuple[int, int]
    image: Image.Image
    indexed: Image.Image
    palette: list[RGB]


class RestoreWorkflow:
    def __init__(
        self,
        grid: IGridDetector,
        quantizer: IQuantizer,
    ) -> None:
        self._grid = grid
        self._quantizer = quantizer

    def restore(
        self,
        source: SourceInput,
        palette: list[RGB],
        *,
        block_size_override: int | None = None,
        settings: RestoreSettings | None = None,
    ) -> RestoreResult:
        if not palette:
            raise ValueError("色卡不能为空，请先取色或加载色卡")

        cfg = settings or RestoreSettings()
        image = source.image
        block_override = block_size_override if block_size_override and block_size_override > 0 else None
        detection = self._grid.detect(
            image,
            block_size_hint=block_override,
            mode=cfg.grid_detect,
        )
        quantized = self._quantizer.quantize(
            image,
            palette,
            detection.block_size,
            offset_x=detection.offset_x,
            offset_y=detection.offset_y,
            settings=cfg,
        )
        rgb = quantized.convert("RGB")

        return RestoreResult(
            source=source,
            block_size=detection.block_size,
            canvas_size=detection.canvas_size,
            grid_offset=(detection.offset_x, detection.offset_y),
            output_size=quantized.size,
            image=rgb,
            indexed=quantized,
            palette=list(palette),
        )
