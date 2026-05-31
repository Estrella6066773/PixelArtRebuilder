from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from pixel_art_rebuilder.interfaces.algorithm import (
    BlockAggregateMode,
    ColorMatchMode,
    GridDetectMode,
    RestoreSettings,
)
from pixel_art_rebuilder.interfaces.types import RGB, SourceInput
from pixel_art_rebuilder.modules.workspace.paths import CURRENT_IMAGE_NAME, WorkspaceData
from pixel_art_rebuilder.modules.workspace.store import WorkspaceStore


def test_restore_settings_roundtrip():
    settings = RestoreSettings(
        grid_detect=GridDetectMode.VARIANCE_RATIO,
        block_aggregate=BlockAggregateMode.MODE,
        color_match=ColorMatchMode.OKLAB,
    )
    restored = RestoreSettings.from_dict(settings.to_dict())
    assert restored.grid_detect == settings.grid_detect
    assert restored.color_match == settings.color_match


def test_workspace_save_and_load(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(
        "pixel_art_rebuilder.modules.workspace.store.workspace_dir",
        lambda: tmp_path,
    )
    store = WorkspaceStore()
    store.update_state(
        settings=RestoreSettings(block_aggregate=BlockAggregateMode.MEDIAN),
        block_size=12,
        palette=[RGB(1, 2, 3), RGB(4, 5, 6)],
    )
    store.save()

    reloaded = WorkspaceStore()
    reloaded.load()
    assert reloaded.data.block_size == 12
    assert len(reloaded.palette_colors()) == 2
    assert reloaded.restore_settings().block_aggregate == BlockAggregateMode.MEDIAN


def test_workspace_single_current_image(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(
        "pixel_art_rebuilder.modules.workspace.store.workspace_dir",
        lambda: tmp_path,
    )
    store = WorkspaceStore()

    src_a = tmp_path / "a.png"
    src_b = tmp_path / "b.png"
    Image.fromarray(np.full((2, 2, 3), 255, dtype=np.uint8), mode="RGB").save(src_a)
    Image.fromarray(np.zeros((2, 2, 3), dtype=np.uint8), mode="RGB").save(src_b)

    from pixel_art_rebuilder.modules.capture.screen import ImageLoader

    loader = ImageLoader()
    store.set_source_image(SourceInput(image=loader.load(src_a), path=src_a))
    store.set_source_image(SourceInput(image=loader.load(src_b), path=src_b))

    assert store.current_image_path() == store.images_dir() / CURRENT_IMAGE_NAME
    assert store.data.image_filename == CURRENT_IMAGE_NAME
    assert len(list(store.images_dir().glob("*"))) == 1


def test_workspace_v1_migration():
    data = WorkspaceData.from_dict(
        {
            "version": 1,
            "settings": {},
            "block_size": 8,
            "palette": [],
            "images": [
                {
                    "id": "img_001",
                    "filename": "img_001_test.png",
                    "label": "test",
                    "original_path": "C:/x.png",
                }
            ],
            "active_image_id": "img_001",
        }
    )
    assert data.image_filename == "img_001_test.png"
    assert data.image_label == "test"
