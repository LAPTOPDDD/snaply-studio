"""Application controller: tray, global hotkeys, capture flow."""

from __future__ import annotations

import sys
from functools import partial

from PyQt6.QtCore import QObject, Qt, QThread, QTimer, pyqtSignal
from PyQt6.QtGui import QAction
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from .capture import SelectionOverlay, grab_virtual_desktop
from .editor import EditorWindow
from .settings import Settings, SettingsDialog
from .theme import stylesheet
from .utils import app_icon, hotkey_display, notify, open_in_explorer, parse_hotkey

SERVER_NAME = "snaply_studio_single_instance"


class HotkeyThread(QThread):
    """Global Windows hotkeys handled in their own message loop."""

    triggered = pyqtSignal(str)

    def __init__(self, mappings: dict[str, str], parent=None) -> None:
        super().__init__(parent)
        self.mappings = mappings
        self.id_to_action: dict[int, str] = {}
        self.win_thread_id: int | None = None

    def run(self) -> None:  # pragma: no cover - requires real Windows message loop
        if sys.platform != "win32":
            return
        import win32api
        import win32con
        import win32gui

        self.win_thread_id = win32api.GetCurrentThreadId()
        registered: list[int] = []

        for index, (action, combo) in enumerate(self.mappings.items(), start=1):
            parsed = parse_hotkey(combo)
            if parsed is None:
                continue
            modifiers, key = parsed
            try:
                win32api.RegisterHotKey(None, index, modifiers, key)
            except Exception:
                continue
            registered.append(index)
            self.id_to_action[index] = action

        while True:
            message = win32api.GetMessage()
            if message is None or message[1] == win32con.WM_QUIT:
                break
            if message[1] == win32con.WM_HOTKEY:
                action = self.id_to_action.get(message[2])
                if action:
                    self.triggered.emit(action)
            win32api.TranslateMessage(message)
            win32gui.DispatchMessage(message)

        for identifier in registered:
            try:
                win32api.UnregisterHotKey(None, identifier)
            except Exception:
                pass

    def stop(self) -> None:
        if sys.platform == "win32" and self.win_thread_id:
            try:
                import win32api
                import win32con

                win32api.PostThreadMessage(self.win_thread_id, win32con.WM_QUIT, 0, 0)
            except Exception:
                pass
        self.wait(1500)


class SnaplyApp(QObject):
    def __init__(self, application: QApplication) -> None:
        super().__init__()
        self.application = application
        self.settings = Settings()
        self.tray: QSystemTrayIcon | None = None
        self.overlay: SelectionOverlay | None = None
        self.hotkeys: HotkeyThread | None = None
        self.server: QLocalServer | None = None
        self.editors: list[EditorWindow] = []

    # -- startup -------------------------------------------------------
    def start(self) -> None:
        if not self._acquire_single_instance():
            QTimer.singleShot(0, QApplication.quit)
            return
        self._build_tray()
        self._restart_hotkeys()
        if self.tray is not None:
            self.tray.show()
            notify(
                self.tray,
                "Snaply Studio готов",
                f"Захват области: {hotkey_display(self.settings.hotkey_area())}",
            )

    def _acquire_single_instance(self) -> bool:
        probe = QLocalSocket()
        probe.connectToServer(SERVER_NAME)
        if probe.waitForConnected(250):
            probe.write(b"show")
            probe.flush()
            probe.disconnectFromServer()
            return False

        QLocalServer.removeServer(SERVER_NAME)
        self.server = QLocalServer(self)
        self.server.listen(SERVER_NAME)
        self.server.newConnection.connect(self._on_second_instance)
        return True

    def _on_second_instance(self) -> None:
        notify(self.tray, "Snaply Studio", "Приложение уже запущено — посмотрите трей")

    def _build_tray(self) -> None:
        self.tray = QSystemTrayIcon(app_icon(), self)
        self.tray.setToolTip(
            "Snaply Studio\n"
            f"{hotkey_display(self.settings.hotkey_area())} — область\n"
            f"{hotkey_display(self.settings.hotkey_full())} — весь экран"
        )

        menu = QMenu()
        area_action = QAction("◯  Захват области", menu)
        area_action.triggered.connect(self.capture_area)
        full_action = QAction("▣  Весь экран", menu)
        full_action.triggered.connect(self.capture_full)
        folder_action = QAction("📁  Папка сохранения", menu)
        folder_action.triggered.connect(self.open_folder)
        settings_action = QAction("⚙  Настройки", menu)
        settings_action.triggered.connect(self.open_settings)
        quit_action = QAction("Выход", menu)
        quit_action.triggered.connect(QApplication.quit)

        menu.addAction(area_action)
        menu.addAction(full_action)
        menu.addSeparator()
        menu.addAction(folder_action)
        menu.addAction(settings_action)
        menu.addSeparator()
        menu.addAction(quit_action)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_tray_activated)

    def _on_tray_activated(self, reason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.capture_area()

    def _restart_hotkeys(self) -> None:
        if self.hotkeys is not None:
            self.hotkeys.stop()
            self.hotkeys = None
        if sys.platform != "win32":
            return

        from .utils import parse_hotkey as parse

        mappings = {
            "area": self.settings.hotkey_area(),
            "full": self.settings.hotkey_full(),
        }
        if not any(parse(combo) for combo in mappings.values()):
            return

        self.hotkeys = HotkeyThread(mappings, self)
        self.hotkeys.triggered.connect(self._on_hotkey)
        self.hotkeys.start()

    def _on_hotkey(self, action: str) -> None:
        if action == "area":
            self.capture_area()
        elif action == "full":
            self.capture_full()

    # -- capture -------------------------------------------------------
    def capture_area(self) -> None:
        if self.overlay is not None:
            self.overlay.close()
            self.overlay = None
        source, geometry = grab_virtual_desktop()
        if source.isNull():
            notify(self.tray, "Snaply Studio", "Не удалось захватить экран")
            return

        overlay = SelectionOverlay(source, geometry, self.settings.magnifier())
        overlay.captured.connect(self._on_captured)
        overlay.cancelled.connect(self._on_cancelled)
        self.overlay = overlay
        overlay.show_overlay()

    def capture_full(self) -> None:
        source, _ = grab_virtual_desktop()
        if not source.isNull():
            self._on_captured(source)

    def _on_cancelled(self) -> None:
        self.overlay = None

    def _on_captured(self, pixmap) -> None:
        self.overlay = None
        editor = EditorWindow(pixmap, self.settings, self.tray)
        editor.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        editor.destroyed.connect(partial(self._remove_editor, editor))
        self.editors.append(editor)
        editor.show()
        editor.raise_()

    def _remove_editor(self, editor: EditorWindow) -> None:
        if editor in self.editors:
            self.editors.remove(editor)

    # -- tray actions --------------------------------------------------
    def open_folder(self) -> None:
        open_in_explorer(self.settings.save_dir())

    def open_settings(self) -> None:
        dialog = SettingsDialog(self.settings)
        if dialog.exec():
            self.application.setStyleSheet(stylesheet(self.settings.theme()))
            self._restart_hotkeys()
            self.tray.setToolTip(
                "Snaply Studio\n"
                f"{hotkey_display(self.settings.hotkey_area())} — область\n"
                f"{hotkey_display(self.settings.hotkey_full())} — весь экран"
            )
            notify(self.tray, "Snaply Studio", "Настройки сохранены")

    def cleanup(self) -> None:
        if self.overlay is not None:
            self.overlay.close()
        if self.hotkeys is not None:
            self.hotkeys.stop()
        if self.tray is not None:
            self.tray.hide()
        if self.server is not None:
            self.server.close()
