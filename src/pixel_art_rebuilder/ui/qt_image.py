from __future__ import annotations

from PIL import Image
from PyQt6.QtGui import QImage, QPixmap


def pil_to_qpixmap(image: Image.Image) -> QPixmap:
    """将 PIL 图像转为独立 QPixmap（深拷贝，避免 ImageQt 悬空指针崩溃）。"""
    rgb = image.convert("RGB")
    w, h = rgb.size
    data = rgb.tobytes("raw", "RGB")
    qimage = QImage(data, w, h, w * 3, QImage.Format.Format_RGB888)
    return QPixmap.fromImage(qimage.copy())
