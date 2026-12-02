"""Pruebas de Overlay, Toolbar, tema y atajos (QT_QPA_PLATFORM=offscreen)."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication

from screenmarker.app import ScreenMarker
from screenmarker.model import Annotation, Tool
from screenmarker.overlay import Overlay, _constrain_point
from screenmarker.theme import PALETTE, make_icon, make_mini_pencil_icon
from screenmarker.toolbar import TOOL_ORDER, Toolbar


@pytest.fixture(scope="session", autouse=True)
def qt_widgets_app():
    app = QApplication.instance() or QApplication([])
    yield app


def test_annotation_append_point_matches_fresh_path():
    ann = Annotation(tool=Tool.PEN, color=QColor("#FF8A4C"), width=4, points=[QPointF(0, 0)])
    initial_path = ann.path()
    assert initial_path.elementCount() == 2  # moveTo + stub para punto único

    ann.append_point(QPointF(15, 25))
    ann.append_point(QPointF(40, 10))
    cached_path = ann.path()
    assert cached_path.elementCount() == 3

    fresh = Annotation(
        tool=Tool.PEN,
        color=QColor("#FF8A4C"),
        width=4,
        points=[QPointF(0, 0), QPointF(15, 25), QPointF(40, 10)],
    )
    assert cached_path == fresh.path()


def test_constrain_point_square_and_angle():
    sq = _constrain_point(QPointF(10, 10), QPointF(40, 25), Tool.RECT)
    assert sq == QPointF(40, 40)

    diag = _constrain_point(QPointF(0, 0), QPointF(100, 90), Tool.ARROW)
    assert pytest.approx(diag.x(), abs=1e-4) == pytest.approx(diag.y(), abs=1e-4)


def test_overlay_clear_is_undoable_and_redoable():
    overlay = Overlay()
    a1 = Annotation(
        tool=Tool.LINE,
        color=QColor("#2D7DFF"),
        width=3,
        points=[QPointF(0, 0), QPointF(50, 0)],
    )
    a2 = Annotation(
        tool=Tool.RECT,
        color=QColor("#FF8A4C"),
        width=3,
        points=[QPointF(10, 10), QPointF(60, 60)],
    )
    overlay._push(a1)
    overlay._push(a2)
    assert len(overlay.items) == 2

    overlay.clear()
    assert overlay.items == []
    assert overlay.can_undo

    overlay.undo()
    assert len(overlay.items) == 2

    overlay.redo()
    assert overlay.items == []


def test_overlay_text_editor_clamps_and_commits():
    overlay = Overlay()
    overlay.resize(400, 300)
    overlay.set_tool(Tool.TEXT)
    overlay._start_editor(QPointF(390, 290))
    assert overlay.is_editing_text()
    assert overlay._editor is not None
    assert overlay._editor.x() <= 400 - overlay._editor.width()
    overlay._editor.setText("Hola clase")
    overlay._commit_editor()
    assert not overlay.is_editing_text()
    assert len(overlay.items) == 1
    assert overlay.items[0].text == "Hola clase"


def test_toolbar_sync_and_collapse():
    bar = Toolbar()
    bar.show()
    bar.sync(
        Tool.ARROW,
        QColor(PALETTE[1]),
        passthrough=True,
        board_mode="dark",
        can_undo=False,
        can_redo=True,
    )
    assert bar.passthrough_button.isChecked()
    assert bar.mode_badge.text() == "PASAR"
    assert not bar.undo_button.isEnabled()
    assert bar.redo_button.isEnabled()

    expanded_height = bar.height()
    bar.toggle_collapsed()
    QApplication.processEvents()
    assert not bar.panel.isVisible()
    assert not bar.body.isVisible()
    assert bar.mini_button.isVisible()
    assert bar.width() == 46
    assert bar.height() == 46
    assert bar.height() < expanded_height

    bar.mini_button.click()
    QApplication.processEvents()
    assert bar.panel.isVisible()
    assert bar.body.isVisible()
    assert not bar.mini_button.isVisible()
    assert bar.width() >= 278
    bar.close()


def test_typing_shortcuts_disabled_while_editing_text(tmp_path):
    marker = ScreenMarker(tmp_path)
    marker.overlay.resize(400, 300)
    assert all(s.isEnabled() for s in marker._typing_shortcuts)
    marker.overlay._start_editor(QPointF(50, 50))
    assert all(not s.isEnabled() for s in marker._typing_shortcuts)
    marker.overlay._cancel_editor()
    assert all(s.isEnabled() for s in marker._typing_shortcuts)
    marker.hotkeys.stop()
    marker._keep_on_top.stop()


def test_all_icons_render_non_empty():
    names = [t.value for t, _, _ in TOOL_ORDER] + [
        "logo",
        "fill",
        "undo",
        "redo",
        "clear",
        "board",
        "screenshot",
        "passthrough",
        "collapse",
        "expand",
        "close",
    ]
    for name in names:
        icon = make_icon(name)
        assert not icon.isNull(), f"Icono vacío: {name}"
    assert not make_mini_pencil_icon(QColor(PALETTE[0])).isNull()
