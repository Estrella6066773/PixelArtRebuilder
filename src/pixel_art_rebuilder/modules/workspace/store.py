from __future__ import annotations

import json
import shutil
from pathlib import Path

from pixel_art_rebuilder.interfaces.algorithm import RestoreSettings
from pixel_art_rebuilder.interfaces.types import RGB, SourceInput
from pixel_art_rebuilder.modules.workspace.paths import (
    IMAGES_DIR,
    WORKSPACE_MANIFEST,
    WorkspaceData,
    WorkspaceImageEntry,
    app_config_path,
    app_data_dir,
    default_workspace_dir,
    sanitize_filename,
)


class WorkspaceStore:
    """管理工作区目录：设置、色卡、图片副本与 manifest。"""

    def __init__(self, root: Path | None = None) -> None:
        self._root = root or default_workspace_dir()
        self._data = WorkspaceData(name=self._root.name)
        self._next_image_seq = 1

    @property
    def root(self) -> Path:
        return self._root

    @property
    def data(self) -> WorkspaceData:
        return self._data

    @property
    def name(self) -> str:
        return self._data.name

    def images_dir(self) -> Path:
        return self._root / IMAGES_DIR

    def manifest_path(self) -> Path:
        return self._root / WORKSPACE_MANIFEST

    def ensure_layout(self) -> None:
        self._root.mkdir(parents=True, exist_ok=True)
        self.images_dir().mkdir(parents=True, exist_ok=True)

    def load(self, root: Path | None = None) -> None:
        if root is not None:
            self._root = root
        manifest = self.manifest_path()
        if manifest.is_file():
            raw = json.loads(manifest.read_text(encoding="utf-8"))
            self._data = WorkspaceData.from_dict(raw)
        else:
            self._data = WorkspaceData(name=self._root.name)
        self._sync_image_seq()

    def save(self) -> None:
        self.ensure_layout()
        self.manifest_path().write_text(
            json.dumps(self._data.to_dict(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        self._write_app_config()

    def update_state(
        self,
        *,
        name: str | None = None,
        settings: RestoreSettings | None = None,
        block_size: int | None = None,
        palette: list[RGB] | None = None,
    ) -> None:
        if name is not None:
            self._data.name = name
        if settings is not None:
            self._data.settings = settings.to_dict()
        if block_size is not None:
            self._data.block_size = block_size
        if palette is not None:
            self._data.palette = [{"r": c.r, "g": c.g, "b": c.b} for c in palette]

    def palette_colors(self) -> list[RGB]:
        colors: list[RGB] = []
        for item in self._data.palette:
            colors.append(RGB(int(item["r"]), int(item["g"]), int(item["b"])))
        return colors

    def restore_settings(self) -> RestoreSettings:
        if self._data.settings:
            return RestoreSettings.from_dict(self._data.settings)
        return RestoreSettings()

    def active_image_path(self) -> Path | None:
        entry = self._active_entry()
        if entry is None:
            return None
        path = self.images_dir() / entry.filename
        return path if path.is_file() else None

    def active_source(self, loader) -> SourceInput | None:
        path = self.active_image_path()
        if path is None:
            return None
        image = loader.load(path)
        entry = self._active_entry()
        label = entry.label if entry else path.name
        original = Path(entry.original_path) if entry and entry.original_path else path
        return SourceInput(image=image, path=original, name=label)

    def import_source(self, source: SourceInput) -> WorkspaceImageEntry:
        self.ensure_layout()
        src_path = source.path
        if src_path is not None and self._is_under_workspace(src_path):
            entry = self._entry_for_workspace_path(src_path)
            if entry is not None:
                self._data.active_image_id = entry.id
                return entry

        image_id = self._alloc_image_id()
        base_name = sanitize_filename(source.display_label)
        filename = f"{image_id}_{base_name}"
        if not Path(filename).suffix:
            filename += ".png"

        dest = self.images_dir() / filename
        if src_path is not None and src_path.is_file() and src_path.resolve() != dest.resolve():
            shutil.copy2(src_path, dest)
        else:
            ext = Path(filename).suffix.lower()
            fmt = "PNG" if ext not in {".jpg", ".jpeg", ".webp", ".bmp", ".gif"} else ext[1:].upper()
            if fmt == "JPG":
                fmt = "JPEG"
            source.image.save(dest, format=fmt)

        entry = WorkspaceImageEntry(
            id=image_id,
            filename=filename,
            label=source.display_label,
            original_path=str(src_path) if src_path else None,
        )
        self._data.images.append(entry)
        self._data.active_image_id = entry.id
        return entry

    def clone_to(self, dest_root: Path) -> None:
        if dest_root.resolve() == self._root.resolve():
            self.save()
            return
        if dest_root.exists():
            shutil.rmtree(dest_root)
        shutil.copytree(self._root, dest_root)
        self._root = dest_root
        self._write_app_config()

    def open_at(self, root: Path) -> None:
        self._root = root
        manifest = self.manifest_path()
        if manifest.is_file():
            self.load()
        else:
            self._data = WorkspaceData(name=root.name)
            self.ensure_layout()
            self.save()
        self._write_app_config()

    @staticmethod
    def read_last_workspace_path() -> Path | None:
        path = app_config_path()
        if not path.is_file():
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        raw = data.get("workspace_path")
        if not raw:
            return None
        workspace = Path(raw)
        return workspace if workspace.is_dir() else None

    @staticmethod
    def bootstrap_default() -> WorkspaceStore:
        app_data_dir().mkdir(parents=True, exist_ok=True)
        last = WorkspaceStore.read_last_workspace_path()
        root = last or default_workspace_dir()
        store = WorkspaceStore(root)
        store.load()
        return store

    def _write_app_config(self) -> None:
        app_data_dir().mkdir(parents=True, exist_ok=True)
        payload = {
            "version": 1,
            "workspace_path": str(self._root.resolve()),
        }
        app_config_path().write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def _active_entry(self) -> WorkspaceImageEntry | None:
        if not self._data.active_image_id:
            return None
        for entry in self._data.images:
            if entry.id == self._data.active_image_id:
                return entry
        return None

    def _alloc_image_id(self) -> str:
        image_id = f"img_{self._next_image_seq:03d}"
        self._next_image_seq += 1
        return image_id

    def _sync_image_seq(self) -> None:
        max_seq = 0
        for entry in self._data.images:
            if entry.id.startswith("img_"):
                try:
                    max_seq = max(max_seq, int(entry.id[4:]))
                except ValueError:
                    continue
        self._next_image_seq = max_seq + 1

    def _is_under_workspace(self, path: Path) -> bool:
        try:
            path.resolve().relative_to(self.images_dir().resolve())
            return True
        except ValueError:
            return False

    def _entry_for_workspace_path(self, path: Path) -> WorkspaceImageEntry | None:
        try:
            rel = path.resolve().relative_to(self.images_dir().resolve())
        except ValueError:
            return None
        name = rel.name
        for entry in self._data.images:
            if entry.filename == name:
                return entry
        return None
