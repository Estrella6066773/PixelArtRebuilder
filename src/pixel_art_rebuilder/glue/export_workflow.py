from __future__ import annotations

from pathlib import Path

from pixel_art_rebuilder.glue.restore_workflow import RestoreResult
from pixel_art_rebuilder.interfaces.export import IAsepriteExporter, IRasterExporter

DEFAULT_EXPORT_SUFFIX = ".aseprite"
ASE_SUFFIXES = frozenset({".ase", ".aseprite"})


class ExportWorkflow:
    def __init__(
        self,
        raster: IRasterExporter,
        aseprite: IAsepriteExporter,
    ) -> None:
        self._raster = raster
        self._aseprite = aseprite

    def export(self, result: RestoreResult, path: Path) -> Path:
        if not path.suffix:
            path = path.with_suffix(DEFAULT_EXPORT_SUFFIX)

        ext = path.suffix.lower()
        if ext in ASE_SUFFIXES:
            name = "restored"
            if result.source.path is not None:
                name = result.source.path.stem
            self._aseprite.export(
                result.indexed,
                result.palette,
                path,
                name=name,
            )
        else:
            self._raster.export(result.image, path)
        return path
