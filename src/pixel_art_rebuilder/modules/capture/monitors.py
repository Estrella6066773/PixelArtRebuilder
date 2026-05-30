from __future__ import annotations

from pixel_art_rebuilder.interfaces.types import ScreenGrab


def find_monitor_index(monitors: list[dict], x: int, y: int) -> int:
    """查找包含 (x, y) 的 mss 显示器索引（1 起；0 为全部）。"""
    for index in range(1, len(monitors)):
        mon = monitors[index]
        left = int(mon["left"])
        top = int(mon["top"])
        right = left + int(mon["width"])
        bottom = top + int(mon["height"])
        if left <= x < right and top <= y < bottom:
            return index
    return 1 if len(monitors) > 1 else 0
