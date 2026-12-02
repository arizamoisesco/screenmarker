"""Tokens de diseño, estilos y generación de iconos vectoriales para ScreenMarker."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QIcon,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
)

# ------------------------------------------------------------- Design System
BG = "#0F1115"
SURFACE = "#1A1D24"
SURFACE_ALT = "#222631"
BORDER = "#2A2E38"
BORDER_STRONG = "#383E4C"

ACCENT = "#2D7DFF"
ACCENT_HOVER = "#478EFF"
ACCENT_SOFT = "rgba(45, 125, 255, 0.20)"

WARM = "#FF8A4C"
WARM_SOFT = "rgba(255, 138, 76, 0.16)"

TEXT = "#EDEDED"
TEXT_MUTED = "#8B93A6"

DANGER = "#E5484D"
DANGER_SOFT = "rgba(229, 72, 77, 0.20)"

HEADING_FONT_CSS = '"Space Grotesk", "Segoe UI", "Ubuntu", sans-serif'
MONO_FONT_CSS = '"JetBrains Mono", "Cascadia Mono", "Consolas", monospace'

PALETTE = [
    "#FF8A4C",  # 1: Naranja cálido (marca)
    "#2D7DFF",  # 2: Azul eléctrico (marca)
    "#FF4D6A",  # 3: Coral intenso
    "#F5C451",  # 4: Ámbar dorado
    "#34C77B",  # 5: Verde esmeralda
    "#A78BFA",  # 6: Violeta suave
    "#EDEDED",  # 7: Blanco roto (marca)
    "#0F1115",  # 8: Tinta oscura (base)
]


def heading_font(size: int = 12, bold: bool = True) -> QFont:
    font = QFont()
    font.setFamilies(["Space Grotesk", "Segoe UI", "Ubuntu", "sans-serif"])
    font.setPointSize(size)
    font.setBold(bold)
    return font


def mono_font(size: int = 10, bold: bool = False) -> QFont:
    font = QFont()
    font.setFamilies(["JetBrains Mono", "Cascadia Mono", "Consolas", "monospace"])
    font.setPointSize(size)
    font.setBold(bold)
    return font


def build_stylesheet() -> str:
    return f"""
