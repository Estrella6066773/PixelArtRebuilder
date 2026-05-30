from __future__ import annotations

from pathlib import Path

from pixel_art_rebuilder.glue.export_workflow import ExportWorkflow
from pixel_art_rebuilder.glue.pick_workflow import PickWorkflow
from pixel_art_rebuilder.glue.restore_workflow import RestoreWorkflow
from pixel_art_rebuilder.interfaces.capture import IImageLoader
from pixel_art_rebuilder.interfaces.palette import IPaletteStore
from pixel_art_rebuilder.interfaces.types import SourceInput
from pixel_art_rebuilder.modules.workspace.store import WorkspaceStore


class AppFacade:
    def __init__(
        self,
        palette: IPaletteStore,
        pick: PickWorkflow,
        restore: RestoreWorkflow,
        export: ExportWorkflow,
        loader: IImageLoader,
        workspace: WorkspaceStore,
    ) -> None:
        self.palette = palette
        self.pick = pick
        self.restore = restore
        self.export = export
        self.workspace = workspace
        self._loader = loader

    def load_source(self, path: Path) -> SourceInput:
        image = self._loader.load(path)
        return SourceInput(image=image, path=path)
