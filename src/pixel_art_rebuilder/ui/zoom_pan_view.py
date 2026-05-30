from __future__ import annotations

from dataclasses import dataclass

from PyQt6.QtCore import QPoint, QPointF, Qt
from PyQt6.QtGui import QColor, QPainter, QPixmap, QWheelEvent
from PyQt6.QtWidgets import QSizePolicy, QWidget
from PIL import Image

from pixel_art_rebuilder.ui.qt_image import pil_to_qpixmap


@dataclass(frozen=True, slots=True)
class ViewState:
    zoom: float
    pan_x: float
    pan_y: float


class ZoomPanImageView(QWidget):
    """可滚轮缩放、左/中键拖动的图片预览。"""

    MIN_ZOOM = 0.05
    MAX_ZOOM = 32.0
    ZOOM_STEP = 1.12

    def __init__(
        self,
        placeholder: str = "",
        *,
        pixel_art: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._placeholder = placeholder
        self._pixel_art = pixel_art
        self._title = ""
        self._pixmap: QPixmap | None = None
        self._zoom = 1.0
        self._pan = QPointF(0.0, 0.0)
        self._dragging = False
        self._drag_last = QPoint()
        self._drag_highlight = False

        self.setMinimumHeight(200)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.WheelFocus)
        self._apply_style(False)

    def set_drag_highlight(self, active: bool) -> None:
        self._drag_highlight = active
        self._apply_style(active)

    def _apply_style(self, drag_over: bool) -> None:
        if drag_over:
            self.setStyleSheet(
                "background: #1e3a2f; border: 2px dashed #3ecf8e;"
            )
        else:
            self.setStyleSheet("background: #2b2b2b; border: 1px solid #444;")

    def view_state(self) -> ViewState | None:
        if self._pixmap is None or self._pixmap.isNull():
            return None
        return ViewState(zoom=self._zoom, pan_x=self._pan.x(), pan_y=self._pan.y())

    def set_view_state(self, state: ViewState) -> None:
        self._zoom = max(self.MIN_ZOOM, min(self.MAX_ZOOM, state.zoom))
        self._pan = QPointF(state.pan_x, state.pan_y)
        self.update()

    def set_image(
        self,
        image: Image.Image | None,
        title: str = "",
        *,
        preserve_view: bool = False,
    ) -> None:
        self._title = title
        if image is None:
            self._pixmap = None
            self._zoom = 1.0
            self._pan = QPointF(0.0, 0.0)
            self.update()
            return

        saved = self.view_state() if preserve_view else None
        self._pixmap = pil_to_qpixmap(image.convert("RGB"))
        if saved is not None:
            self.set_view_state(saved)
        else:
            self._fit_to_view()
        self.update()

    def _fit_to_view(self) -> None:
        if self._pixmap is None or self._pixmap.isNull():
            return
        if self.width() <= 0 or self.height() <= 0:
            self._zoom = 1.0
            self._pan = QPointF(0.0, 0.0)
            return
        scale_w = self.width() / self._pixmap.width()
        scale_h = self.height() / self._pixmap.height()
        scale = min(scale_w, scale_h)
        if self._pixel_art:
            self._zoom = max(1.0, scale)
        else:
            self._zoom = min(scale, 1.0)
        self._pan = QPointF(0.0, 0.0)

    def _image_rect(self) -> tuple[float, float, float, float]:
        if self._pixmap is None:
            return 0.0, 0.0, 0.0, 0.0
        pw = self._pixmap.width()
        ph = self._pixmap.height()
        w = pw * self._zoom
        h = ph * self._zoom
        x = (self.width() - w) / 2.0 + self._pan.x()
        y = (self.height() - h) / 2.0 + self._pan.y()
        return x, y, w, h

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        try:
            painter.fillRect(self.rect(), QColor("#2b2b2b"))
            if self._pixmap is None or self._pixmap.isNull():
                painter.setPen(QColor("#888"))
                lines = [
                    self._placeholder or "暂无图片",
                    "滚轮缩放 · 左/中键拖动 · 双击适应窗口",
                ]
                y = self.height() // 2 - 12
                for line in lines:
                    painter.drawText(0, y, self.width(), 24, Qt.AlignmentFlag.AlignCenter, line)
                    y += 22
                return

            smooth = not self._pixel_art and self._zoom != 1.0
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, smooth)
            x, y, w, h = self._image_rect()
            painter.drawPixmap(int(x), int(y), int(w), int(h), self._pixmap)
        finally:
            painter.end()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self._pixmap is not None and self._pan == QPointF(0.0, 0.0):
            self._fit_to_view()
            self.update()

    def wheelEvent(self, event: QWheelEvent) -> None:
        if self._pixmap is None or self._pixmap.isNull():
            return
        delta = event.angleDelta().y()
        if delta == 0:
            return
        factor = self.ZOOM_STEP if delta > 0 else 1.0 / self.ZOOM_STEP
        self._zoom_at(event.position().x(), event.position().y(), factor)
        event.accept()

    def _zoom_at(self, mx: float, my: float, factor: float) -> None:
        if self._pixmap is None:
            return
        old_zoom = self._zoom
        new_zoom = max(self.MIN_ZOOM, min(self.MAX_ZOOM, old_zoom * factor))
        if abs(new_zoom - old_zoom) < 1e-6:
            return

        px, py, _, _ = self._image_rect()
        rel_x = (mx - px) / old_zoom
        rel_y = (my - py) / old_zoom

        self._zoom = new_zoom
        pw = self._pixmap.width()
        ph = self._pixmap.height()
        new_x = mx - rel_x * new_zoom
        new_y = my - rel_y * new_zoom
        self._pan.setX(new_x - (self.width() - pw * new_zoom) / 2.0)
        self._pan.setY(new_y - (self.height() - ph * new_zoom) / 2.0)
        self.update()

    def mousePressEvent(self, event) -> None:
        if self._pixmap is None:
            super().mousePressEvent(event)
            return
        if event.button() in (Qt.MouseButton.LeftButton, Qt.MouseButton.MiddleButton):
            self._dragging = True
            self._drag_last = event.position().toPoint()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._dragging:
            current = event.position().toPoint()
            delta = current - self._drag_last
            self._pan += QPointF(delta.x(), delta.y())
            self._drag_last = current
            self.update()
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() in (Qt.MouseButton.LeftButton, Qt.MouseButton.MiddleButton):
            self._dragging = False
            self.setCursor(Qt.CursorShape.ArrowCursor)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:
        if self._pixmap is not None:
            self._fit_to_view()
            self.update()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)
