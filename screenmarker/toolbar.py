"""Barra de herramientas flotante de ScreenMarker."""

from __future__ import annotations

import sys

from PySide6.QtCore import QEasingCurve, QPoint, QPropertyAnimation, QSize, Qt, Signal
from PySide6.QtGui import QColor, QGuiApplication, QMouseEvent, QPainter
from PySide6.QtWidgets import (
    QButtonGroup,
    QColorDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLayout,
    QLayout,
    QPushButton,
    QSlider,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .model import TOOL_LABELS, Tool
from .theme import (
    BG,
    BORDER,
    PALETTE,
    TEXT,
    build_stylesheet,
    heading_font,
    make_icon,
    make_mini_pencil_icon,
    mono_font,
)

TOOL_ORDER = [
    (Tool.PEN, "Lápiz", "P"),
    (Tool.HIGHLIGHTER, "Resalt.", "H"),
    (Tool.LINE, "Línea", "L"),
    (Tool.ARROW, "Flecha", "A"),
    (Tool.RECT, "Rect.", "R"),
    (Tool.ELLIPSE, "Elipse", "E"),
    (Tool.TEXT, "Texto", "T"),
    (Tool.ERASER, "Borrar", "X"),
    (Tool.LASER, "Láser", "G"),
]


class _StrokePreview(QWidget):
    """Muestra en tiempo real el color y grosor del trazo activo."""

    def __init__(self, color: QColor, width: int = 4, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._color = QColor(color)
        self._width = width
        self.setFixedSize(26, 24)
        self.setToolTip("Vista previa del trazo")

    def set_stroke(self, color: QColor, width: int) -> None:
        self._color = QColor(color)
        self._width = max(1, width)
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        rect = self.rect().adjusted(1, 1, -1, -1)
        painter.setPen(QColor(BORDER))
        painter.setBrush(QColor(BG))
        painter.drawRoundedRect(rect, 6, 6)

        diameter = max(3.0, min(16.0, 2.0 + self._width * 0.58))
        painter.setPen(Qt.NoPen)
        painter.setBrush(self._color)
        painter.drawEllipse(self.rect().center(), diameter / 2.0, diameter / 2.0)


class _MiniPencilButton(QPushButton):
    """Icono flotante de lápiz que restaura la barra al hacer clic o permite moverla."""

    def __init__(self, window: QWidget, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._window = window
        self._press_global: QPoint | None = None
        self._drag_offset: QPoint | None = None
        self._dragged = False
        self.setObjectName("miniBtn")
        self.setFixedSize(46, 46)
        self.setIconSize(QSize(26, 26))
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("ScreenMarker · Clic para abrir herramientas (arrastra para mover)")

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.LeftButton:
            pos = event.globalPosition().toPoint()
            self._press_global = pos
            self._drag_offset = pos - self._window.pos()
            self._dragged = False
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if (
            self._drag_offset is not None
            and self._press_global is not None
            and event.buttons() & Qt.LeftButton
        ):
            pos = event.globalPosition().toPoint()
            if (pos - self._press_global).manhattanLength() > 5:
                self._dragged = True
            if self._dragged:
                self._window.move(pos - self._drag_offset)
                return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        was_dragged = self._dragged
        self._press_global = None
        self._drag_offset = None
        self._dragged = False
        if was_dragged:
            self.setDown(False)
            event.accept()
            return
        super().mouseReleaseEvent(event)


class Toolbar(QWidget):
    """Panel flotante con las herramientas, colores y acciones."""

    tool_selected = Signal(object)
    color_selected = Signal(QColor)
    width_selected = Signal(int)
    filled_toggled = Signal(bool)
    undo_requested = Signal()
    redo_requested = Signal()
    clear_requested = Signal()
    board_requested = Signal()
    screenshot_requested = Signal()
    passthrough_requested = Signal()
    hide_requested = Signal()
    quit_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("ScreenMarker · Herramientas")
        flags = Qt.Window | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        if sys.platform.startswith("linux"):
            # KWin y otros gestores ocultan las ventanas de utilidad cuando la
            # aplicación deja de estar activa: al ignorar el gestor la barra
            # permanece siempre visible sobre las demás ventanas.
            flags |= Qt.X11BypassWindowManagerHint
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setStyleSheet(build_stylesheet())
        self._drag_offset: QPoint | None = None
        self._collapsed = False
        self._current_color = QColor(PALETTE[0])
        self._current_width = 4
        self._pos_anim: QPropertyAnimation | None = None
        self._build()

    # ------------------------------------------------------------ interfaz
    def _build(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSizeConstraint(QLayout.SetFixedSize)

        self.panel = QWidget(self)
        self.panel.setObjectName("panel")
        self.panel.setFixedWidth(278)
        outer.addWidget(self.panel)

        self.mini_button = _MiniPencilButton(self, self)
        self.mini_button.setIcon(make_mini_pencil_icon(self._current_color, size=26))
        self.mini_button.setProperty("passthrough", False)
        self.mini_button.clicked.connect(self.toggle_collapsed)
        self.mini_button.hide()
        outer.addWidget(self.mini_button)

        layout = QVBoxLayout(self.panel)
        layout.setContentsMargins(10, 9, 10, 10)
        layout.setSpacing(8)

        # Cabecera
        header = QHBoxLayout()
        header.setSpacing(6)

        logo = QLabel()
        logo.setPixmap(make_icon("logo", size=18).pixmap(18, 18))
        header.addWidget(logo)

        title = QLabel("ScreenMarker")
        title.setObjectName("title")
        title.setFont(heading_font(12, bold=True))
        header.addWidget(title)
        header.addStretch(1)

        self.mode_badge = QLabel("DIBUJO")
        self.mode_badge.setObjectName("modeBadge")
        self.mode_badge.setFont(mono_font(8, bold=True))
        self.mode_badge.setProperty("passthrough", False)
        header.addWidget(self.mode_badge)

        self.collapse_button = QPushButton()
        self.collapse_button.setObjectName("headerBtn")
        self.collapse_button.setIcon(make_icon("collapse", size=14))
        self.collapse_button.setIconSize(QSize(14, 14))
        self.collapse_button.setFixedSize(24, 24)
        self.collapse_button.setToolTip("Minimizar a icono de lápiz")
        self.collapse_button.clicked.connect(self.toggle_collapsed)
        header.addWidget(self.collapse_button)

        close = QPushButton()
        close.setObjectName("dangerBtn")
        close.setIcon(make_icon("close", size=14))
        close.setIconSize(QSize(14, 14))
        close.setFixedSize(24, 24)
        close.setToolTip("Salir (Ctrl+Alt+Q)")
        close.clicked.connect(self.quit_requested.emit)
        header.addWidget(close)
        layout.addLayout(header)

        self.body = QWidget(self.panel)
        body_layout = QVBoxLayout(self.body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(8)
        layout.addWidget(self.body)

        # Tarjeta 1: Herramientas
        tools_card = self._make_card()
        tools_wrap = QVBoxLayout(tools_card)
        tools_wrap.setContentsMargins(8, 7, 8, 8)
        tools_wrap.setSpacing(6)
        tools_wrap.addWidget(self._section_label("HERRAMIENTAS"))

        tools = QGridLayout()
        tools.setSpacing(5)
        self.tool_group = QButtonGroup(self)
        self.tool_group.setExclusive(True)
        for index, (tool, short_label, key) in enumerate(TOOL_ORDER):
            button = QToolButton()
            button.setObjectName("toolBtn")
            button.setCheckable(True)
            button.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
            button.setIcon(make_icon(tool.value, size=17))
            button.setIconSize(QSize(17, 17))
            button.setText(short_label)
            button.setFixedHeight(44)
            button.setMinimumWidth(68)
            button.setToolTip(f"{TOOL_LABELS[tool]} ({key})")
            button.clicked.connect(lambda _=False, t=tool: self.tool_selected.emit(t))
            self.tool_group.addButton(button, index)
            tools.addWidget(button, index // 3, index % 3)
        self.tool_group.button(0).setChecked(True)
        tools_wrap.addLayout(tools)
        body_layout.addWidget(tools_card)

        # Tarjeta 2: Color & Trazo
        style_card = self._make_card()
        style_wrap = QVBoxLayout(style_card)
        style_wrap.setContentsMargins(8, 7, 8, 8)
        style_wrap.setSpacing(7)
        style_wrap.addWidget(self._section_label("COLOR Y TRAZO"))

        colors_row = QHBoxLayout()
        colors_row.setSpacing(4)
        self.color_group = QButtonGroup(self)
        self.color_group.setExclusive(True)
        for index, name in enumerate(PALETTE):
            swatch = QPushButton()
            swatch.setCheckable(True)
            swatch.setFixedSize(22, 22)
            swatch.setStyleSheet(self._swatch_style(name))
            swatch.setToolTip(f"Color {name} ({index + 1})")
            swatch.clicked.connect(
                lambda _=False, c=name: self.color_selected.emit(QColor(c))
            )
            self.color_group.addButton(swatch, index)
            colors_row.addWidget(swatch)

        self.custom_color_button = QPushButton("+")
        self.custom_color_button.setObjectName("customColorBtn")
        self.custom_color_button.setFixedSize(22, 22)
        self.custom_color_button.setToolTip("Elegir color personalizado…")
        self.custom_color_button.clicked.connect(self._pick_color)
        colors_row.addWidget(self.custom_color_button)
        style_wrap.addLayout(colors_row)

        width_row = QHBoxLayout()
        width_row.setSpacing(6)
        self.stroke_preview = _StrokePreview(self._current_color, self._current_width)
        width_row.addWidget(self.stroke_preview)

        self.width_slider = QSlider(Qt.Horizontal)
        self.width_slider.setRange(1, 24)
        self.width_slider.setValue(4)
        self.width_slider.setToolTip("Grosor del trazo ([ / ])")
        self.width_slider.valueChanged.connect(self._on_width_changed)
        width_row.addWidget(self.width_slider, 1)

        self.width_value = QLabel("4px")
        self.width_value.setObjectName("monoValue")
        self.width_value.setFixedWidth(36)
        self.width_value.setAlignment(Qt.AlignCenter)
        width_row.addWidget(self.width_value)
        style_wrap.addLayout(width_row)

        self.fill_button = QPushButton("Relleno de figuras")
        self.fill_button.setCheckable(True)
        self.fill_button.setIcon(make_icon("fill", size=14))
        self.fill_button.setIconSize(QSize(14, 14))
        self.fill_button.setToolTip("Rellenar rectángulos y elipses (F)")
        self.fill_button.toggled.connect(self.filled_toggled.emit)
        style_wrap.addWidget(self.fill_button)
        body_layout.addWidget(style_card)

        # Tarjeta 3: Acciones
        actions_card = self._make_card()
        actions_wrap = QVBoxLayout(actions_card)
        actions_wrap.setContentsMargins(8, 7, 8, 8)
        actions_wrap.setSpacing(6)
        actions_wrap.addWidget(self._section_label("ACCIONES"))

        actions_top = QHBoxLayout()
        actions_top.setSpacing(5)
        self.undo_button = self._action_btn(
            "Deshacer", "undo", "Deshacer (Ctrl+Z)", self.undo_requested
        )
        self.redo_button = self._action_btn(
            "Rehacer", "redo", "Rehacer (Ctrl+Y)", self.redo_requested
        )
        self.clear_button = self._action_btn(
            "Limpiar", "clear", "Limpiar todo (Ctrl+Alt+C)", self.clear_requested
        )
        self.clear_button.setObjectName("clearBtn")
        actions_top.addWidget(self.undo_button, 1)
        actions_top.addWidget(self.redo_button, 1)
        actions_top.addWidget(self.clear_button, 1)
        actions_wrap.addLayout(actions_top)

        actions_mid = QHBoxLayout()
        actions_mid.setSpacing(5)
        self.board_button = self._action_btn(
            "Pizarra", "board", "Alternar pizarra (B)", self.board_requested
        )
        self.screenshot_button = self._action_btn(
            "Captura", "screenshot", "Guardar captura (Ctrl+Alt+S)", self.screenshot_requested
        )
        actions_mid.addWidget(self.board_button, 1)
        actions_mid.addWidget(self.screenshot_button, 1)
        actions_wrap.addLayout(actions_mid)

        self.passthrough_button = QPushButton("Pasar clics · Ctrl+Alt+D")
        self.passthrough_button.setObjectName("passthroughBtn")
        self.passthrough_button.setCheckable(True)
        self.passthrough_button.setIcon(make_icon("passthrough", size=15))
        self.passthrough_button.setIconSize(QSize(15, 15))
        self.passthrough_button.setToolTip(
            "Deja de capturar el mouse para usar la aplicación de abajo.\n"
            "Las anotaciones siguen visibles."
        )
        self.passthrough_button.clicked.connect(self.passthrough_requested.emit)
        actions_wrap.addWidget(self.passthrough_button)
        body_layout.addWidget(actions_card)

        self.status = QLabel("Modo dibujo · Lápiz")
        self.status.setObjectName("status")
        self.status.setWordWrap(True)
        body_layout.addWidget(self.status)

        self.color_group.button(0).setChecked(True)
        self.adjustSize()

    def _make_card(self) -> QFrame:
        card = QFrame(self.body)
        card.setObjectName("card")
        return card

    def _section_label(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("sectionLabel")
        return label

    def _action_btn(self, label: str, icon_name: str, tooltip: str, signal) -> QPushButton:
        button = QPushButton(label)
        button.setObjectName("actionBtn")
        button.setIcon(make_icon(icon_name, size=13))
        button.setIconSize(QSize(13, 13))
        button.setToolTip(tooltip)
        button.clicked.connect(signal.emit)
        return button

    @staticmethod
    def _swatch_style(color_hex: str) -> str:
        return (
            f"QPushButton {{ background: {color_hex};"
            f" border: 1px solid rgba(237, 237, 237, 50); border-radius: 7px; padding: 0px; }}"
            f"QPushButton:hover {{ border: 1px solid {TEXT}; }}"
            f"QPushButton:checked {{ border: 2px solid {TEXT}; }}"
        )

    def _on_width_changed(self, value: int) -> None:
        self._current_width = value
        self.width_value.setText(f"{value}px")
        self.stroke_preview.set_stroke(self._current_color, value)
        self.width_selected.emit(value)

    def _pick_color(self) -> None:
        color = QColorDialog.getColor(
            self._current_color, parent=self, title="Elige un color"
        )
        if color.isValid():
            for button in self.color_group.buttons():
                button.setChecked(False)
            self.color_selected.emit(color)

    # ------------------------------------------------------------- estado
    def _active_screen_geometry(self):
        screen = (
            QGuiApplication.screenAt(self.frameGeometry().center())
            or QGuiApplication.primaryScreen()
        )
        return screen.availableGeometry() if screen is not None else None

    def _animate_to(self, target: QPoint) -> None:
        if not self.isVisible():
            self.move(target)
            return
        if self._pos_anim is not None:
            self._pos_anim.stop()
        anim = QPropertyAnimation(self, b"pos", self)
        anim.setDuration(140)
        anim.setStartValue(self.pos())
        anim.setEndValue(target)
        anim.setEasingCurve(QEasingCurve.OutCubic)
        self._pos_anim = anim
        anim.start()

    def toggle_collapsed(self) -> None:
        self._collapsed = not self._collapsed
        avail = self._active_screen_geometry()

        if self._collapsed:
            start_pos = QPoint(self.x() + self.width() - 46, self.y())
            self.panel.setVisible(False)
            self.mini_button.setVisible(True)
            self.layout().activate()
            self.adjustSize()
            if avail is not None:
                self.move(start_pos)
                target = QPoint(avail.right() - self.width() - 20, avail.top() + 20)
                self._animate_to(target)
        else:
            anchor_right = self.x() + self.width()
            anchor_y = self.y()
            self.mini_button.setVisible(False)
            self.panel.setVisible(True)
            self.layout().activate()
            self.adjustSize()
            x = anchor_right - self.width()
            y = anchor_y
            if avail is not None:
                x = max(avail.left() + 8, min(x, avail.right() - self.width() - 8))
                y = max(avail.top() + 8, min(y, avail.bottom() - self.height() - 8))
            self.move(x, y)

    def sync(
        self,
        tool: Tool,
        color: QColor,
        passthrough: bool,
        board_mode: str,
        can_undo: bool = True,
        can_redo: bool = True,
    ) -> None:
        for index, (candidate, _, _) in enumerate(TOOL_ORDER):
            if candidate is tool:
                self.tool_group.button(index).setChecked(True)

        self._current_color = QColor(color)
        self.stroke_preview.set_stroke(self._current_color, self._current_width)
        self.mini_button.setIcon(make_mini_pencil_icon(self._current_color, size=26))
        self.mini_button.setProperty("passthrough", passthrough)
        self.mini_button.style().unpolish(self.mini_button)
        self.mini_button.style().polish(self.mini_button)

        matched = False
        for index, name in enumerate(PALETTE):
            is_match = QColor(name) == self._current_color
            if is_match:
                self.color_group.button(index).setChecked(True)
                matched = True
        if not matched:
            self.color_group.setExclusive(False)
            for button in self.color_group.buttons():
                button.setChecked(False)
            self.color_group.setExclusive(True)

        self.passthrough_button.setChecked(passthrough)
        self.passthrough_button.setText(
            "Volver a dibujar · Ctrl+Alt+D" if passthrough else "Pasar clics · Ctrl+Alt+D"
        )
        self.mode_badge.setText("PASAR" if passthrough else "DIBUJO")
        self.mode_badge.setProperty("passthrough", passthrough)
        self.mode_badge.style().unpolish(self.mode_badge)
        self.mode_badge.style().polish(self.mode_badge)

        board_labels = {"off": "Pizarra", "dark": "Piz: Osc.", "light": "Piz: Cla."}
        self.board_button.setText(board_labels.get(board_mode, "Pizarra"))
        self.board_button.setProperty("active", board_mode != "off")
        self.board_button.style().unpolish(self.board_button)
        self.board_button.style().polish(self.board_button)

        self.undo_button.setEnabled(can_undo)
        self.redo_button.setEnabled(can_redo)

        modo = "Pasar clics" if passthrough else "Modo dibujo"
        pizarra = {"off": "", "dark": " · Piz. oscura", "light": " · Piz. clara"}
        self.status.setText(
            f"{modo} · {TOOL_LABELS[tool]} · {color.name().upper()}{pizarra[board_mode]}"
        )

    # -------------------------------------------------------------- arrastre
    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.LeftButton:
            self._drag_offset = event.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self._drag_offset is not None and event.buttons() & Qt.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_offset)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        self._drag_offset = None
