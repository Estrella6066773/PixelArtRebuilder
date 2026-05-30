from __future__ import annotations

from pixel_art_rebuilder.glue.facade import AppFacade
from pixel_art_rebuilder.glue.export_workflow import ExportWorkflow
from pixel_art_rebuilder.glue.pick_workflow import PickWorkflow
from pixel_art_rebuilder.glue.restore_workflow import RestoreWorkflow
from pixel_art_rebuilder.modules.capture.screen import ImageLoader, ScreenCapture
from pixel_art_rebuilder.modules.export.aseprite_writer import AsepriteWriter
from pixel_art_rebuilder.modules.export.raster_writer import RasterWriter
from pixel_art_rebuilder.modules.palette.store import PaletteStore
from pixel_art_rebuilder.modules.region.solid_color import SolidColorRestorer
from pixel_art_rebuilder.modules.restore.grid_detect import GridDetector
from pixel_art_rebuilder.modules.restore.quantize import BlockQuantizer
from pixel_art_rebuilder.modules.workspace.store import WorkspaceStore


def create_app_facade() -> AppFacade:
    capture = ScreenCapture()
    palette = PaletteStore()
    workspace = WorkspaceStore.bootstrap_default()
    pick = PickWorkflow(
        capture=capture,
        restorer=SolidColorRestorer(),
        palette=palette,
    )
    restore = RestoreWorkflow(
        grid=GridDetector(),
        quantizer=BlockQuantizer(),
    )
    export = ExportWorkflow(raster=RasterWriter(), aseprite=AsepriteWriter())
    loader = ImageLoader()
    return AppFacade(
        palette=palette,
        pick=pick,
        restore=restore,
        export=export,
        loader=loader,
        workspace=workspace,
    )
