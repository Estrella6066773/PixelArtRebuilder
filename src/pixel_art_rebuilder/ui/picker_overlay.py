from __future__ import annotations

from PyQt6.QtCore import QPoint, QRect, Qt, pyqtSignal
from PyQt6.QtGui import QFont, QColor, QPainter, QPen, QScreen
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from pixel_art_rebuilder.interfaces.types import RGB, Rect, ScreenGrab
from pixel_art_rebuilder.ui.qt_image import pil_to_qpixmap


class PickerOverlay(QWidget):
    """单显示器取色遮罩：按该屏物理分辨率截图，逻辑尺寸显示，框选后确认。"""

    pick_clicked = pyqtSignal(int, int)
    region_pending = pyqtSignal(object)
    region_confirmed = pyqtSignal(object)
    cancelled = pyqtSignal()

    DRAG_THRESHOLD = 5

    def __init__(
        self,
        grab: ScreenGrab,
        screen: QScreen,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Window
        )
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self._grab = grab
        self._img_w, self._img_h = grab.image.size
        self._screen = screen
        self._dpr = screen.devicePixelRatio()
        self._drag_start: QPoint | None = None
        self._drag_current: QPoint | None = None
        self._cursor_pos = QPoint(0, 0)

        self._pending_image_rect: Rect | None = None
        self._pending_widget_rect: QRect | None = None

        viewport = screen.geometry()
        self.setGeometry(viewport)
        self._display_rect = QRect(0, 0, viewport.width(), viewport.height())

        pixmap = pil_to_qpixmap(grab.image)
        pixmap.setDevicePixelRatio(self._dpr)

        self._background = QLabel(self)
        self._background.setPixmap(pixmap)
        self._background.setGeometry(self._display_rect)
        self._background.setScaledContents(False)
        self._background.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self._hint = QLabel(
            f"单击取像素 · 拖动框选 · 松开 Alt 退出  "
            f"({grab.width}×{grab.height} @ {self._dpr:.0g}x)",
            self,
        )
        self._hint.setStyleSheet(
            "background: rgba(0,0,0,170); color: white; padding: 8px 12px; font-size: 13px;"
        )
        self._hint.raise_()
        self._hint.adjustSize()
        self._hint.move(16, 16)

        self._confirm_bar = self._build_confirm_bar()
        self._confirm_bar.hide()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        handle = self.windowHandle()
        if handle is not None:
            handle.setScreen(self._screen)

    def _build_confirm_bar(self) -> QWidget:
        bar = QWidget(self)
        bar.setStyleSheet(
            "background: rgba(20,20,20,230); border: 1px solid #555; border-radius: 8px;"
        )
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(12, 8, 12, 8)

        self._preview_swatch = QLabel()
        self._preview_swatch.setFixedSize(36, 36)
        self._preview_swatch.setStyleSheet("border: 2px solid #fff; border-radius: 4px;")
        layout.addWidget(self._preview_swatch)

        info = QVBoxLayout()
        self._region_size_label = QLabel()
        self._region_size_label.setStyleSheet("color: #eee; font-weight: bold;")
        self._region_color_label = QLabel()
        self._region_color_label.setStyleSheet("color: #aaa;")
        info.addWidget(self._region_size_label)
        info.addWidget(self._region_color_label)
        layout.addLayout(info)
        layout.addStretch()

        btn_cancel = QPushButton("取消")
        btn_cancel.clicked.connect(self._cancel_pending_region)
        btn_confirm = QPushButton("确认添加")
        btn_confirm.setStyleSheet(
            "background: #2ecc71; color: white; font-weight: bold; padding: 6px 16px;"
        )
        btn_confirm.clicked.connect(self._confirm_pending_region)
        layout.addWidget(btn_cancel)
        layout.addWidget(btn_confirm)

        bar.adjustSize()
        return bar

    def set_region_preview(self, color: RGB) -> None:
        self._preview_swatch.setStyleSheet(
            f"background: rgb({color.r},{color.g},{color.b});"
            " border: 2px solid #fff; border-radius: 4px;"
        )
        self._region_color_label.setText(
            f"{color.hex_str()}  RGB({color.r}, {color.g}, {color.b})"
        )
        self._confirm_bar.adjustSize()
        self._position_confirm_bar()
        self._confirm_bar.show()
        self._confirm_bar.raise_()
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        try:
            if self._pending_widget_rect is not None:
                self._draw_dim_outside(painter, self._pending_widget_rect)
                self._draw_selection_ui(
                    painter,
                    self._pending_widget_rect,
                    self._pending_image_rect,
                    confirmed=True,
                )
            elif self._drag_start and self._drag_current:
                rect = self._normalized_rect(self._drag_start, self._drag_current)
                image_rect = self._widget_rect_to_image_rect(rect)
                self._draw_selection_ui(painter, rect, image_rect, confirmed=False)

            if self._pending_widget_rect is None:
                size = 9
                x, y = self._cursor_pos.x(), self._cursor_pos.y()
                pen = QPen(QColor(255, 255, 255), 1)
                painter.setPen(pen)
                painter.drawLine(x - size, y, x + size, y)
                painter.drawLine(x, y - size, x, y + size)
        finally:
            painter.end()

    def _draw_dim_outside(self, painter: QPainter, sel: QRect) -> None:
        dim = QColor(0, 0, 0, 140)
        full = self.rect()
        if sel.top() > 0:
            painter.fillRect(0, 0, full.width(), sel.top(), dim)
        if sel.bottom() < full.height() - 1:
            painter.fillRect(0, sel.bottom() + 1, full.width(), full.height() - sel.bottom() - 1, dim)
        if sel.left() > 0:
            painter.fillRect(0, sel.top(), sel.left(), sel.height(), dim)
        if sel.right() < full.width() - 1:
            painter.fillRect(sel.right() + 1, sel.top(), full.width() - sel.right() - 1, sel.height(), dim)

    def _draw_selection_ui(
        self,
        painter: QPainter,
        widget_rect: QRect,
        image_rect: Rect | None,
        *,
        confirmed: bool,
    ) -> None:
        color = QColor(46, 204, 113) if confirmed else QColor(0, 180, 255)
        fill = QColor(color.red(), color.green(), color.blue(), 50 if confirmed else 35)
        pen = QPen(color, 2, Qt.PenStyle.SolidLine if confirmed else Qt.PenStyle.DashLine)
        painter.setPen(pen)
        painter.setBrush(fill)
        painter.drawRect(widget_rect)

        handle = 5
        for corner in (
            widget_rect.topLeft(),
            widget_rect.topRight(),
            widget_rect.bottomLeft(),
            widget_rect.bottomRight(),
        ):
            painter.fillRect(
                corner.x() - handle,
                corner.y() - handle,
                handle * 2 + 1,
                handle * 2 + 1,
                color,
            )

        if image_rect is not None:
            n = image_rect.normalized()
            label = f"{n.width()} × {n.height()} px"
        else:
            label = f"{widget_rect.width()} × {widget_rect.height()} px"
        painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        text_rect = painter.fontMetrics().boundingRect(label)
        tx = widget_rect.x()
        ty = max(0, widget_rect.y() - text_rect.height() - 6)
        painter.fillRect(tx, ty, text_rect.width() + 8, text_rect.height() + 4, QColor(0, 0, 0, 180))
        painter.setPen(QColor(255, 255, 255))
        painter.drawText(tx + 4, ty + text_rect.height(), label)

    def mousePressEvent(self, event) -> None:
        if self._pending_widget_rect is not None:
            return
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_start = event.position().toPoint()
            self._drag_current = self._drag_start

    def mouseMoveEvent(self, event) -> None:
        self._cursor_pos = event.position().toPoint()
        if self._pending_widget_rect is not None:
            return
        if self._drag_start is not None:
            self._drag_current = self._cursor_pos
        self.update()

    def mouseReleaseEvent(self, event) -> None:
        if self._pending_widget_rect is not None:
            return
        if event.button() != Qt.MouseButton.LeftButton or self._drag_start is None:
            return
        end = event.position().toPoint()
        start = self._drag_start
        self._drag_start = None
        self._drag_current = None

        widget_rect = self._normalized_rect(start, end)
        image_rect = self._widget_rect_to_image_rect(widget_rect)
        n = image_rect.normalized()
        if n.width() < self.DRAG_THRESHOLD and n.height() < self.DRAG_THRESHOLD:
            ix, iy = self._to_image_coords(end.x(), end.y())
            self.update()
            self.pick_clicked.emit(ix, iy)
            return

        self._pending_image_rect = image_rect
        self._pending_widget_rect = widget_rect
        self._region_size_label.setText(f"选区: {n.width()} × {n.height()} px（截图像素）")
        self._region_color_label.setText("正在计算代表色…")
        self._position_confirm_bar()
        self.update()
        self.region_pending.emit(self._pending_image_rect)

    def keyPressEvent(self, event) -> None:
        if self._pending_widget_rect is not None:
            if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                self._confirm_pending_region()
                return
            if event.key() == Qt.Key.Key_Escape:
                self._cancel_pending_region()
                return
        super().keyPressEvent(event)

    def keyReleaseEvent(self, event) -> None:
        if event.key() in (Qt.Key.Key_Alt, Qt.Key.Key_AltGr):
            self.cancelled.emit()
            self.close()
        else:
            super().keyReleaseEvent(event)

    def _confirm_pending_region(self) -> None:
        if self._pending_image_rect is None:
            return
        rect = self._pending_image_rect
        self._clear_pending_region()
        self.region_confirmed.emit(rect)

    def _cancel_pending_region(self) -> None:
        self._clear_pending_region()
        self.update()

    def _clear_pending_region(self) -> None:
        self._pending_image_rect = None
        self._pending_widget_rect = None
        self._confirm_bar.hide()

    def _position_confirm_bar(self) -> None:
        bar_w = self._confirm_bar.width()
        bar_h = self._confirm_bar.height()
        x = (self.width() - bar_w) // 2
        y = self.height() - bar_h - 24
        self._confirm_bar.move(max(8, x), max(8, y))

    def _widget_rect_to_image_rect(self, widget_rect: QRect) -> Rect:
        x0, y0 = self._to_image_coords(widget_rect.left(), widget_rect.top())
        x1, y1 = self._to_image_coords(widget_rect.right(), widget_rect.bottom())
        return Rect(x0, y0, x1 + 1, y1 + 1)

    def _to_image_coords(self, wx: int, wy: int) -> tuple[int, int]:
        rect = self._display_rect
        rel_x = wx - rect.x()
        rel_y = wy - rect.y()
        rel_x = max(0, min(rect.width(), rel_x))
        rel_y = max(0, min(rect.height(), rel_y))
        ix = int(rel_x * self._img_w / max(1, rect.width()))
        iy = int(rel_y * self._img_h / max(1, rect.height()))
        ix = max(0, min(self._img_w - 1, ix))
        iy = max(0, min(self._img_h - 1, iy))
        return ix, iy

    def _normalized_rect(self, a: QPoint, b: QPoint) -> QRect:
        return QRect(a, b).normalized()
