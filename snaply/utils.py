"""Small helpers shared across Snaply Studio modules."""

from __future__ import annotations

import datetime as _dt
import os
import sys

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import QSystemTrayIcon

APP_NAME = "Snaply Studio"


def default_save_dir() -> str:
    pictures = os.path.join(os.path.expanduser("~"), "Pictures")
    path = os.path.join(pictures, "Snaply")
    os.makedirs(path, exist_ok=True)
    return path


def ensure_dir(path: str) -> str:
    os.makedirs(path, exist_ok=True)
    return path


def timestamped_name(extension: str = "png") -> str:
    stamp = _dt.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    return f"snaply_{stamp}.{extension.lstrip('.').lower()}"


def app_icon() -> QIcon:
    """Draw the tray/app icon at runtime — no binary assets required."""
    size = 64
    pix = QPixmap(size, size)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)

    p.setBrush(QColor("#7c5cff"))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawRoundedRect(2, 2, size - 4, size - 4, 16, 16)

    p.setPen(QPen(QColor("white"), 3))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawEllipse(13, 13, size - 26, size - 26)

    p.setBrush(QColor("white"))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawEllipse(28, 28, 8, 8)

    for angle in (0, 120, 240):
        p.save()
        p.translate(32, 32)
        p.rotate(angle)
        p.setPen(QPen(QColor("white"), 2))
        p.drawLine(0, -13, 0, -4)
        p.restore()

    p.end()
    return QIcon(pix)


def notify(tray: QSystemTrayIcon | None, title: str, message: str) -> None:
    if tray is not None and tray.isSystemTrayAvailable():
        tray.showMessage(title, message, app_icon(), 2500)


def open_in_explorer(path: str) -> None:
    try:
        if sys.platform == "win32":
            os.startfile(path)  # noqa: S606
        else:
            from PyQt6.QtGui import QDesktopServices
            from PyQt6.QtCore import QUrl
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))
    except OSError:
        pass


def parse_hotkey(text: str) -> tuple[int, int] | None:
    """Convert 'Ctrl+Shift+S' into (win32 modifiers, virtual key code)."""
    if sys.platform != "win32":
        return None
    try:
        import win32con
    except ImportError:
        return None

    parts = [part.strip() for part in text.split("+") if part.strip()]
    if not parts:
        return None

    mods = 0
    key_part = parts[-1]
    for part in parts[:-1]:
        name = part.lower()
        if name in ("ctrl", "control"):
            mods |= win32con.MOD_CONTROL
        elif name == "shift":
            mods |= win32con.MOD_SHIFT
        elif name == "alt":
            mods |= win32con.MOD_ALT
        elif name == "win":
            mods |= win32con.MOD_WIN
        else:
            return None

    key_part = key_part.upper()
    if key_part.startswith("F") and key_part[1:].isdigit():
        number = int(key_part[1:])
        if 1 <= number <= 12:
            return mods, getattr(win32con, f"VK_F{number}")
        return None
    if len(key_part) == 1:
        return mods, ord(key_part)
    return None


def hotkey_display(text: str) -> str:
    return text.replace("Control", "Ctrl").replace("+", " + ")
