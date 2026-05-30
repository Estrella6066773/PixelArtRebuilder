from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path


def app_data_dir() -> Path:
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home()))
        return base / "PixelArtRebuilder"
    return Path.home() / ".pixel-art-rebuilder"


def app_config_path() -> Path:
    return app_data_dir() / "app.json"


def default_workspace_dir() -> Path:
    return app_data_dir() / "default-workspace"


WORKSPACE_MANIFEST = "workspace.json"
IMAGES_DIR = "images"


@dataclass
class WorkspaceImageEntry:
    id: str
    filename: str
    label: str
    original_path: str | None = None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "filename": self.filename,
            "label": self.label,
            "original_path": self.original_path,
        }

    @staticmethod
    def from_dict(data: dict) -> WorkspaceImageEntry:
        return WorkspaceImageEntry(
            id=str(data["id"]),
            filename=str(data["filename"]),
            label=str(data.get("label", data["filename"])),
            original_path=data.get("original_path"),
        )


@dataclass
class WorkspaceData:
    version: int = 1
    name: str = "默认工作区"
    settings: dict = field(default_factory=dict)
    block_size: int = 0
    palette: list[dict] = field(default_factory=list)
    images: list[WorkspaceImageEntry] = field(default_factory=list)
    active_image_id: str | None = None

    def to_dict(self) -> dict:
        return {
            "version": self.version,
            "name": self.name,
            "settings": self.settings,
            "block_size": self.block_size,
            "palette": self.palette,
            "images": [img.to_dict() for img in self.images],
            "active_image_id": self.active_image_id,
        }

    @staticmethod
    def from_dict(data: dict) -> WorkspaceData:
        return WorkspaceData(
            version=int(data.get("version", 1)),
            name=str(data.get("name", "工作区")),
            settings=dict(data.get("settings", {})),
            block_size=int(data.get("block_size", 0)),
            palette=list(data.get("palette", [])),
            images=[WorkspaceImageEntry.from_dict(item) for item in data.get("images", [])],
            active_image_id=data.get("active_image_id"),
        )


def sanitize_filename(name: str) -> str:
    stem = Path(name).name
    stem = re.sub(r'[<>:"/\\|?*]', "_", stem)
    return stem or "image.png"
