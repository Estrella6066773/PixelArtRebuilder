from __future__ import annotations

import sys


def get_physical_cursor_pos() -> tuple[int, int]:
    """返回虚拟桌面上的物理像素坐标（与 mss 一致）。"""
    if sys.platform == "win32":
        import ctypes

        class _Point(ctypes.Structure):
            _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

        point = _Point()
        if ctypes.windll.user32.GetCursorPos(ctypes.byref(point)):
            return int(point.x), int(point.y)

    from PyQt6.QtGui import QCursor, QGuiApplication

    pos = QCursor.pos()
    screen = QGuiApplication.screenAt(pos) or QGuiApplication.primaryScreen()
    dpr = screen.devicePixelRatio() if screen else 1.0
    return int(pos.x() * dpr), int(pos.y() * dpr)
