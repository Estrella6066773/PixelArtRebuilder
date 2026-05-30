from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QEvent, Qt, QTimer
from PyQt6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from pixel_art_rebuilder.glue.facade import AppFacade
from pixel_art_rebuilder.glue.restore_workflow import RestoreResult
from pixel_art_rebuilder.interfaces.types import SourceInput
from pixel_art_rebuilder.ui.algorithm_panel import AlgorithmPanel
from pixel_art_rebuilder.ui.image_panel import ImagePanel
from pixel_art_rebuilder.ui.palette_panel import PalettePanel
from pixel_art_rebuilder.ui.picker_overlay import PickerOverlay
from pixel_art_rebuilder.ui.screen_match import resolve_pick_target, screen_for_grab


class MainWindow(QMainWindow):
    def __init__(self, facade: AppFacade) -> None:
        super().__init__()
        self._facade = facade
        self._overlay: PickerOverlay | None = None
        self._alt_down = False
        self._source: SourceInput | None = None
        self._restore_result: RestoreResult | None = None
        self._restore_timer = QTimer(self)
        self._restore_timer.setSingleShot(True)
        self._restore_timer.setInterval(120)
        self._restore_timer.timeout.connect(self._auto_restore)
        self._workspace_timer = QTimer(self)
        self._workspace_timer.setSingleShot(True)
        self._workspace_timer.setInterval(800)
        self._workspace_timer.timeout.connect(self._persist_workspace)
        self._workspace = facade.workspace

        self.setWindowTitle("Pixel Art Rebuilder")
        self.resize(1100, 720)

        self._palette_panel = PalettePanel()
        self._algorithm_panel = AlgorithmPanel()
        self._image_panel = ImagePanel()

        right = QVBoxLayout()
        toolbar = QHBoxLayout()
        self._btn_open = QPushButton("打开图片…")
        self._btn_restore = QPushButton("复原")
        self._btn_restore.setStyleSheet("font-weight: bold;")
        self._btn_export = QPushButton("导出…")
        self._btn_export.setEnabled(False)
        self._btn_ws_new = QPushButton("新建工作区")
        self._btn_ws_open = QPushButton("打开工作区")
        self._btn_ws_save = QPushButton("另存工作区")
        toolbar.addWidget(self._btn_open)
        toolbar.addWidget(self._btn_restore)
        toolbar.addWidget(self._btn_export)
        toolbar.addWidget(self._btn_ws_new)
        toolbar.addWidget(self._btn_ws_open)
        toolbar.addWidget(self._btn_ws_save)
        toolbar.addStretch()

        right.addLayout(toolbar)
        right.addWidget(self._image_panel, stretch=1)

        root = QHBoxLayout()
        left = QVBoxLayout()
        left.addWidget(self._palette_panel, stretch=1)
        left.addWidget(self._algorithm_panel, stretch=0)
        root.addLayout(left, stretch=0)
        root.addLayout(right, stretch=1)

        central = QWidget()
        central.setLayout(root)
        self.setCentralWidget(central)

        self.setStatusBar(QStatusBar())
        self._refresh_palette_view()
        self._wire_events()
        QApplication.instance().installEventFilter(self)
        self._restore_from_workspace()

    def closeEvent(self, event) -> None:
        self._persist_workspace()
        super().closeEvent(event)

    def _update_window_title(self) -> None:
        self.setWindowTitle(f"Pixel Art Rebuilder — {self._workspace.name}")

    def _wire_events(self) -> None:
        p = self._palette_panel
        p.btn_remove.clicked.connect(self._on_remove_color)
        p.btn_clear.clicked.connect(self._on_clear_palette)
        p.btn_save.clicked.connect(self._on_save_palette)
        p.btn_load.clicked.connect(self._on_load_palette)
        self._btn_open.clicked.connect(self._on_open_image)
        self._btn_restore.clicked.connect(self._on_restore)
        self._btn_export.clicked.connect(self._on_export)
        self._btn_ws_new.clicked.connect(self._on_new_workspace)
        self._btn_ws_open.clicked.connect(self._on_open_workspace)
        self._btn_ws_save.clicked.connect(self._on_save_workspace_as)
        self._image_panel.source_dropped.connect(self._load_source_input)
        self._palette_panel.changed.connect(self._schedule_restore)
        self._palette_panel.changed.connect(self._schedule_workspace_save)
        self._algorithm_panel.changed.connect(self._schedule_restore)
        self._algorithm_panel.changed.connect(self._schedule_workspace_save)

    def eventFilter(self, watched, event) -> bool:
        if event.type() == QEvent.Type.KeyRelease and event.key() in (
            Qt.Key.Key_Alt,
            Qt.Key.Key_AltGr,
        ):
            if not event.isAutoRepeat():
                if self._overlay is not None:
                    self._alt_down = False
                    self._exit_pick_mode()
                    return True
                self._alt_down = False

        if (
            self._overlay is None
            and watched is self
            and self.isActiveWindow()
            and event.type() == QEvent.Type.KeyPress
            and event.key() in (Qt.Key.Key_Alt, Qt.Key.Key_AltGr)
        ):
            if not event.isAutoRepeat() and not self._alt_down:
                self._alt_down = True
                QTimer.singleShot(0, self._enter_pick_mode)
            return True

        return super().eventFilter(watched, event)

    def _enter_pick_mode(self) -> None:
        if not self._alt_down or self._overlay is not None:
            return
        try:
            target = resolve_pick_target()
            grab = self._facade.pick.on_alt_pressed(target.cursor_phys_x, target.cursor_phys_y)
            screen = screen_for_grab(grab, target.screen)
        except Exception as exc:
            QMessageBox.critical(self, "截屏失败", str(exc))
            self._alt_down = False
            return

        self._overlay = PickerOverlay(grab, screen)
        self._overlay.pick_clicked.connect(self._on_pick_click)
        self._overlay.region_pending.connect(self._on_region_pending)
        self._overlay.region_confirmed.connect(self._on_region_confirmed)
        self._overlay.cancelled.connect(self._on_overlay_cancelled)
        self._overlay.destroyed.connect(self._on_overlay_destroyed)
        self._overlay.show()
        self._overlay.raise_()
        self._overlay.activateWindow()
        self._overlay.setFocus()
        self.statusBar().showMessage("取色模式：单击取像素，拖动取区域纯色")

    def _exit_pick_mode(self) -> None:
        self._facade.pick.on_alt_released()
        if self._overlay is not None:
            self._overlay.close()
            self._overlay = None
        self.statusBar().showMessage("已退出取色模式")
        self.activateWindow()

    def _on_overlay_cancelled(self) -> None:
        self._alt_down = False
        self._facade.pick.on_alt_released()
        self._overlay = None
        self.statusBar().showMessage("已退出取色模式")
        self.activateWindow()

    def _on_overlay_destroyed(self) -> None:
        self._overlay = None
        if self._alt_down:
            self._alt_down = False
            self._facade.pick.on_alt_released()

    def _on_pick_click(self, x: int, y: int) -> None:
        result = self._facade.pick.on_click(x, y)
        if result.added:
            self._palette_panel.add_color(result.color)
            self.statusBar().showMessage(f"已添加 {result.color.hex_str()}")
            self._schedule_workspace_save()
        else:
            self.statusBar().showMessage(f"颜色已存在: {result.color.hex_str()}")

    def _on_region_pending(self, rect) -> None:
        try:
            color = self._facade.pick.preview_region(rect)
            if self._overlay is not None:
                self._overlay.set_region_preview(color)
        except Exception as exc:
            QMessageBox.warning(self, "预览失败", str(exc))

    def _on_region_confirmed(self, rect) -> None:
        result = self._facade.pick.on_region_selected(rect)
        if result.added:
            self._palette_panel.add_color(result.color)
            self.statusBar().showMessage(f"区域纯色已添加 {result.color.hex_str()}")
            self._schedule_workspace_save()
        else:
            self.statusBar().showMessage(f"区域颜色已存在: {result.color.hex_str()}")

    def _refresh_palette_view(self) -> None:
        self._palette_panel.set_colors(self._facade.palette.list())

    def _on_remove_color(self) -> None:
        idx = self._palette_panel.selected_index()
        if idx is None:
            return
        self._facade.palette.remove(idx)
        self._refresh_palette_view()
        self._schedule_restore()
        self._schedule_workspace_save()

    def _on_clear_palette(self) -> None:
        if QMessageBox.question(self, "确认", "清空全部色卡？") != QMessageBox.StandardButton.Yes:
            return
        self._facade.palette.clear()
        self._refresh_palette_view()
        self._schedule_restore()
        self._schedule_workspace_save()

    def _on_save_palette(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "保存色卡", "", "色卡 JSON (*.json)"
        )
        if not path:
            return
        self._facade.palette.save(Path(path))
        self.statusBar().showMessage(f"色卡已保存: {path}")

    def _on_load_palette(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "加载色卡", "", "色卡 JSON (*.json)"
        )
        if not path:
            return
        self._facade.palette.load(Path(path))
        self._refresh_palette_view()
        self.statusBar().showMessage(f"色卡已加载: {path}")
        self._schedule_restore()
        self._schedule_workspace_save()

    def _load_source_input(self, source: SourceInput, *, persist: bool = True) -> None:
        if persist:
            try:
                self._workspace.import_source(source)
            except Exception as exc:
                QMessageBox.warning(self, "工作区", f"图片未能写入工作区: {exc}")
        self._source = source
        self._image_panel.set_source_image(source.image, source.display_label)
        self.statusBar().showMessage(f"已载入: {source.display_label}")
        self._schedule_restore()
        if persist:
            self._schedule_workspace_save()

    def _restore_from_workspace(self) -> None:
        self._facade.palette.replace(self._workspace.palette_colors())
        self._refresh_palette_view()
        self._algorithm_panel.apply_settings(
            self._workspace.restore_settings(),
            block_size=self._workspace.data.block_size,
        )
        self._update_window_title()

        source_path = self._workspace.active_image_path()
        if source_path is not None:
            self._load_source_input(self._facade.load_source(source_path), persist=False)
        else:
            self._clear_restore_preview()

    def _collect_workspace_state(self) -> None:
        self._workspace.update_state(
            settings=self._algorithm_panel.settings(),
            block_size=self._algorithm_panel.block_spin.value(),
            palette=self._facade.palette.list(),
        )

    def _persist_workspace(self) -> None:
        try:
            self._collect_workspace_state()
            self._workspace.save()
            self._update_window_title()
        except Exception as exc:
            self.statusBar().showMessage(f"工作区保存失败: {exc}")

    def _schedule_workspace_save(self) -> None:
        self._workspace_timer.start()

    def _schedule_restore(self) -> None:
        self._restore_timer.start()

    def _update_auto_block_label(self, detected: int | None) -> None:
        self._algorithm_panel.update_auto_block_label(detected)

    def _clear_restore_preview(self, message: str = "") -> None:
        self._restore_result = None
        self._btn_export.setEnabled(False)
        self._image_panel.set_result_image(None)
        self._update_auto_block_label(None)
        if message:
            self.statusBar().showMessage(message)

    def _auto_restore(self) -> None:
        self._apply_restore(show_dialog=False)

    def _apply_restore(self, *, show_dialog: bool) -> None:
        if self._source is None:
            self._clear_restore_preview()
            return

        if not self._facade.palette.list():
            self._clear_restore_preview("请先添加色卡后再预览复原结果")
            return

        block_override = self._algorithm_panel.block_size_override()

        try:
            result = self._facade.restore.restore(
                self._source,
                self._facade.palette.list(),
                block_size_override=block_override,
                settings=self._algorithm_panel.settings(),
            )
        except Exception as exc:
            self._clear_restore_preview(f"复原预览失败: {exc}")
            if show_dialog:
                QMessageBox.critical(self, "复原失败", str(exc))
            return

        self._restore_result = result
        self._btn_export.setEnabled(True)
        if block_override is None:
            self._update_auto_block_label(result.block_size)
        self._image_panel.set_result_image(
            result.image,
            block_size=result.block_size,
            canvas_size=result.canvas_size,
            output_size=result.output_size,
            grid_offset=result.grid_offset,
        )
        cfg = self._algorithm_panel.settings()
        self.statusBar().showMessage(
            f"复原预览  |  精灵画布 {result.canvas_size[0]}×{result.canvas_size[1]}  |  "
            f"块边长 {result.block_size}  |  "
            f"输出 {result.output_size[0]}×{result.output_size[1]} px  |  "
            f"像素化: {cfg.label_block_aggregate()}  |  颜色: {cfg.label_color_match()}"
        )

    def _load_source_image(self, path: str | Path) -> None:
        try:
            self._load_source_input(self._facade.load_source(Path(path)))
        except Exception as exc:
            QMessageBox.critical(self, "打开失败", str(exc))

    def _on_open_image(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "打开待复原图片",
            "",
            "图片 (*.png *.jpg *.jpeg *.webp *.bmp *.gif)",
        )
        if not path:
            return
        self._load_source_image(path)

    def _on_restore(self) -> None:
        if self._source is None:
            QMessageBox.warning(self, "提示", "请先打开待复原图片")
            return
        if not self._facade.palette.list():
            QMessageBox.warning(self, "提示", "请先添加色卡")
            return
        self._apply_restore(show_dialog=True)

    def _on_export(self) -> None:
        if self._restore_result is None:
            QMessageBox.warning(self, "提示", "请先完成复原预览")
            return

        default_name = "restored.aseprite"
        if self._restore_result.source.path is not None:
            default_name = f"{self._restore_result.source.path.stem}-restored.aseprite"

        export_filter = (
            "Aseprite (*.ase *.aseprite);;"
            "PNG (*.png);;"
            "WebP (*.webp);;"
            "BMP (*.bmp);;"
            "GIF (*.gif);;"
            "JPEG (*.jpg *.jpeg)"
        )
        out_path, _ = QFileDialog.getSaveFileName(
            self,
            "导出",
            default_name,
            export_filter,
        )
        if not out_path:
            return

        try:
            saved = self._facade.export.export(
                self._restore_result,
                Path(out_path),
            )
        except Exception as exc:
            QMessageBox.critical(self, "导出失败", str(exc))
            return

        self.statusBar().showMessage(
            f"已导出 {saved}  |  {self._restore_result.output_size[0]}×"
            f"{self._restore_result.output_size[1]} px"
        )

    def _on_new_workspace(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "选择新建工作区的文件夹（可新建空文件夹）")
        if not path:
            return
        root = Path(path)
        if root.exists() and any(root.iterdir()) and not (root / "workspace.json").is_file():
            if (
                QMessageBox.question(self, "确认", "所选文件夹非空，仍要作为新工作区？")
                != QMessageBox.StandardButton.Yes
            ):
                return
        try:
            self._persist_workspace()
            self._workspace.open_at(root)
            self._source = None
            self._restore_result = None
            self._restore_from_workspace()
            self.statusBar().showMessage(f"已切换到工作区: {root}")
        except Exception as exc:
            QMessageBox.critical(self, "新建工作区失败", str(exc))

    def _on_open_workspace(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "打开工作区文件夹")
        if not path:
            return
        try:
            self._persist_workspace()
            self._workspace.open_at(Path(path))
            self._source = None
            self._restore_result = None
            self._restore_from_workspace()
            self.statusBar().showMessage(f"已打开工作区: {path}")
        except Exception as exc:
            QMessageBox.critical(self, "打开工作区失败", str(exc))

    def _on_save_workspace_as(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "另存工作区到文件夹")
        if not path:
            return
        dest = Path(path)
        if dest.resolve() == self._workspace.root.resolve():
            self._persist_workspace()
            self.statusBar().showMessage("工作区已保存")
            return
        if dest.exists() and any(dest.iterdir()):
            if (
                QMessageBox.question(self, "确认", "目标文件夹非空，是否覆盖？")
                != QMessageBox.StandardButton.Yes
            ):
                return
        try:
            self._collect_workspace_state()
            self._workspace.clone_to(dest)
            self._update_window_title()
            self.statusBar().showMessage(f"工作区已另存到: {dest}")
        except Exception as exc:
            QMessageBox.critical(self, "另存工作区失败", str(exc))
