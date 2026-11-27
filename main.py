"""Snaply Studio — beautiful screenshot tool for Windows."""

from __future__ import annotations

import sys

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication

from snaply.app import SnaplyApp
from snaply.theme import stylesheet


def main() -> int:
    if hasattr(Qt, "HighDpiScaleFactorRoundingPolicy"):
        QApplication.setHighDpiScaleFactorRoundingPolicy(
            Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
        )

    app = QApplication(sys.argv)
    app.setApplicationName("Snaply Studio")
    app.setOrganizationName("Snaply")
    app.setQuitOnLastWindowClosed(False)
    app.setStyleSheet(stylesheet("dark"))

    controller = SnaplyApp(app)
    app.aboutToQuit.connect(controller.cleanup)
    controller.start()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
