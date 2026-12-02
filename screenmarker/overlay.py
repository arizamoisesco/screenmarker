"""Ventana transparente a pantalla completa donde se dibujan las anotaciones."""

from __future__ import annotations

import math
import time
from pathlib import Path

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, QSizeF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor,
    QGuiApplication,
    QImage,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import QLineEdit, QWidget

from .model import Annotation, Tool
from .passthrough import create_click_through
from .theme import ACCENT, BG, BORDER, PALETTE, SURFACE, TEXT, WARM

BOARD_MODES = ("off", "dark", "light")
BOARD_COLORS = {
    "off": QColor(0, 0, 0, 0),
    "dark": QColor(15, 17, 21, 244),     # #0F1115
    "light": QColor(237, 237, 237, 244), # #EDEDED
}
BOARD_DOT_COLORS = {
    "dark": QColor(42, 46, 56, 150),     # #2A2E38
    "light": QColor(180, 185, 198, 140),
}
LASER_LIFETIME = 0.75  # segundos que dura el rastro del puntero láser
MAX_HISTORY = 100
MIN_POINT_DELTA = 1.5
# Fondo prácticamente invisible: Windows no repinta de forma fiable una ventana
# por capas cuyo contenido es 100 % transparente, así que los trazos solo se veían
# con la pizarra encendida. Con alfa 1 la ventana siempre tiene contenido.
CANVAS_FILL = QColor(0, 0, 0, 1)


def virtual_geometry() -> QRect:
    """Rectángulo que cubre todos los monitores conectados."""
    geometry = QRect()
    for screen in QGuiApplication.screens():
        geometry = geometry.united(screen.geometry())
    return geometry


def _constrain_point(start: QPointF, end: QPointF, tool: Tool) -> QPointF:
    """Restringe ángulos (línea/flecha a 45°) o proporciones (cuadrado/círculo) con Shift."""
    dx = end.x() - start.x()
    dy = end.y() - start.y()
    if tool in (Tool.RECT, Tool.ELLIPSE):
        side = max(abs(dx), abs(dy))
        sx = 1.0 if dx >= 0 else -1.0
        sy = 1.0 if dy >= 0 else -1.0
        return QPointF(start.x() + sx * side, start.y() + sy * side)
    if tool in (Tool.LINE, Tool.ARROW):
        length = math.hypot(dx, dy)
        if length < 1e-3:
            return end
        angle = round(math.atan2(dy, dx) / (math.pi / 4.0)) * (math.pi / 4.0)
        return QPointF(
            start.x() + math.cos(angle) * length,
            start.y() + math.sin(angle) * length,
        )
    return end


