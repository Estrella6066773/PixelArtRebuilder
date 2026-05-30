from __future__ import annotations

from unittest.mock import MagicMock

from pixel_art_rebuilder.interfaces.types import ScreenGrab
from pixel_art_rebuilder.ui.screen_match import _grab_matches_screen


def test_grab_matches_screen_at_125_dpr():
    screen = MagicMock()
    screen.geometry.return_value = MagicMock(x=lambda: 0, y=lambda: 0, width=lambda: 1536, height=lambda: 864)
    screen.devicePixelRatio.return_value = 1.25

    grab = ScreenGrab(image=MagicMock(), origin_x=0, origin_y=0, width=1920, height=1080)
    assert _grab_matches_screen(grab, screen)


def test_grab_rejects_wrong_origin():
    screen = MagicMock()
    screen.geometry.return_value = MagicMock(x=lambda: 1920, y=lambda: 0, width=lambda: 1920, height=lambda: 1080)
    screen.devicePixelRatio.return_value = 1.0

    grab = ScreenGrab(image=MagicMock(), origin_x=0, origin_y=0, width=1920, height=1080)
    assert not _grab_matches_screen(grab, screen)
