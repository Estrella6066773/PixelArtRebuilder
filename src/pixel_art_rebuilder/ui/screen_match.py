from __future__ import annotations

from dataclasses import dataclass

from PyQt6.QtCore import QPoint
from PyQt6.QtGui import QCursor, QGuiApplication, QScreen

from pixel_art_rebuilder.interfaces.types import ScreenGrab
from pixel_art_rebuilder.ui.cursor_pos import get_physical_cursor_pos


@dataclass(frozen=True, slots=True)
class PickTarget:
    """Alt 按下时的取色目标：物理光标位置 + 对应 Qt 显示器。"""

    cursor_phys_x: int
    cursor_phys_y: int
    screen: QScreen


def resolve_pick_target() -> PickTarget:
    phys_x, phys_y = get_physical_cursor_pos()
    cursor = QCursor.pos()
    screen = QGuiApplication.screenAt(cursor) or QGuiApplication.primaryScreen()
    if screen is None:
        raise RuntimeError("无法确定鼠标所在显示器")
    return PickTarget(phys_x, phys_y, screen)


def screen_for_grab(grab: ScreenGrab, preferred: QScreen | None = None) -> QScreen:
    """将 mss 截图与 Qt 显示器对齐（Win11 混合 DPI 多屏）。"""
    if preferred is not None and _grab_matches_screen(grab, preferred):
        return preferred

    for screen in QGuiApplication.screens():
        if _grab_matches_screen(grab, screen):
            return screen

    if preferred is not None:
        return preferred

    primary = QGuiApplication.primaryScreen()
    if primary is not None:
        return primary
    raise RuntimeError("无法匹配截图对应的显示器")


def _grab_matches_screen(grab: ScreenGrab, screen: QScreen) -> bool:
    geo = screen.geometry()
    dpr = screen.devicePixelRatio()
    phys_left = round(geo.x() * dpr)
    phys_top = round(geo.y() * dpr)
    phys_w = round(geo.width() * dpr)
    phys_h = round(geo.height() * dpr)
    tolerance = max(2, round(dpr * 2))
    return (
        abs(grab.origin_x - phys_left) <= tolerance
        and abs(grab.origin_y - phys_top) <= tolerance
        and abs(grab.width - phys_w) <= tolerance
        and abs(grab.height - phys_h) <= tolerance
    )


def logical_size_for_grab(grab: ScreenGrab, screen: QScreen) -> tuple[int, int, float]:
    """返回遮罩逻辑宽高与 devicePixelRatio。"""
    geo = screen.geometry()
    dpr = screen.devicePixelRatio()
    return geo.width(), geo.height(), dpr
