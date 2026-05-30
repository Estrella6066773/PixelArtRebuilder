from __future__ import annotations

import sys

from PyQt6.QtWidgets import QApplication

from pixel_art_rebuilder.glue.app_context import create_app_facade
from pixel_art_rebuilder.ui.main_window import MainWindow


def main() -> None:
    app = QApplication(sys.argv)
    app.setApplicationName("Pixel Art Rebuilder")
    facade = create_app_facade()
    window = MainWindow(facade)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
