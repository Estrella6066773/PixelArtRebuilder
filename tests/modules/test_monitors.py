from __future__ import annotations

from pixel_art_rebuilder.modules.capture.monitors import find_monitor_index


def test_find_monitor_index_primary():
    monitors = [
        {"left": 0, "top": 0, "width": 3840, "height": 1080},
        {"left": 0, "top": 0, "width": 1920, "height": 1080},
        {"left": 1920, "top": 0, "width": 1920, "height": 1080},
    ]
    assert find_monitor_index(monitors, 100, 500) == 1
    assert find_monitor_index(monitors, 2000, 500) == 2


def test_find_monitor_index_fallback():
    monitors = [
        {"left": 0, "top": 0, "width": 1920, "height": 1080},
        {"left": 0, "top": 0, "width": 1920, "height": 1080},
    ]
    assert find_monitor_index(monitors, -1, -1) == 1
