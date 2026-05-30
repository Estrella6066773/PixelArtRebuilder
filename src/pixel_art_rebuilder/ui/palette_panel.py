from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from pixel_art_rebuilder.interfaces.types import RGB


class PalettePanel(QWidget):
    changed = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._list = QListWidget()
        self._list.setSelectionMode(QListWidget.SelectionMode.SingleSelection)

        self._btn_remove = QPushButton("删除选中")
        self._btn_clear = QPushButton("清空色卡")
        self._btn_save = QPushButton("保存色卡…")
        self._btn_load = QPushButton("加载色卡…")

        layout = QVBoxLayout(self)
        title = QLabel("色卡")
        title.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(title)
        layout.addWidget(self._list, stretch=1)

        row = QHBoxLayout()
        row.addWidget(self._btn_remove)
        row.addWidget(self._btn_clear)
        layout.addLayout(row)
        layout.addWidget(self._btn_save)
        layout.addWidget(self._btn_load)

        hint = QLabel("前台按住 Alt 进入取色\n单击取像素，拖动取区域纯色")
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #666;")
        layout.addWidget(hint)

    @property
    def list_widget(self) -> QListWidget:
        return self._list

    @property
    def btn_remove(self) -> QPushButton:
        return self._btn_remove

    @property
    def btn_clear(self) -> QPushButton:
        return self._btn_clear

    @property
    def btn_save(self) -> QPushButton:
        return self._btn_save

    @property
    def btn_load(self) -> QPushButton:
        return self._btn_load

    def set_colors(self, colors: list[RGB]) -> None:
        self._list.clear()
        for color in colors:
            self._append_item(color)

    def add_color(self, color: RGB) -> None:
        self._append_item(color)
        self.changed.emit()

    def _append_item(self, color: RGB) -> None:
        item = QListWidgetItem(f"{color.hex_str()}  RGB({color.r}, {color.g}, {color.b})")
        item.setData(Qt.ItemDataRole.UserRole, color)
        swatch = QColor(color.r, color.g, color.b)
        item.setBackground(swatch)
        brightness = 0.299 * color.r + 0.587 * color.g + 0.114 * color.b
        item.setForeground(QColor(0, 0, 0) if brightness > 160 else QColor(255, 255, 255))
        self._list.addItem(item)

    def selected_index(self) -> int | None:
        row = self._list.currentRow()
        return row if row >= 0 else None