QWidget#panel {{
    background: rgba(15, 17, 21, 246);
    border: 1px solid {BORDER};
    border-radius: 10px;
}}
QFrame#card {{
    background: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: 8px;
}}
QFrame#separator {{
    background: {BORDER};
    max-height: 1px;
    min-height: 1px;
    border: none;
}}
QLabel {{
    color: {TEXT};
    font-family: {HEADING_FONT_CSS};
    font-size: 11px;
    background: transparent;
}}
QLabel#title {{
    color: {TEXT};
    font-family: {HEADING_FONT_CSS};
    font-weight: 700;
    font-size: 13px;
    letter-spacing: 0.2px;
}}
QLabel#sectionLabel {{
    color: {TEXT_MUTED};
    font-family: {MONO_FONT_CSS};
    font-size: 9px;
    font-weight: 600;
    letter-spacing: 0.8px;
}}
QLabel#monoValue {{
    color: {TEXT};
    font-family: {MONO_FONT_CSS};
    font-size: 10px;
    font-weight: 600;
    background: {BG};
    border: 1px solid {BORDER};
    border-radius: 6px;
    padding: 2px 6px;
}}
QLabel#modeBadge {{
    color: {ACCENT};
    font-family: {MONO_FONT_CSS};
    font-size: 9px;
    font-weight: 700;
    background: {ACCENT_SOFT};
    border: 1px solid {ACCENT};
    border-radius: 6px;
    padding: 2px 6px;
}}
QLabel#modeBadge[passthrough="true"] {{
    color: {WARM};
    background: {WARM_SOFT};
    border: 1px solid {WARM};
}}
QLabel#status {{
    color: {TEXT_MUTED};
    font-family: {MONO_FONT_CSS};
    font-size: 10px;
    padding: 2px 2px;
}}
QToolButton#toolBtn {{
    color: {TEXT_MUTED};
    background: {BG};
    border: 1px solid {BORDER};
    border-radius: 8px;
    padding: 5px 4px;
    font-family: {MONO_FONT_CSS};
    font-size: 9px;
    font-weight: 500;
}}
QToolButton#toolBtn:hover {{
    color: {TEXT};
    background: {SURFACE_ALT};
    border-color: {BORDER_STRONG};
}}
QToolButton#toolBtn:checked {{
    color: {TEXT};
    background: {ACCENT_SOFT};
    border: 1px solid {ACCENT};
    font-weight: 700;
}}
QPushButton {{
    color: {TEXT};
    background: {BG};
    border: 1px solid {BORDER};
    border-radius: 8px;
    padding: 6px 10px;
    font-family: {HEADING_FONT_CSS};
    font-size: 11px;
    font-weight: 500;
}}
QPushButton:hover {{
    background: {SURFACE_ALT};
    border-color: {BORDER_STRONG};
}}
QPushButton:pressed {{
    background: {SURFACE};
}}
QPushButton:checked {{
    color: {TEXT};
    background: {ACCENT_SOFT};
    border: 1px solid {ACCENT};
    font-weight: 600;
}}
QPushButton#headerBtn {{
    background: transparent;
    border: 1px solid transparent;
    border-radius: 8px;
    padding: 0px;
}}
QPushButton#headerBtn:hover {{
    background: {SURFACE_ALT};
    border-color: {BORDER};
}}
QPushButton#dangerBtn {{
    background: transparent;
    border: 1px solid transparent;
    border-radius: 8px;
    padding: 0px;
}}
QPushButton#dangerBtn:hover {{
    background: {DANGER_SOFT};
    border-color: {DANGER};
}}
QPushButton#actionBtn {{
    color: {TEXT};
    background: {BG};
    border: 1px solid {BORDER};
    border-radius: 8px;
    padding: 6px 8px;
    font-family: {MONO_FONT_CSS};
    font-size: 10px;
}}
QPushButton#actionBtn:hover {{
    background: {SURFACE_ALT};
    border-color: {BORDER_STRONG};
}}
QPushButton#actionBtn[active="true"] {{
    color: {TEXT};
    background: {ACCENT_SOFT};
    border-color: {ACCENT};
}}
QPushButton#actionBtn:disabled {{
    color: #4D5363;
    background: #0C0E11;
    border-color: #1F232B;
}}
QPushButton#clearBtn:hover {{
    background: {DANGER_SOFT};
    border-color: {DANGER};
    color: {TEXT};
}}
QPushButton#passthroughBtn {{
    color: {TEXT};
    background: {ACCENT};
    border: 1px solid {ACCENT_HOVER};
    border-radius: 8px;
    padding: 7px 10px;
    font-family: {HEADING_FONT_CSS};
    font-size: 11px;
    font-weight: 600;
}}
QPushButton#passthroughBtn:hover {{
    background: {ACCENT_HOVER};
}}
QPushButton#passthroughBtn:checked {{
    color: {WARM};
    background: {WARM_SOFT};
    border: 1px solid {WARM};
    font-weight: 700;
}}
QPushButton#customColorBtn {{
    color: {TEXT_MUTED};
    background: {BG};
    border: 1px dashed {BORDER_STRONG};
    border-radius: 8px;
    padding: 0px;
    font-family: {MONO_FONT_CSS};
    font-size: 12px;
    font-weight: 700;
}}
QPushButton#customColorBtn:hover {{
    color: {TEXT};
    background: {SURFACE_ALT};
    border: 1px solid {ACCENT};
}}
QPushButton#miniBtn {{
    background: rgba(15, 17, 21, 246);
    border: 1.5px solid {ACCENT};
    border-radius: 10px;
    padding: 0px;
}}
QPushButton#miniBtn:hover {{
    background: {SURFACE};
    border: 1.5px solid {ACCENT_HOVER};
}}
QPushButton#miniBtn[passthrough="true"] {{
    border: 1.5px solid {WARM};
}}
QPushButton#miniBtn[passthrough="true"]:hover {{
    background: {SURFACE};
    border: 1.5px solid {WARM};
}}
QSlider::groove:horizontal {{
    height: 5px;
    background: {BG};
    border: 1px solid {BORDER};
    border-radius: 3px;
}}
QSlider::sub-page:horizontal {{
    background: {ACCENT};
    border-radius: 3px;
}}
QSlider::handle:horizontal {{
    background: {TEXT};
    border: 2px solid {ACCENT};
    width: 12px;
    height: 12px;
    margin: -5px 0;
    border-radius: 6px;
}}
QSlider::handle:horizontal:hover {{
    background: {ACCENT_HOVER};
    border-color: {TEXT};
}}
QToolTip {{
    color: {TEXT};
    background: {BG};
    border: 1px solid {BORDER};
    border-radius: 6px;
    padding: 4px 7px;
    font-family: {MONO_FONT_CSS};
    font-size: 10px;
}}
"""


def make_icon(name: str, color: str = TEXT, size: int = 18) -> QIcon:
    """Genera iconos vectoriales nítidos con QPainter a escala @2x."""
    scale = 2
    px = size * scale
    pixmap = QPixmap(px, px)
    pixmap.setDevicePixelRatio(scale)
    pixmap.fill(Qt.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing, True)
    painter.scale(size / 18.0, size / 18.0)

    fg = QColor(color)
    pen = QPen(fg, 1.65)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)

    if name == "logo":
        painter.setPen(QPen(QColor(ACCENT), 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.drawRoundedRect(QRectF(2.5, 2.5, 13, 13), 3.2, 3.2)
        painter.setPen(QPen(QColor(WARM), 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.drawLine(QPointF(5.5, 12.0), QPointF(12.2, 5.5))
        painter.setBrush(QColor(WARM))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(QPointF(12.2, 5.5), 1.4, 1.4)
    elif name == "pen":
        path = QPainterPath()
        path.moveTo(4.0, 14.2)
        path.lineTo(5.0, 10.6)
        path.lineTo(12.2, 3.4)
        path.lineTo(14.6, 5.8)
        path.lineTo(7.4, 13.0)
        path.closeSubpath()
        painter.drawPath(path)
        painter.drawLine(QPointF(10.8, 4.8), QPointF(13.2, 7.2))
    elif name == "highlighter":
        painter.drawLine(QPointF(3.5, 14.5), QPointF(14.5, 14.5))
        path = QPainterPath()
        path.moveTo(5.2, 12.0)
        path.lineTo(11.4, 3.6)
        path.lineTo(14.2, 5.7)
        path.lineTo(8.0, 14.0)
        path.closeSubpath()
        painter.drawPath(path)
    elif name == "line":
        painter.drawLine(QPointF(4.0, 14.0), QPointF(14.0, 4.0))
        painter.setBrush(fg)
        painter.drawEllipse(QPointF(4.0, 14.0), 1.4, 1.4)
        painter.drawEllipse(QPointF(14.0, 4.0), 1.4, 1.4)
    elif name == "arrow":
        painter.drawLine(QPointF(3.8, 14.2), QPointF(13.8, 4.2))
        painter.drawLine(QPointF(8.2, 4.2), QPointF(13.8, 4.2))
        painter.drawLine(QPointF(13.8, 4.2), QPointF(13.8, 9.8))
    elif name == "rect":
        painter.drawRoundedRect(QRectF(3.5, 4.2, 11.0, 9.6), 1.8, 1.8)
    elif name == "ellipse":
        painter.drawEllipse(QRectF(3.2, 4.0, 11.6, 10.0))
    elif name == "text":
        painter.drawLine(QPointF(4.2, 4.2), QPointF(13.8, 4.2))
        painter.drawLine(QPointF(9.0, 4.2), QPointF(9.0, 14.2))
        painter.drawLine(QPointF(6.8, 14.2), QPointF(11.2, 14.2))
    elif name == "eraser":
        poly = QPolygonF(
            [
                QPointF(3.5, 11.2),
                QPointF(9.5, 4.2),
                QPointF(14.5, 8.4),
                QPointF(8.5, 14.4),
                QPointF(5.5, 14.4),
            ]
        )
        painter.drawPolygon(poly)
        painter.drawLine(QPointF(6.5, 8.0), QPointF(11.4, 12.1))
    elif name == "laser":
        painter.drawEllipse(QPointF(9.0, 9.0), 5.2, 5.2)
        painter.setBrush(fg)
        painter.drawEllipse(QPointF(9.0, 9.0), 1.8, 1.8)
        painter.drawLine(QPointF(9.0, 2.0), QPointF(9.0, 3.2))
        painter.drawLine(QPointF(9.0, 14.8), QPointF(9.0, 16.0))
        painter.drawLine(QPointF(2.0, 9.0), QPointF(3.2, 9.0))
        painter.drawLine(QPointF(14.8, 9.0), QPointF(16.0, 9.0))
    elif name == "fill":
        painter.drawRoundedRect(QRectF(3.5, 3.5, 11.0, 11.0), 2.0, 2.0)
        painter.setBrush(fg)
        tri = QPolygonF([QPointF(3.5, 14.5), QPointF(14.5, 3.5), QPointF(14.5, 14.5)])
        painter.drawPolygon(tri)
    elif name == "undo":
        painter.drawLine(QPointF(4.2, 7.2), QPointF(7.2, 4.2))
        painter.drawLine(QPointF(4.2, 7.2), QPointF(7.2, 10.2))
        path = QPainterPath()
        path.moveTo(4.5, 7.2)
        path.lineTo(10.8, 7.2)
        path.arcTo(QRectF(7.5, 7.2, 6.8, 6.8), 90, -180)
        path.lineTo(7.5, 14.0)
        painter.drawPath(path)
    elif name == "redo":
        painter.drawLine(QPointF(13.8, 7.2), QPointF(10.8, 4.2))
        painter.drawLine(QPointF(13.8, 7.2), QPointF(10.8, 10.2))
        path = QPainterPath()
        path.moveTo(13.5, 7.2)
        path.lineTo(7.2, 7.2)
        path.arcTo(QRectF(3.7, 7.2, 6.8, 6.8), 90, 180)
        path.lineTo(10.5, 14.0)
        painter.drawPath(path)
    elif name == "clear":
        painter.drawLine(QPointF(3.5, 5.2), QPointF(14.5, 5.2))
        painter.drawLine(QPointF(6.8, 3.4), QPointF(11.2, 3.4))
        painter.drawRoundedRect(QRectF(4.8, 5.2, 8.4, 9.4), 1.4, 1.4)
        painter.drawLine(QPointF(7.6, 7.8), QPointF(7.6, 12.2))
        painter.drawLine(QPointF(10.4, 7.8), QPointF(10.4, 12.2))
    elif name == "board":
        painter.drawRoundedRect(QRectF(2.8, 3.6, 12.4, 8.8), 1.8, 1.8)
        painter.drawLine(QPointF(6.0, 14.6), QPointF(12.0, 14.6))
        painter.drawLine(QPointF(9.0, 12.4), QPointF(9.0, 14.6))
    elif name == "screenshot":
        painter.drawRoundedRect(QRectF(2.8, 4.8, 12.4, 9.4), 2.0, 2.0)
        painter.drawLine(QPointF(6.4, 4.8), QPointF(7.4, 3.3))
        painter.drawLine(QPointF(7.4, 3.3), QPointF(10.6, 3.3))
        painter.drawLine(QPointF(10.6, 3.3), QPointF(11.6, 4.8))
        painter.drawEllipse(QPointF(9.0, 9.5), 2.4, 2.4)
    elif name == "passthrough":
        # Cursor entrando a través de un marco discontinuo/abierto
        painter.drawLine(QPointF(3.5, 4.0), QPointF(14.0, 4.0))
        painter.drawLine(QPointF(3.5, 4.0), QPointF(3.5, 13.5))
        poly = QPolygonF(
            [
                QPointF(7.5, 7.0),
                QPointF(7.5, 14.8),
                QPointF(10.0, 12.5),
                QPointF(13.8, 12.5),
            ]
        )
        painter.drawPolygon(poly)
    elif name == "collapse":
        painter.drawLine(QPointF(4.5, 9.0), QPointF(13.5, 9.0))
    elif name == "expand":
        painter.drawLine(QPointF(4.5, 9.0), QPointF(13.5, 9.0))
        painter.drawLine(QPointF(9.0, 4.5), QPointF(9.0, 13.5))
    elif name == "close":
        painter.drawLine(QPointF(4.8, 4.8), QPointF(13.2, 13.2))
        painter.drawLine(QPointF(13.2, 4.8), QPointF(4.8, 13.2))

    painter.end()
    return QIcon(pixmap)


def make_mini_pencil_icon(pen_color: QColor, size: int = 26) -> QIcon:
    """Icono de lápiz nítido para la barra minimizada con indicador del color activo."""
    scale = 2
    px = size * scale
    pixmap = QPixmap(px, px)
    pixmap.setDevicePixelRatio(scale)
    pixmap.fill(Qt.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing, True)
    painter.scale(size / 24.0, size / 24.0)

    # Cuerpo del lápiz en blanco roto
    body = QPainterPath()
    body.moveTo(5.0, 19.0)
    body.lineTo(6.4, 13.8)
    body.lineTo(15.8, 4.4)
    body.lineTo(19.6, 8.2)
    body.lineTo(10.2, 17.6)
    body.closeSubpath()

    painter.setPen(QPen(QColor(TEXT), 1.7, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    painter.setBrush(QColor(SURFACE_ALT))
    painter.drawPath(body)

    # Casquillo superior
    painter.drawLine(QPointF(14.0, 6.2), QPointF(17.8, 10.0))

    # Punta coloreada con el color de trazo activo
    tip = QPolygonF([QPointF(5.0, 19.0), QPointF(6.4, 13.8), QPointF(10.2, 17.6)])
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(pen_color))
    painter.drawPolygon(tip)

    # Punto de color activo en la esquina inferior derecha
    painter.setPen(QPen(QColor(BG), 1.4))
    painter.setBrush(QColor(pen_color))
    painter.drawEllipse(QPointF(18.8, 18.8), 3.1, 3.1)

    painter.end()
    return QIcon(pixmap)
