from __future__ import annotations

from unittest.mock import MagicMock

import numpy as np
from PIL import Image

from pixel_art_rebuilder.glue.pick_workflow import PickWorkflow
from pixel_art_rebuilder.interfaces.types import RGB, Rect, ScreenGrab


def test_pick_workflow_click_and_region():
    frozen = Image.fromarray(
        np.full((10, 10, 3), (100, 120, 140), dtype=np.uint8),
        mode="RGB",
    )
    grab = ScreenGrab(image=frozen, width=10, height=10)
    capture = MagicMock()
    capture.grab_at_cursor.return_value = grab
    capture.sample_pixel.return_value = RGB(100, 120, 140)
    capture.crop_region.return_value = frozen.crop((0, 0, 4, 4))

    restorer = MagicMock()
    restorer.restore_solid_color.return_value = RGB(100, 120, 140)

    palette = MagicMock()
    palette.add.return_value = True

    wf = PickWorkflow(capture=capture, restorer=restorer, palette=palette)
    wf.on_alt_pressed(0, 0)
    assert wf.is_active

    click = wf.on_click(3, 3)
    assert click.color == RGB(100, 120, 140)
    palette.add.assert_called()

    region = wf.on_region_selected(Rect(0, 0, 4, 4))
    assert region.color == RGB(100, 120, 140)
    restorer.restore_solid_color.assert_called_once()

    wf.on_alt_released()
    assert not wf.is_active
