from __future__ import annotations

from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtGui import QMouseEvent
from PyQt6.QtWidgets import QSpinBox


class DragSpinBox(QSpinBox):
    """支持垂直拖动改值，水平拖动仍可选中编辑框内文本。"""

    DRAG_THRESHOLD = 4
    PIXELS_PER_STEP = 2

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._press_pos: QPoint | None = None
        self._press_value = 0
        self._dragging_value = False

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_pos = event.position().toPoint()
            self._press_value = self.value()
            self._dragging_value = False
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if (
            self._press_pos is not None
            and event.buttons() & Qt.MouseButton.LeftButton
        ):
            current = event.position().toPoint()
            delta = current - self._press_pos

            if not self._dragging_value:
                if max(abs(delta.x()), abs(delta.y())) >= self.DRAG_THRESHOLD:
                    if abs(delta.y()) > abs(delta.x()):
                        self._dragging_value = True
                        self.lineEdit().deselect()
                        self.setCursor(Qt.CursorShape.SizeVerCursor)

            if self._dragging_value:
                steps = -delta.y() // self.PIXELS_PER_STEP
                self.setValue(self._press_value + steps)
                return

        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._press_pos = None
        self._dragging_value = False
        self.unsetCursor()
        super().mouseReleaseEvent(event)
