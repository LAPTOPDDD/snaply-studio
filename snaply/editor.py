"""Annotation editor for captured screenshots."""

from __future__ import annotations

import copy
import math

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import (
    QAction,
    QActionGroup,
    QColor,
    QFont,
    QKeySequence,
    QPainter,
    QPen,
    QPixmap,
    QPolygonF,
    QShortcut,
)
from PyQt6.QtWidgets import (
    QApplication,
    QInputDialog,
    QLabel,
    QMainWindow,
    QScrollArea,
    QSlider,
    QToolBar,
    QToolButton,
    QWidget,
)

from .settings import Settings
from .utils import ensure_dir, notify, timestamped_name

TOOLS = [
    ("pen", "✎", "Карандаш"),
    ("arrow", "➜", "Стрелка"),
    ("line", "╱", "Линия"),
    ("rect", "▭", "Прямоугольник"),
    ("ellipse", "◯", "Эллипс"),
    ("text", "T", "Текст"),
    ("highlight", "▨", "Выделение маркером"),
]

COLORS = ["#ff4d6d", "#ffd166", "#3ddc97", "#4dabf7", "#7c5cff", "#ffffff", "#20202a"]


class Annotation:
    def __init__(self, tool: str, color: QColor, width: int, points, text: str = ""):
        self.tool = tool
        self.color = QColor(color)
        self.width = width
        self.points = list(points)
        self.text = text


