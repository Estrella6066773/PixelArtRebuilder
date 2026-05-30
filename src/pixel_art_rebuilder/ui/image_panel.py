from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QEvent, QMimeData, Qt, pyqtSignal
from PyQt6.QtGui import QDragEnterEvent, QDropEvent, QImage
from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget
from PIL import Image
from PIL.ImageQt import fromqimage

from pixel_art_rebuilder.interfaces.types import SourceInput
from pixel_art_rebuilder.modules.capture.decode import decode_image_bytes
from pixel_art_rebuilder.modules.capture.drop_paths import (
    first_image_path,
    parse_plain_path,
    parse_uri_list,
)
from pixel_art_rebuilder.ui.zoom_pan_view import ZoomPanImageView

_URI_LIST_MIMES = (
    "text/uri-list",
    "text/x-uri-list",
    "application/x-qt-windows-mime;value=\"text/uri-list\"",
)
_IMAGE_MIME_TYPES = (
    "image/png",
    "image/jpeg",
    "image/jpg",
    "image/bmp",
    "image/webp",
    "image/gif",
    "image/tiff",
    "image/x-png",
    "application/x-qt-image",
)


class ImagePanel(QWidget):
    source_dropped = pyqtSignal(object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._source = ZoomPanImageView("原图预览（可拖入图片或从其他软件拖入）")
        self._result = ZoomPanImageView(
            "复原预览（滚轮缩放 · 左/中键拖动 · 双击适应窗口）",
            pixel_art=True,
        )

        self._meta = QLabel("")
        self._meta.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.addWidget(self._source, stretch=1)
        layout.addWidget(self._result, stretch=1)
        layout.addWidget(self._meta)

        self.setAcceptDrops(True)
        for widget in (self._source, self._result):
            widget.setAcceptDrops(True)
            widget.installEventFilter(self)

    def eventFilter(self, watched, event) -> bool:
        if watched in (self._source, self._result):
            if event.type() == QEvent.Type.DragEnter:
                self.dragEnterEvent(event)
                return True
            if event.type() == QEvent.Type.DragMove:
                self.dragMoveEvent(event)
                return True
            if event.type() == QEvent.Type.DragLeave:
                self.dragLeaveEvent(event)
                return True
            if event.type() == QEvent.Type.Drop:
                self.dropEvent(event)
                return True
        return super().eventFilter(watched, event)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if self._parse_drop(event.mimeData()) is None:
            event.ignore()
            return
        event.acceptProposedAction()
        self._source.set_drag_highlight(True)

    def dragMoveEvent(self, event) -> None:
        if self._parse_drop(event.mimeData()) is None:
            event.ignore()
            return
        event.acceptProposedAction()

    def dragLeaveEvent(self, event) -> None:
        self._source.set_drag_highlight(False)
        super().dragLeaveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        self._source.set_drag_highlight(False)
        source = self._parse_drop(event.mimeData())
        if source is None:
            event.ignore()
            return
        event.acceptProposedAction()
        self.source_dropped.emit(source)

    def _parse_drop(self, mime: QMimeData) -> SourceInput | None:
        local_path = self._first_local_image_path(mime)
        if local_path is not None:
            try:
                image = Image.open(local_path).convert("RGB")
            except Exception:
                return None
            return SourceInput(image=image, path=local_path)

        qimage = self._extract_qimage(mime)
        if qimage is not None:
            try:
                image = fromqimage(qimage).convert("RGB")
            except Exception:
                return None
            return SourceInput(image=image, name="拖入的图片")

        raw = self._first_image_bytes(mime)
        if raw is not None:
            try:
                image = decode_image_bytes(raw)
            except Exception:
                return None
            return SourceInput(image=image, name="拖入的图片")

        return None

    def _first_local_image_path(self, mime: QMimeData) -> Path | None:
        candidates: list[Path] = []

        if mime.hasUrls():
            for url in mime.urls():
                if url.isLocalFile():
                    candidates.append(Path(url.toLocalFile()))

        for fmt in _URI_LIST_MIMES:
            if mime.hasFormat(fmt):
                text = bytes(mime.data(fmt)).decode("utf-8", errors="ignore")
                candidates.extend(parse_uri_list(text))

        for fmt in mime.formats():
            lower = fmt.lower()
            if "uri-list" in lower and fmt not in _URI_LIST_MIMES:
                text = bytes(mime.data(fmt)).decode("utf-8", errors="ignore")
                candidates.extend(parse_uri_list(text))

        if mime.hasText():
            plain = mime.text()
            if plain:
                parsed = parse_plain_path(plain)
                if parsed is not None:
                    candidates.append(parsed)
                candidates.extend(parse_uri_list(plain))

        return first_image_path(candidates)

    def _extract_qimage(self, mime: QMimeData) -> QImage | None:
        if mime.hasImage():
            image = mime.imageData()
            if isinstance(image, QImage) and not image.isNull():
                return image
        return None

    def _first_image_bytes(self, mime: QMimeData) -> bytes | None:
        for fmt in _IMAGE_MIME_TYPES:
            if not mime.hasFormat(fmt):
                continue
            data = mime.data(fmt)
            if data:
                return bytes(data)
        return None

    def set_source_image(self, image: Image.Image | None, path: str | None = None) -> None:
        self._source.set_image(image, path or "原图")
        if path:
            self._source.setToolTip(path)

    def set_result_image(
        self,
        image: Image.Image | None,
        *,
        block_size: int | None = None,
        canvas_size: tuple[int, int] | None = None,
        output_size: tuple[int, int] | None = None,
        grid_offset: tuple[int, int] | None = None,
        preserve_view: bool = True,
    ) -> None:
        if image is None:
            self._result.set_image(None)
            self._meta.setText("")
            return

        display = image
        if block_size is not None and block_size > 1:
            w, h = image.size
            display = image.resize(
                (w * block_size, h * block_size),
                Image.Resampling.NEAREST,
            )

        self._result.set_image(display, "复原结果", preserve_view=preserve_view)
        parts = []
        if canvas_size is not None:
            parts.append(f"精灵画布: {canvas_size[0]}×{canvas_size[1]}")
        if block_size is not None:
            parts.append(f"像素块边长: {block_size}")
        if grid_offset is not None and grid_offset != (0, 0):
            parts.append(f"网格偏移: ({grid_offset[0]}, {grid_offset[1]})")
        if output_size is not None:
            parts.append(f"输出: {output_size[0]}×{output_size[1]}（1 像素 1 格）")
        self._meta.setText("  |  ".join(parts))
