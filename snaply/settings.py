"""Persistent settings and the settings dialog."""

from __future__ import annotations

import os
import sys

from PyQt6.QtCore import QSettings
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QKeySequenceEdit,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

from .utils import default_save_dir

DEFAULTS = {
    "save_dir": default_save_dir(),
    "image_format": "png",
    "hotkey_area": "Ctrl+Shift+S",
    "hotkey_full": "Ctrl+Shift+F",
    "auto_copy": True,
    "magnifier": True,
    "theme": "dark",
    "launch_at_startup": False,
}


class Settings:
    def __init__(self) -> None:
        self._q = QSettings("Snaply", "Snaply Studio")

    def get(self, key: str):
        return self._q.value(key, DEFAULTS.get(key))

    def set(self, key: str, value) -> None:
        self._q.setValue(key, value)

    def save_dir(self) -> str:
        value = str(self.get("save_dir") or DEFAULTS["save_dir"])
        os.makedirs(value, exist_ok=True)
        return value

    def image_format(self) -> str:
        value = str(self.get("image_format") or "png").lower()
        return value if value in ("png", "jpg") else "png"

    def hotkey_area(self) -> str:
        return str(self.get("hotkey_area") or DEFAULTS["hotkey_area"])

    def hotkey_full(self) -> str:
        return str(self.get("hotkey_full") or DEFAULTS["hotkey_full"])

    def auto_copy(self) -> bool:
        return str(self.get("auto_copy")).lower() in ("true", "1", "yes")

    def magnifier(self) -> bool:
        return str(self.get("magnifier")).lower() in ("true", "1", "yes")

    def theme(self) -> str:
        value = str(self.get("theme") or "dark").lower()
        return value if value in ("dark", "light") else "dark"

    def launch_at_startup(self) -> bool:
        return str(self.get("launch_at_startup")).lower() in ("true", "1", "yes")

    def sync(self) -> None:
        self._q.sync()


def set_launch_at_startup(enabled: bool) -> None:
    if sys.platform != "win32":
        return
    try:
        import winreg
    except ImportError:
        return

    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    name = "SnaplyStudio"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_WRITE) as key:
            if enabled:
                executable = sys.executable
                if executable.lower().endswith("python.exe"):
                    windowed = executable[:-10] + "pythonw.exe"
                    if os.path.exists(windowed):
                        executable = windowed
                main_py = os.path.join(os.path.dirname(os.path.dirname(__file__)), "main.py")
                winreg.SetValueEx(key, name, 0, winreg.REG_SZ, f'"{executable}" "{main_py}"')
            else:
                try:
                    winreg.DeleteValue(key, name)
                except FileNotFoundError:
                    pass
    except OSError:
        pass


class SettingsDialog(QDialog):
    def __init__(self, settings: Settings, parent=None) -> None:
        super().__init__(parent)
        self.settings = settings
        self.setWindowTitle("Snaply Studio — Настройки")
        self.setMinimumWidth(460)
        self.setModal(True)

        title = QLabel("Настройки")
        title.setProperty("role", "title")
        subtitle = QLabel("Всё можно поменять — изменения вступают сразу после перезапуска.")
        subtitle.setProperty("role", "subtitle")
        subtitle.setWordWrap(True)

        self.save_edit = QLineEdit(settings.save_dir())
        browse = QPushButton("Обзор…")
        browse.clicked.connect(self._browse)

        path_row = QHBoxLayout()
        path_row.addWidget(self.save_edit, 1)
        path_row.addWidget(browse)

        self.format_combo = QComboBox()
        self.format_combo.addItems(["PNG (без потерь)", "JPEG (меньше размер)"])

        self.area_key = QKeySequenceEdit(settings.hotkey_area())
        self.full_key = QKeySequenceEdit(settings.hotkey_full())

        self.auto_copy = QCheckBox("Копировать снимок в буфер после захвата")
        self.auto_copy.setChecked(settings.auto_copy())
        self.magnifier = QCheckBox("Показывать лупу при выборе области")
        self.magnifier.setChecked(settings.magnifier())
        self.startup = QCheckBox("Запускать вместе с Windows")
        self.startup.setChecked(settings.launch_at_startup())

        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["Тёмная", "Светлая"])
        self.theme_combo.setCurrentIndex(0 if settings.theme() == "dark" else 1)

        form = QFormLayout()
        form.setSpacing(12)
        form.addRow("Папка сохранения:", path_row)
        form.addRow("Формат файла:", self.format_combo)
        form.addRow("Захват области:", self.area_key)
        form.addRow("Весь экран:", self.full_key)
        form.addRow("Тема:", self.theme_combo)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(16)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addLayout(form)
        layout.addWidget(self.auto_copy)
        layout.addWidget(self.magnifier)
        layout.addWidget(self.startup)
        layout.addStretch(1)
        layout.addWidget(buttons)

    def _browse(self) -> None:
        path = QFileDialog.getExistingDirectory(
            self, "Выберите папку", self.save_edit.text()
        )
        if path:
            self.save_edit.setText(path)

    def _save(self) -> None:
        self.settings.set("save_dir", self.save_edit.text().strip() or DEFAULTS["save_dir"])
        self.settings.set(
            "image_format", "jpg" if self.format_combo.currentIndex() == 1 else "png"
        )
        self.settings.set("hotkey_area", self.area_key.keySequence().toString())
        self.settings.set("hotkey_full", self.full_key.keySequence().toString())
        self.settings.set("theme", "light" if self.theme_combo.currentIndex() == 1 else "dark")
        self.settings.set("auto_copy", self.auto_copy.isChecked())
        self.settings.set("magnifier", self.magnifier.isChecked())
        self.settings.set("launch_at_startup", self.startup.isChecked())
        set_launch_at_startup(self.startup.isChecked())
        self.settings.sync()
        self.accept()
