from __future__ import annotations

import numpy as np
from PIL import Image

from pixel_art_rebuilder.glue.export_workflow import ExportWorkflow
from pixel_art_rebuilder.glue.restore_workflow import RestoreResult
from pixel_art_rebuilder.interfaces.types import RGB, SourceInput
from pixel_art_rebuilder.modules.export.aseprite_writer import AsepriteWriter
from pixel_art_rebuilder.modules.export.raster_writer import RasterWriter
from pixel_art_rebuilder.modules.restore.quantize import BlockQuantizer


def _make_result(tmp_path) -> RestoreResult:
    palette = [RGB(255, 0, 0), RGB(0, 0, 255)]
    arr = np.zeros((8, 8, 3), dtype=np.uint8)
    arr[:4, :4] = (255, 0, 0)
    arr[4:, 4:] = (0, 0, 255)
    source = SourceInput(image=Image.fromarray(arr, mode="RGB"), path=tmp_path / "src.png")
    indexed = BlockQuantizer().quantize(source.image, palette, block_size=4)
    rgb = indexed.convert("RGB")
    return RestoreResult(
        source=source,
        block_size=4,
        canvas_size=(2, 2),
        grid_offset=(0, 0),
        output_size=indexed.size,
        image=rgb,
        indexed=indexed,
        palette=palette,
    )


def test_export_defaults_to_aseprite(tmp_path):
    result = _make_result(tmp_path)
    wf = ExportWorkflow(raster=RasterWriter(), aseprite=AsepriteWriter())
    out = wf.export(result, tmp_path / "out")
    assert out.suffix == ".aseprite"
    assert out.read_bytes()[4:6] == b"\xe0\xa5"


def test_export_png(tmp_path):
    result = _make_result(tmp_path)
    wf = ExportWorkflow(raster=RasterWriter(), aseprite=AsepriteWriter())
    out = wf.export(result, tmp_path / "out.png")
    loaded = Image.open(out)
    assert loaded.mode == "RGB"
    assert loaded.size == (2, 2)
