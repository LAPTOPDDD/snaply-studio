"""Screen grabbing and the region-selection overlay."""

from __future__ import annotations

from PyQt6.QtCore import QPoint, QRect, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import (
    QColor,
    QCursor,
    QFont,
    QFontMetrics,
    QGuiApplication,
    QPainter,
    QPen,
    QPixmap,
)
from PyQt6.QtWidgets import QWidget

ACCENT = QColor("#7c5cff")


def grab_virtual_desktop() -> tuple[QPixmap, QRect]:
    """Capture all monitors into one pixmap and return it with its geometry."""
    screens = QGuiApplication.screens()
    if not screens:
        return QPixmap(), QRect()

    virtual = QRect()
    for screen in screens:
        virtual = virtual.united(screen.geometry())

    result = QPixmap(virtual.size())
    result.fill(QColor("#000000"))
    painter = QPainter(result)
    for screen in screens:
        geometry = screen.geometry()
        painter.drawPixmap(
            geometry.left() - virtual.left(),
            geometry.top() - virtual.top(),
            screen.grabWindow(0),
        )
    painter.end()
    return result, virtual


class SelectionOverlay(QWidget):
    """Full-screen dimmed layer used to pick a screenshot region."""

    captured = pyqtSignal(QPixmap)
    cancelled = pyqtSignal()

    def __init__(self, source: QPixmap, geometry: QRect, magnifier: bool = True, parent=None):
        super().__init__(parent)
        self.source = source
        self.magnifier_enabled = magnifier
        self.origin = QPoint()
        self.end = QPoint()
        self.cursor_pos = QPoint()
        self.selecting = False

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setMouseTracking(True)
        self.setGeometry(geometry)
        self.setCursor(QCursor(Qt.CursorShape.CrossCursor))

    # -- lifecycle -----------------------------------------------------
    def show_overlay(self) -> None:
        self.show()
        self.raise_()
        self.activateWindow()

    def closeEvent(self, event) -> None:  # noqa: N802
        QGuiApplication.restoreOverrideCursor()
        super().closeEvent(event)

    # -- input ---------------------------------------------------------
    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.origin = event.position().toPoint()
            self.end = self.origin
            self.selecting = True
            self.update()

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        self.cursor_pos = event.position().toPoint()
        if self.selecting:
            self.end = self.cursor_pos
        self.update()

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if not self.selecting or event.button() != Qt.MouseButton.LeftButton:
            return
        self.selecting = False
        rect = self.selection_rect()
        self.close()
        if rect.width() > 4 and rect.height() > 4:
            self.captured.emit(self.source.copy(rect))
        else:
            self.cancelled.emit()

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() == Qt.Key.Key_Escape:
            self.close()
            self.cancelled.emit()

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802
        self.close()
        self.captured.emit(self.source)

    # -- helpers -------------------------------------------------------
    def selection_rect(self) -> QRect:
        return QRect(self.origin, self.end).normalized()

    def _draw_magnifier(self, painter: QPainter) -> None:
        if not self.magnifier_enabled or self.source.isNull():
            return
        radius = 46
        crop = QRect(
            self.cursor_pos.x() - radius,
            self.cursor_pos.y() - radius,
            radius * 2,
            radius * 2,
        ).intersected(self.source.rect())
        if crop.isEmpty():
            return

        zoom = self.source.copy(crop).scaled(
            crop.width() * 2,
            crop.height() * 2,
            Qt.AspectRatioMode.IgnoreAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        side = zoom.width()
        x = self.cursor_pos.x() + 26
        y = self.cursor_pos.y() + 26
        if x + side + 10 > self.width():
            x = self.cursor_pos.x() - side - 26
        if y + side + 10 > self.height():
            y = self.cursor_pos.y() - side - 26

        panel = QRectF(x - 6, y - 6, side + 12, side + 12)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(18, 18, 26, 235))
        painter.drawRoundedRect(panel, 12, 12)
        painter.drawPixmap(x, y, zoom)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(ACCENT, 2))
        painter.drawRoundedRect(panel, 12, 12)

    # -- painting ------------------------------------------------------
    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        painter.fillRect(self.rect(), QColor(8, 8, 14, 155))

        rect = self.selection_rect()
        if self.selecting:
            painter.drawPixmap(rect, self.source, rect)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(ACCENT, 2))
            painter.drawRect(rect.adjusted(0, 0, -1, -1))

            handle = 7
            painter.setBrush(QColor("white"))
            painter.setPen(QPen(ACCENT, 1))
            for corner in (
                rect.topLeft(), rect.topRight(), rect.bottomLeft(), rect.bottomRight()
            ):
                painter.drawRect(
                    corner.x() - handle // 2,
                    corner.y() - handle // 2,
                    handle,
                    handle,
                )

            label = f"{rect.width()} × {rect.height()}"
            font = QFont("Segoe UI", 10, QFont.Weight.DemiBold)
            painter.setFont(font)
            metrics = QFontMetrics(font)
            label_rect = QRectF(
                rect.left(),
                max(rect.top() - 34, 2),
                metrics.horizontalAdvance(label) + 20,
                26,
            )
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(18, 18, 26, 240))
            painter.drawRoundedRect(label_rect, 8, 8)
            painter.setPen(QColor("white"))
            painter.drawText(label_rect, Qt.AlignmentFlag.AlignCenter, label)

        else:
            center = self.cursor_pos
            painter.setPen(QPen(QColor(255, 255, 255, 90), 1))
            painter.drawLine(0, center.y(), self.width(), center.y())
            painter.drawLine(center.x(), 0, center.x(), self.height())

        self._draw_magnifier(painter)
        painter.end()