class ImageCanvas(QWidget):
    def __init__(self, pixmap: QPixmap, parent=None) -> None:
        super().__init__(parent)
        self.base = pixmap
        self.setFixedSize(pixmap.size())
        self.items: list[Annotation] = []
        self.draft: Annotation | None = None
        self.tool = "arrow"
        self.color = QColor("#ff4d6d")
        self.width = 4
        self.history: list[list[Annotation]] = [[]]
        self.history_index = 0
        self.setMouseTracking(True)

    # -- history -------------------------------------------------------
    def commit(self) -> None:
        self.history = self.history[: self.history_index + 1]
        self.history.append(copy.deepcopy(self.items))
        self.history_index = len(self.history) - 1

    def undo(self) -> None:
        if self.history_index > 0:
            self.history_index -= 1
            self.items = copy.deepcopy(self.history[self.history_index])
            self.update()

    def redo(self) -> None:
        if self.history_index < len(self.history) - 1:
            self.history_index += 1
            self.items = copy.deepcopy(self.history[self.history_index])
            self.update()

    # -- input ---------------------------------------------------------
    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton:
            return
        position = QPointF(event.position())

        if self.tool == "text":
            text, ok = QInputDialog.getText(self, "Текст", "Введите подпись:")
            if ok and text.strip():
                item = Annotation("text", self.color, self.width, [position], text.strip())
                self.items.append(item)
                self.commit()
                self.update()
            return

        self.draft = Annotation(self.tool, self.color, self.width, [position, position])

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if self.draft is None:
            return
        position = QPointF(event.position())
        if self.tool == "pen":
            self.draft.points.append(position)
        else:
            self.draft.points[-1] = position
        self.update()

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if self.draft is None:
            return
        points = self.draft.points
        if self.tool == "pen" or (len(points) >= 2 and points[0] != points[-1]):
            self.items.append(self.draft)
            self.commit()
        self.draft = None
        self.update()

    # -- rendering -----------------------------------------------------
    def _arrow_head(self, painter: QPainter, start: QPointF, end: QPointF) -> None:
        angle = math.atan2(end.y() - start.y(), end.x() - start.x())
        length = max(10.0, self.width * 3.5)
        spread = 0.42
        head = QPolygonF(
            [
                end,
                end + QPointF(
                    -length * math.cos(angle - spread), -length * math.sin(angle - spread)
                ),
                end + QPointF(
                    -length * math.cos(angle + spread), -length * math.sin(angle + spread)
                ),
            ]
        )
        painter.setBrush(QPen(painter.pen()).color())
        painter.drawPolygon(head)

    def _draw_annotation(self, painter: QPainter, item: Annotation) -> None:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        color = QColor(item.color)
        if item.tool == "highlight":
            color.setAlpha(95)

        pen = QPen(color, item.width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        if item.tool == "text":
            font = QFont("Segoe UI", 10 + item.width * 3, QFont.Weight.DemiBold)
            painter.setFont(font)
            painter.setPen(QPen(item.color))
            painter.drawText(item.points[0] + QPointF(2, 18 + item.width * 3), item.text)
            return

        if item.tool == "pen":
            for start, end in zip(item.points, item.points[1:]):
                painter.drawLine(start, end)
            return

        if len(item.points) < 2:
            return
        start, end = item.points[0], item.points[-1]

        if item.tool == "line":
            painter.drawLine(start, end)
        elif item.tool == "arrow":
            painter.drawLine(start, end)
            self._arrow_head(painter, start, end)
        elif item.tool == "rect":
            painter.drawRect(QRectF(start, end))
        elif item.tool == "ellipse":
            painter.drawEllipse(QRectF(start, end))
        elif item.tool == "highlight":
            painter.setBrush(color)
            painter.drawRoundedRect(QRectF(start, end), 5, 5)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.drawPixmap(0, 0, self.base)
        for item in self.items:
            self._draw_annotation(painter, item)
        if self.draft is not None:
            self._draw_annotation(painter, self.draft)
        painter.end()

    def render_pixmap(self) -> QPixmap:
        output = QPixmap(self.base.size())
        output.fill(Qt.GlobalColor.transparent)
        painter = QPainter(output)
        painter.drawPixmap(0, 0, self.base)
        for item in self.items:
            self._draw_annotation(painter, item)
        painter.end()
        return output


class EditorWindow(QMainWindow):
    def __init__(self, pixmap: QPixmap, settings: Settings, tray=None, parent=None) -> None:
        super().__init__(parent)
        self.settings = settings
        self.tray = tray
        self.setWindowTitle("Snaply Studio — Редактор")
        self.setMinimumSize(620, 420)

        self.canvas = ImageCanvas(pixmap)
        self.scroll = QScrollArea()
        self.scroll.setWidget(self.canvas)
        self.scroll.setWidgetResizable(False)
        self.scroll.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setCentralWidget(self.scroll)

        self.status = QLabel()
        self.statusBar().addPermanentWidget(self.status)

        self._build_toolbar()
        self._update_status()
        self.resize(min(pixmap.width() + 80, 1440), min(pixmap.height() + 140, 900))

        for sequence, slot in (
            (QKeySequence.StandardKey.Undo, self.canvas.undo),
            (QKeySequence("Ctrl+Y"), self.canvas.redo),
            (QKeySequence("Ctrl+C"), self.copy_image),
            (QKeySequence("Ctrl+S"), self.save_image),
            (QKeySequence("Escape"), self.close),
        ):
            shortcut = QShortcut(sequence, self)
            shortcut.activated.connect(slot)

        if settings.auto_copy():
            self.copy_image(notify_user=False)

    # -- UI ------------------------------------------------------------
    def _build_toolbar(self) -> None:
        toolbar = QToolBar("Инструменты")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        group = QActionGroup(self)
        self.tool_actions = {}
        for name, glyph, label in TOOLS:
            action = QAction(glyph, self)
            action.setCheckable(True)
            action.setToolTip(f"{label}  ({name})")
            action.setActionGroup(group)
            action.triggered.connect(lambda checked=False, t=name: self._set_tool(t))
            toolbar.addAction(action)
            self.tool_actions[name] = action
        self.tool_actions["arrow"].setChecked(True)

        toolbar.addSeparator()

        for hex_color in COLORS:
            button = QToolButton()
            button.setToolTip(f"Цвет {hex_color}")
            button.setFixedSize(24, 24)
            button.setStyleSheet(
                f"QToolButton {{ background: {hex_color}; border: 2px solid "
                f"{'#ffffff' if hex_color != '#20202a' else '#7c5cff'}; "
                "border-radius: 7px; }"
            )
            button.clicked.connect(
                lambda checked=False, c=hex_color: self._set_color(c)
            )
            toolbar.addWidget(button)

        toolbar.addSeparator()
        width_label = QLabel("Толщина")
        width_label.setProperty("role", "muted")
        toolbar.addWidget(width_label)

        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(1, 16)
        self.slider.setValue(4)
        self.slider.setFixedWidth(110)
        self.slider.valueChanged.connect(self._set_width)
        toolbar.addWidget(self.slider)

        toolbar.addSeparator()
        undo_action = QAction("↶", self)
        undo_action.setToolTip("Отменить (Ctrl+Z)")
        undo_action.triggered.connect(self.canvas.undo)
        toolbar.addAction(undo_action)
        redo_action = QAction("↷", self)
        redo_action.setToolTip("Повторить (Ctrl+Y)")
        redo_action.triggered.connect(self.canvas.redo)
        toolbar.addAction(redo_action)

        toolbar.addSeparator()
        copy_action = QAction("Копировать", self)
        copy_action.setToolTip("Ctrl+C")
        copy_action.triggered.connect(self.copy_image)
        toolbar.addAction(copy_action)
        save_action = QAction("Сохранить", self)
        save_action.setToolTip("Ctrl+S")
        save_action.triggered.connect(self.save_image)
        toolbar.addAction(save_action)

    def _set_tool(self, tool: str) -> None:
        self.canvas.tool = tool
        self.tool_actions[tool].setChecked(True)
        self._update_status()

    def _set_color(self, color: str) -> None:
        self.canvas.color = QColor(color)

    def _set_width(self, value: int) -> None:
        self.canvas.width = value
        self._update_status()

    def _update_status(self) -> None:
        label = next((item[2] for item in TOOLS if item[0] == self.canvas.tool), "")
        self.status.setText(
            f"  {self.canvas.base.width()} × {self.canvas.base.height()}   •   "
            f"{label}   •   толщина {self.canvas.width}  "
        )

    # -- actions -------------------------------------------------------
    def copy_image(self, notify_user: bool = True) -> None:
        image = self.canvas.render_pixmap().toImage()
        QApplication.clipboard().setImage(image)
        if notify_user:
            notify(self.tray, "Snaply Studio", "Снимок скопирован в буфер обмена")

    def save_image(self) -> None:
        directory = ensure_dir(self.settings.save_dir())
        fmt = self.settings.image_format()
        path = f"{directory}\\{timestamped_name(fmt)}"
        quality = 92 if fmt == "jpg" else None
        saved = (
            self.canvas.render_pixmap().save(path, fmt.upper(), quality)
            if quality is not None
            else self.canvas.render_pixmap().save(path, fmt.upper())
        )
        if saved:
            self.status.setText(f"  Сохранено: {path}  ")
            notify(self.tray, "Snaply Studio", f"Сохранено: {path}")
        else:
            notify(self.tray, "Snaply Studio", "Не удалось сохранить файл")
