from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

from pixel_art_rebuilder.interfaces.algorithm import (
    BlockAggregateMode,
    ColorMatchMode,
    GridDetectMode,
    RestoreSettings,
)
from pixel_art_rebuilder.interfaces.types import RGB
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


def test_workspace_save_and_load(tmp_path: Path):
    root = tmp_path / "ws"
    store = WorkspaceStore(root)
    store.update_state(
        settings=RestoreSettings(block_aggregate=BlockAggregateMode.MEDIAN),
        block_size=12,
        palette=[RGB(1, 2, 3), RGB(4, 5, 6)],
    )
    store.save()

    reloaded = WorkspaceStore(root)
    reloaded.load()
    assert reloaded.data.block_size == 12
    assert len(reloaded.palette_colors()) == 2
    assert reloaded.restore_settings().block_aggregate == BlockAggregateMode.MEDIAN


def test_workspace_import_image(tmp_path: Path, monkeypatch):
    root = tmp_path / "ws"
    store = WorkspaceStore(root)
    store.ensure_layout()

    src_file = tmp_path / "sample.png"
    arr = np.zeros((4, 4, 3), dtype=np.uint8)
    arr[:, :] = (255, 0, 0)
    Image.fromarray(arr, mode="RGB").save(src_file)

    from pixel_art_rebuilder.modules.capture.screen import ImageLoader

    loader = ImageLoader()
    from pixel_art_rebuilder.interfaces.types import SourceInput

    source = SourceInput(image=loader.load(src_file), path=src_file)
    entry = store.import_source(source)
    store.save()

    assert entry.id.startswith("img_")
    assert (store.images_dir() / entry.filename).is_file()
    assert store.active_image_path() is not None

    app_cfg = tmp_path / "app.json"
    monkeypatch.setattr(
        "pixel_art_rebuilder.modules.workspace.store.app_config_path",
        lambda: app_cfg,
    )
    store._write_app_config()
    data = json.loads(app_cfg.read_text(encoding="utf-8"))
    assert Path(data["workspace_path"]) == root.resolve()
