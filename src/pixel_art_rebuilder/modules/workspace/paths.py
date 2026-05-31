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


def workspace_dir() -> Path:
    """唯一工作区目录（设置、色卡、当前图片）。"""
    return app_data_dir() / "workspace"


WORKSPACE_MANIFEST = "workspace.json"
CURRENT_IMAGE_NAME = "current.png"
IMAGES_DIR = "images"


@dataclass
class WorkspaceData:
    version: int = 2
    settings: dict = field(default_factory=dict)
    block_size: int = 0
    palette: list[dict] = field(default_factory=list)
    image_filename: str | None = None
    image_label: str = ""
    image_original_path: str | None = None

    def to_dict(self) -> dict:
        return {
            "version": self.version,
            "settings": self.settings,
            "block_size": self.block_size,
            "palette": self.palette,
            "image_filename": self.image_filename,
            "image_label": self.image_label,
            "image_original_path": self.image_original_path,
        }

    @staticmethod
    def from_dict(data: dict) -> WorkspaceData:
        version = int(data.get("version", 1))
        if version < 2:
            return _migrate_v1(data)
        return WorkspaceData(
            version=2,
            settings=dict(data.get("settings", {})),
            block_size=int(data.get("block_size", 0)),
            palette=list(data.get("palette", [])),
            image_filename=data.get("image_filename"),
            image_label=str(data.get("image_label", "")),
            image_original_path=data.get("image_original_path"),
        )


def _migrate_v1(data: dict) -> WorkspaceData:
    image_filename = None
    image_label = ""
    image_original_path = None
    active_id = data.get("active_image_id")
    for item in data.get("images", []):
        if item.get("id") == active_id:
            image_filename = item.get("filename")
            image_label = str(item.get("label", ""))
            image_original_path = item.get("original_path")
            break
    return WorkspaceData(
        version=2,
        settings=dict(data.get("settings", {})),
        block_size=int(data.get("block_size", 0)),
        palette=list(data.get("palette", [])),
        image_filename=image_filename,
        image_label=image_label,
        image_original_path=image_original_path,
    )


def sanitize_filename(name: str) -> str:
    stem = Path(name).name
    stem = re.sub(r'[<>:"/\\|?*]', "_", stem)
    return stem or "image.png"