class Overlay(QWidget):
    """Lienzo transparente siempre encima del resto de ventanas."""

    state_changed = Signal()
    editing_changed = Signal(bool)

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("ScreenMarker")
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.setAttribute(Qt.WA_DeleteOnClose, False)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMouseTracking(True)

        self.items: list[Annotation] = []
        self._undo_history: list[list[Annotation]] = []
        self._redo_history: list[list[Annotation]] = []
        self.current: Annotation | None = None
        self.tool: Tool = Tool.PEN
        self.color: QColor = QColor(PALETTE[0])
        self.width: int = 4
        self.filled: bool = False
        self.board_mode: str = "off"
        self.passthrough: bool = False

        self._cache: QPixmap | None = None
        self._cache_dirty: bool = True

        self._laser: list[tuple[QPointF, float]] = []
        self._laser_timer = QTimer(self)
        self._laser_timer.setInterval(25)
        self._laser_timer.timeout.connect(self._tick_laser)

        self._editor: QLineEdit | None = None
        self._editor_annotation: Annotation | None = None
        self._click_through = create_click_through()
        self._apply_window_flags()
        self.setGeometry(virtual_geometry())
        self._update_cursor()

    @property
    def can_undo(self) -> bool:
        return bool(self._undo_history)

    @property
    def can_redo(self) -> bool:
        return bool(self._redo_history)

    def is_editing_text(self) -> bool:
        return self._editor is not None

    # ------------------------------------------------------------- ventana
    def _apply_window_flags(self) -> None:
        flags = (
            Qt.Window | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        if self.passthrough and self._click_through is None:
            # Sin soporte nativo hay que recrear la ventana para ignorar el mouse.
            flags |= Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus
        was_visible = self.isVisible()
        self.setWindowFlags(flags)
        if was_visible:
            self.show()
            self.raise_()

    def _apply_click_through(self) -> None:
        if self._click_through is None:
            self._apply_window_flags()
            self.setGeometry(virtual_geometry())
            self.show()
            return
        self.setAttribute(Qt.WA_TransparentForMouseEvents, self.passthrough)
        try:
            self._click_through.apply(int(self.winId()), self.passthrough)
        except Exception:  # pragma: no cover - depende del entorno gráfico
            self._click_through = None
            self._apply_window_flags()
            self.show()

    def reapply_passthrough(self) -> None:
        """Reaplica el estado click-through tras ocultar/mostrar la ventana."""
        if self.passthrough:
            self._apply_click_through()

    def set_passthrough(self, enabled: bool) -> None:
        """Activa/desactiva el modo 'pasar clics' (las anotaciones siguen visibles)."""
        if enabled == self.passthrough:
            return
        self.passthrough = enabled
        self._commit_editor()
        self.current = None
        self._apply_click_through()
        self.show()
        self.raise_()
        if not enabled:
            self.activateWindow()
            self.setFocus(Qt.OtherFocusReason)
        self._update_cursor()
        self.update()
        self.state_changed.emit()

    def toggle_passthrough(self) -> None:
        self.set_passthrough(not self.passthrough)

    def _update_cursor(self) -> None:
        if self.tool is Tool.ERASER:
            self.setCursor(Qt.PointingHandCursor)
        elif self.tool is Tool.TEXT:
            self.setCursor(Qt.IBeamCursor)
        else:
            self.setCursor(Qt.CrossCursor)

    # ----------------------------------------------------- estado / opciones
    def set_tool(self, tool: Tool) -> None:
        self._commit_editor()
        self.tool = tool
        if tool is not Tool.LASER:
            self._laser_timer.stop()
            self._laser.clear()
        if self.passthrough:
            self.set_passthrough(False)
        self._update_cursor()
        self.update()
        self.state_changed.emit()

    def set_color(self, color: QColor) -> None:
        self.color = QColor(color)
        if self._editor is not None:
            self._apply_editor_style(self._editor)
            if self._editor_annotation is not None:
                self._editor_annotation.color = QColor(self.color)
        self.state_changed.emit()

    def set_width(self, width: int) -> None:
        self.width = max(1, int(width))
        if self._editor is not None and self._editor_annotation is not None:
            self._editor_annotation.width = self.width
            self._editor.setFont(self._editor_annotation.font())
        self.state_changed.emit()

    def set_filled(self, filled: bool) -> None:
        self.filled = bool(filled)
        self.state_changed.emit()

    def cycle_board(self) -> None:
        index = (BOARD_MODES.index(self.board_mode) + 1) % len(BOARD_MODES)
        self.board_mode = BOARD_MODES[index]
        self._invalidate_cache()
        if self.board_mode != "off":
            self.set_passthrough(False)
        self.update()
        self.state_changed.emit()

    # ---------------------------------------------------------- histórico
    def _snapshot(self) -> None:
        self._undo_history.append(list(self.items))
        if len(self._undo_history) > MAX_HISTORY:
            self._undo_history.pop(0)
        self._redo_history.clear()

    def _push(self, annotation: Annotation) -> None:
        self._snapshot()
        self.items.append(annotation)
        self._invalidate_cache()
        self.update()
        self.state_changed.emit()

    def undo(self) -> None:
        if not self._undo_history:
            return
        self._redo_history.append(list(self.items))
        self.items = self._undo_history.pop()
        self._invalidate_cache()
        self.update()
        self.state_changed.emit()

    def redo(self) -> None:
        if not self._redo_history:
            return
        self._undo_history.append(list(self.items))
        self.items = self._redo_history.pop()
        self._invalidate_cache()
        self.update()
        self.state_changed.emit()

    def clear(self) -> None:
        if self.items:
            self._snapshot()
            self.items = []
            self._invalidate_cache()
            self.update()
            self.state_changed.emit()

    # ------------------------------------------------------------- dibujado
    def _invalidate_cache(self) -> None:
        self._cache_dirty = True

    def resizeEvent(self, event) -> None:  # noqa: N802
        self._invalidate_cache()
        super().resizeEvent(event)

    def _paint_board(self, painter: QPainter, rect: QRectF) -> None:
        if self.board_mode == "off":
            return
        painter.fillRect(rect, BOARD_COLORS[self.board_mode])
        dot_color = BOARD_DOT_COLORS.get(self.board_mode)
        if dot_color is None:
            return
        step = 28
        painter.save()
        painter.setPen(Qt.NoPen)
        painter.setBrush(dot_color)
        start_x = int(rect.left() // step) * step + step // 2
        start_y = int(rect.top() // step) * step + step // 2
        end_x = int(rect.right())
        end_y = int(rect.bottom())
        for y in range(start_y, end_y, step):
            for x in range(start_x, end_x, step):
                painter.drawEllipse(QPointF(x, y), 1.1, 1.1)
        painter.restore()

    def _ensure_cache(self) -> QPixmap:
        dpr = max(1.0, self.devicePixelRatioF())
        target_size = (self.size() * dpr)
        if (
            not self._cache_dirty
            and self._cache is not None
            and self._cache.size() == target_size
        ):
            return self._cache

        pixmap = QPixmap(target_size)
        pixmap.setDevicePixelRatio(dpr)
        pixmap.fill(Qt.transparent)

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.TextAntialiasing, True)
        if self.board_mode == "off":
            painter.fillRect(QRectF(self.rect()), CANVAS_FILL)
        else:
            self._paint_board(painter, QRectF(self.rect()))
        for item in self.items:
            item.draw(painter)
        painter.end()

        self._cache = pixmap
        self._cache_dirty = False
        return pixmap

    def paintEvent(self, event) -> None:  # noqa: N802 (API de Qt)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.TextAntialiasing, True)

        cache = self._ensure_cache()
        painter.setCompositionMode(QPainter.CompositionMode_Source)
        painter.drawPixmap(0, 0, cache)
        painter.setCompositionMode(QPainter.CompositionMode_SourceOver)

        if self.current is not None:
            self.current.draw(painter)
        self._draw_laser(painter)

    def render_annotations(self, painter: QPainter) -> None:
        for item in self.items:
            item.draw(painter)
        if self.current is not None:
            self.current.draw(painter)

    def _draw_laser(self, painter: QPainter) -> None:
        if not self._laser:
            return
        now = time.monotonic()
        painter.save()
        base_color = QColor(WARM)
        if len(self._laser) >= 2:
            for idx in range(1, len(self._laser)):
                p0, _ = self._laser[idx - 1]
                p1, t1 = self._laser[idx]
                age = (now - t1) / LASER_LIFETIME
                if age >= 1.0:
                    continue
                fade = 1.0 - age
                glow_color = QColor(
                    base_color.red(),
                    base_color.green(),
                    base_color.blue(),
                    int(90 * fade),
                )
                glow_pen = QPen(glow_color, max(6.0, self.width * 2.6 * fade))
                glow_pen.setCapStyle(Qt.RoundCap)
                painter.setPen(glow_pen)
                painter.drawLine(p0, p1)

                core_pen = QPen(
                    QColor(255, 220, 190, int(230 * fade)),
                    max(2.0, self.width * 0.9 * fade),
                )
                core_pen.setCapStyle(Qt.RoundCap)
                painter.setPen(core_pen)
                painter.drawLine(p0, p1)

        head, head_time = self._laser[-1]
        head_age = (now - head_time) / LASER_LIFETIME
        if head_age < 1.0:
            fade = 1.0 - head_age
            radius = max(4.0, self.width * 1.4)
            painter.setPen(Qt.NoPen)
            painter.setBrush(
                QColor(base_color.red(), base_color.green(), base_color.blue(), int(95 * fade))
            )
            painter.drawEllipse(head, radius * 2.2, radius * 2.2)
            painter.setBrush(QColor(255, 238, 220, int(245 * fade)))
            painter.drawEllipse(head, radius * 0.85, radius * 0.85)
        painter.restore()

    def _tick_laser(self) -> None:
        now = time.monotonic()
        self._laser = [p for p in self._laser if now - p[1] < LASER_LIFETIME]
        if not self._laser:
            self._laser_timer.stop()
        if self.tool is Tool.LASER:
            self.update()

    # ----------------------------------------------------------- mouse/teclas
    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() != Qt.LeftButton:
            return
        position = QPointF(event.position())
        self._commit_editor()
        if self.tool is Tool.ERASER:
            self._erase_at(position)
            return
        if self.tool is Tool.LASER:
            self._laser.append((position, time.monotonic()))
            if not self._laser_timer.isActive():
                self._laser_timer.start()
            self.update()
            return
        if self.tool is Tool.TEXT:
            self._start_editor(position)
            return

        points = (
            [position]
            if self.tool in (Tool.PEN, Tool.HIGHLIGHTER)
            else [position, position]
        )
        self.current = Annotation(
            tool=self.tool,
            color=QColor(self.color),
            width=self.width,
            points=points,
            filled=self.filled,
        )
        self.update()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        position = QPointF(event.position())
        if self.tool is Tool.LASER:
            self._laser.append((position, time.monotonic()))
            if not self._laser_timer.isActive():
                self._laser_timer.start()
            self.update()
            return
        if not (event.buttons() & Qt.LeftButton):
            return
        if self.tool is Tool.ERASER:
            self._erase_at(position)
            return
        if self.current is None:
            return
        if self.current.tool in (Tool.PEN, Tool.HIGHLIGHTER):
            if (position - self.current.points[-1]).manhattanLength() >= MIN_POINT_DELTA:
                self.current.append_point(position)
                self.update()
        else:
            if event.modifiers() & Qt.ShiftModifier:
                position = _constrain_point(self.current.start, position, self.current.tool)
            self.current.points[-1] = position
            self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() != Qt.LeftButton or self.current is None:
            return
        annotation = self.current
        self.current = None
        if annotation.tool in (Tool.PEN, Tool.HIGHLIGHTER):
            if annotation.points:
                self._push(annotation)
        elif (annotation.end - annotation.start).manhattanLength() > 3:
            self._push(annotation)
        self.update()

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        if event.key() == Qt.Key_Escape:
            if self._editor is not None:
                self._cancel_editor()
            else:
                self.set_passthrough(True)
            return
        super().keyPressEvent(event)

    def _erase_at(self, position: QPointF) -> None:
        for index in range(len(self.items) - 1, -1, -1):
            if self.items[index].hits(position):
                self._snapshot()
                self.items.pop(index)
                self._invalidate_cache()
                self.update()
                self.state_changed.emit()
                return

    # ---------------------------------------------------------------- texto
    def _apply_editor_style(self, editor: QLineEdit) -> None:
        color = self.color.name()
        editor.setStyleSheet(
            f"QLineEdit {{ background: {SURFACE}; border: 1px solid {ACCENT};"
            f" border-radius: 8px; color: {color}; padding: 4px 8px; }}"
        )

    def _start_editor(self, position: QPointF) -> None:
        annotation = Annotation(
            tool=Tool.TEXT, color=QColor(self.color), width=self.width, points=[position]
        )
        editor = QLineEdit(self)
        editor.setFont(annotation.font())
        editor.setPlaceholderText("Escribe y pulsa Enter…")
        self._apply_editor_style(editor)
        editor.setMinimumWidth(240)
        editor.adjustSize()

        bounds = self.rect()
        x = max(8, min(int(position.x()), max(8, bounds.width() - editor.width() - 8)))
        y = max(8, min(int(position.y()), max(8, bounds.height() - editor.height() - 8)))
        annotation.points[0] = QPointF(x, y)
        editor.move(QPoint(x, y))
        editor.returnPressed.connect(self._commit_editor)
        editor.show()
        editor.setFocus(Qt.OtherFocusReason)
        self._editor = editor
        self._editor_annotation = annotation
        self.editing_changed.emit(True)

    def _commit_editor(self) -> None:
        editor, self._editor = self._editor, None
        annotation, self._editor_annotation = self._editor_annotation, None
        if editor is None:
            return
        text = editor.text().strip()
        editor.deleteLater()
        self.editing_changed.emit(False)
        if text and annotation is not None:
            annotation.text = text
            self._push(annotation)

    def _cancel_editor(self) -> None:
        editor, self._editor = self._editor, None
        self._editor_annotation = None
        if editor is not None:
            editor.deleteLater()
            self.editing_changed.emit(False)
        self.update()

    # ------------------------------------------------------------- captura
    def grab_screenshot(self) -> QImage:
        """Compone la pantalla real con las anotaciones dibujadas encima."""
        geometry = virtual_geometry()
        dpr = max((s.devicePixelRatio() for s in QGuiApplication.screens()), default=1.0)
        image = QImage(geometry.size() * dpr, QImage.Format_ARGB32)
        image.setDevicePixelRatio(dpr)
        image.fill(QColor(BG))

        painter = QPainter(image)
        for screen in QGuiApplication.screens():
            pixmap = screen.grabWindow(0)
            target_rect = QRectF(
                QPointF(screen.geometry().topLeft() - geometry.topLeft()),
                QSizeF(screen.geometry().size()),
            )
            painter.drawPixmap(target_rect, pixmap, QRectF(pixmap.rect()))
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.TextAntialiasing, True)
        painter.translate(-geometry.topLeft())
        if self.board_mode != "off":
            self._paint_board(painter, QRectF(geometry))
        self.render_annotations(painter)
        painter.end()
        return image

    def save_screenshot(self, directory: Path) -> Path:
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"screenmarker-{time.strftime('%Y%m%d-%H%M%S')}.png"
        image = self.grab_screenshot()
        image.save(str(path), "PNG")
        QGuiApplication.clipboard().setImage(image)
        return path
