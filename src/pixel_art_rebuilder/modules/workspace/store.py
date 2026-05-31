from __future__ import annotations

import json
import shutil
from pathlib import Path

from pixel_art_rebuilder.interfaces.algorithm import RestoreSettings
from pixel_art_rebuilder.interfaces.types import RGB, SourceInput
from pixel_art_rebuilder.modules.workspace.paths import (
    CURRENT_IMAGE_NAME,
    IMAGES_DIR,
    WORKSPACE_MANIFEST,
    WorkspaceData,
    app_data_dir,
    workspace_dir,
)


class WorkspaceStore:
    """唯一工作区：保存当前图片、色卡与算法设置。"""

    def __init__(self) -> None:
        self._root = workspace_dir()
        self._data = WorkspaceData()

    @property
    def root(self) -> Path:
        return self._root

    @property
    def data(self) -> WorkspaceData:
        return self._data

    def images_dir(self) -> Path:
        return self._root / IMAGES_DIR

    def manifest_path(self) -> Path:
        return self._root / WORKSPACE_MANIFEST

    def ensure_layout(self) -> None:
        app_data_dir().mkdir(parents=True, exist_ok=True)
        self._root.mkdir(parents=True, exist_ok=True)
        self.images_dir().mkdir(parents=True, exist_ok=True)

    def load(self) -> None:
        manifest = self.manifest_path()
        if manifest.is_file():
            raw = json.loads(manifest.read_text(encoding="utf-8"))
            self._data = WorkspaceData.from_dict(raw)
        else:
            self._data = WorkspaceData()

    def save(self) -> None:
        self.ensure_layout()
        self.manifest_path().write_text(
            json.dumps(self._data.to_dict(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def update_state(
        self,
        *,
        settings: RestoreSettings | None = None,
        block_size: int | None = None,
        palette: list[RGB] | None = None,
    ) -> None:
        if settings is not None:
            self._data.settings = settings.to_dict()
        if block_size is not None:
            self._data.block_size = block_size
        if palette is not None:
            self._data.palette = [{"r": c.r, "g": c.g, "b": c.b} for c in palette]

    def palette_colors(self) -> list[RGB]:
        return [
            RGB(int(item["r"]), int(item["g"]), int(item["b"]))
            for item in self._data.palette
        ]

    def restore_settings(self) -> RestoreSettings:
        if self._data.settings:
            return RestoreSettings.from_dict(self._data.settings)
        return RestoreSettings()

    def current_image_path(self) -> Path | None:
        filename = self._data.image_filename
        if not filename:
            return None
        path = self.images_dir() / filename
        return path if path.is_file() else None

    def set_source_image(self, source: SourceInput) -> None:
        """替换工作区中的唯一当前图片并立即落盘。"""
        self.ensure_layout()
        dest = self.images_dir() / CURRENT_IMAGE_NAME

        for old in self.images_dir().glob("*"):
            if old.is_file() and old.name != CURRENT_IMAGE_NAME:
                old.unlink()

        src_path = source.path
        if src_path is not None and src_path.is_file() and src_path.resolve() != dest.resolve():
            shutil.copy2(src_path, dest)
        else:
            source.image.save(dest, format="PNG")

        self._data.image_filename = CURRENT_IMAGE_NAME
        self._data.image_label = source.display_label
        self._data.image_original_path = str(src_path) if src_path else None
        self.save()

    def clear_source_image(self) -> None:
        self._data.image_filename = None
        self._data.image_label = ""
        self._data.image_original_path = None
        if self.images_dir().is_dir():
            for old in self.images_dir().glob("*"):
                if old.is_file():
                    old.unlink()

    @staticmethod
    def open_singleton() -> WorkspaceStore:
        store = WorkspaceStore()
        store.load()
        return store
