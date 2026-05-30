from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QComboBox, QFormLayout, QGroupBox, QLabel, QVBoxLayout, QWidget

from pixel_art_rebuilder.interfaces.algorithm import (
    BlockAggregateMode,
    ColorMatchMode,
    DitherMode,
    GridDetectMode,
    RestoreSettings,
    _BLOCK_LABELS,
    _DITHER_LABELS,
    _GRID_LABELS,
    _MATCH_LABELS,
)
from pixel_art_rebuilder.ui.drag_spinbox import DragSpinBox


class AlgorithmPanel(QWidget):
    """像素化算法与颜色模式分开展示。"""

    changed = pyqtSignal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        self._block_spin = DragSpinBox()
        self._block_spin.setRange(0, 256)
        self._block_spin.setValue(0)
        self._block_spin.setMinimumWidth(100)
        self._block_spin.setSpecialValueText("自动")
        self._block_spin.setToolTip(
            "留 0 则自动推断；在数字框内上下拖动可快速调节，左右拖动可选中文字"
        )

        self._grid = self._make_combo(GridDetectMode, _GRID_LABELS)
        self._block = self._make_combo(BlockAggregateMode, _BLOCK_LABELS)
        self._match = self._make_combo(ColorMatchMode, _MATCH_LABELS)
        self._dither = self._make_combo(DitherMode, _DITHER_LABELS)

        pixel_group = QGroupBox("像素化算法")
        pixel_form = QFormLayout()
        pixel_form.addRow("像素块边长（0=自动）:", self._block_spin)
        pixel_form.addRow("块边长检测:", self._grid)
        pixel_form.addRow("块内聚合:", self._block)
        pixel_group.setLayout(pixel_form)

        color_group = QGroupBox("颜色模式")
        color_form = QFormLayout()
        color_form.addRow("色卡匹配:", self._match)
        color_form.addRow("抖动:", self._dither)
        color_group.setLayout(color_form)

        hint = QLabel("更改任一项后预览会自动更新")
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #666;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(pixel_group)
        layout.addWidget(color_group)
        layout.addWidget(hint)

        for combo in (self._grid, self._block, self._match, self._dither):
            combo.currentIndexChanged.connect(self._on_changed)
        self._block_spin.valueChanged.connect(self._on_changed)

    @property
    def block_spin(self) -> DragSpinBox:
        return self._block_spin

    def block_size_override(self) -> int | None:
        value = self._block_spin.value()
        return value if value > 0 else None

    def update_auto_block_label(self, detected: int | None) -> None:
        if self._block_spin.value() != 0:
            return
        if detected is None:
            self._block_spin.setSpecialValueText("自动")
        else:
            self._block_spin.setSpecialValueText(f"自动 ({detected})")

    def _make_combo(self, enum_cls, labels: dict) -> QComboBox:
        combo = QComboBox()
        for member in enum_cls:
            combo.addItem(labels[member], member)
        return combo

    def _on_changed(self) -> None:
        self.changed.emit()

    def settings(self) -> RestoreSettings:
        return RestoreSettings(
            grid_detect=self._grid.currentData(),
            block_aggregate=self._block.currentData(),
            color_match=self._match.currentData(),
            dither=self._dither.currentData(),
        )

    def set_settings(self, settings: RestoreSettings) -> None:
        self._set_combo(self._grid, settings.grid_detect)
        self._set_combo(self._block, settings.block_aggregate)
        self._set_combo(self._match, settings.color_match)
        self._set_combo(self._dither, settings.dither)

    def set_block_size(self, value: int) -> None:
        self._block_spin.blockSignals(True)
        self._block_spin.setValue(max(0, value))
        self._block_spin.blockSignals(False)
        if value == 0:
            self._block_spin.setSpecialValueText("自动")

    def apply_settings(self, settings: RestoreSettings, *, block_size: int = 0) -> None:
        self.set_settings(settings)
        self.set_block_size(block_size)

    @staticmethod
    def _set_combo(combo: QComboBox, value) -> None:
        idx = combo.findData(value)
        if idx >= 0:
            combo.setCurrentIndex(idx)
