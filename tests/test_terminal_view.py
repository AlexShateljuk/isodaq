"""Terminal view controls in view all the time, and auto-scroll that pauses when you
scroll up and resumes when you scroll back to the bottom."""
import os
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PyQt6")
pytest.importorskip("pyqtgraph")


@pytest.fixture(scope="module")
def qapp():
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    app.setApplicationVersion("0.0.0-test")
    yield app


@pytest.fixture
def win(qapp, tmp_path, monkeypatch):
    from ui.controllers.update_manager import UpdateManager
    from ui.main_window import MainWindow
    monkeypatch.setattr(MainWindow, "_CONFIG_PATH", tmp_path / "config.json")
    monkeypatch.setattr(UpdateManager, "start", lambda self: None)
    w = MainWindow()
    w.resize(1280, 800)
    w._transport_combo.setCurrentText("Serial")
    w.show()
    pump(qapp, 0.1)
    yield w
    w.close()


def pump(qapp, sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        qapp.processEvents()
        time.sleep(0.01)


def feed(qapp, w, n, start=0):
    conn = w._active_conn
    for i in range(start, start + n):
        w._on_conn_line(conn, f"line {i}", "12:00:00.000")
    w._flush_terminals()
    pump(qapp, 0.05)


def wheel(qapp, term, steps):
    """Mouse wheel on the terminal: positive steps scroll up."""
    from PyQt6.QtCore import QPoint, QPointF, Qt
    from PyQt6.QtGui import QWheelEvent
    vp = term.viewport()
    pos = QPointF(vp.width() / 2, vp.height() / 2)
    for _ in range(abs(steps)):
        ev = QWheelEvent(pos, QPointF(vp.mapToGlobal(pos.toPoint())), QPoint(0, 0),
                         QPoint(0, 120 if steps > 0 else -120), Qt.MouseButton.NoButton,
                         Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False)
        from PyQt6.QtWidgets import QApplication
        QApplication.sendEvent(vp, ev)
    pump(qapp, 0.05)


def at_bottom(term) -> bool:
    sb = term.verticalScrollBar()
    return sb.value() >= sb.maximum() - 4


def test_controls_are_in_view_without_opening_anything(win):
    for widget in (win._chk_auto, win._chk_ts, win._chk_hex, win._chk_echo, win._clear_btn,
                   win._data_combo, win._flow_combo, win._chk_dtr, win._chk_rts,
                   win._reset_btn):
        assert widget.isVisible(), widget
    assert not hasattr(win, "_more_btn")


def test_scrolling_up_pauses_and_scrolling_down_resumes(qapp, win):
    term = win._terminal
    feed(qapp, win, 300)
    assert at_bottom(term) and term.follow
    wheel(qapp, term, 5)
    assert not term.follow
    held = term.verticalScrollBar().value()
    feed(qapp, win, 40, start=300)
    assert term.verticalScrollBar().value() == held        # the view stays put
    assert term.jump_btn.isVisible()
    assert "40 new lines" in term.jump_btn.text()
    wheel(qapp, term, -400)                                # back to the bottom
    assert term.follow and not term.jump_btn.isVisible()
    feed(qapp, win, 10, start=340)
    assert at_bottom(term)                                 # following again


def test_new_lines_button_jumps_back(qapp, win):
    term = win._terminal
    feed(qapp, win, 300)
    wheel(qapp, term, 5)
    feed(qapp, win, 1, start=300)
    assert term.jump_btn.text() == "↓ 1 new line"
    term.jump_btn.click()
    pump(qapp, 0.05)
    assert at_bottom(term) and term.follow and not term.jump_btn.isVisible()


def test_page_up_key_pauses(qapp, win):
    from PyQt6.QtCore import Qt
    from PyQt6.QtTest import QTest
    term = win._terminal
    feed(qapp, win, 300)
    term.setFocus()
    QTest.keyClick(term, Qt.Key.Key_PageUp)
    pump(qapp, 0.05)
    assert not term.follow
    QTest.keyClick(term, Qt.Key.Key_End, Qt.KeyboardModifier.ControlModifier)
    pump(qapp, 0.05)
    assert term.follow


def test_auto_scroll_off_and_on(qapp, win):
    term = win._terminal
    feed(qapp, win, 300)
    win._chk_auto.setChecked(False)
    wheel(qapp, term, 3)
    held = term.verticalScrollBar().value()
    feed(qapp, win, 20, start=300)
    assert term.verticalScrollBar().value() == held
    assert term.jump_btn.isVisible()
    win._chk_auto.setChecked(True)
    pump(qapp, 0.05)
    assert at_bottom(term) and not term.jump_btn.isVisible()


def test_clear_button_and_shortcut(qapp, win):
    term = win._terminal
    feed(qapp, win, 50)
    win._clear_btn.click()
    assert term.toPlainText() == ""
    feed(qapp, win, 5)
    view_menu = next(a.menu() for a in win.menuBar().actions() if a.text() == "View")
    clear = next(a for a in view_menu.actions() if a.text() == "Clear terminal")
    assert clear.shortcut().toString() == "Ctrl+L"
    clear.trigger()
    assert term.toPlainText() == ""


def test_port_controls_follow_the_transport(win):
    for kind, data, flow, lines in (("Serial", True, True, True), ("Network", True, True, True),
                                    ("Agent", True, True, True), ("Modbus", True, False, False),
                                    ("MQTT", False, False, False), ("BLE", False, False, False),
                                    ("SSH", False, False, False)):
        win._transport_combo.setCurrentText(kind)
        assert win._data_combo.isEnabled() == data, kind
        assert win._flow_combo.isEnabled() == flow, kind
        assert win._chk_dtr.isEnabled() == lines and win._reset_btn.isEnabled() == lines, kind


def test_reset_menu_and_reconnect_setting(qapp, win, monkeypatch):
    called = []
    monkeypatch.setattr(win._serial, "reset_board", called.append)
    monkeypatch.setattr(win._serial, "send_break", lambda: called.append("break"))
    actions = [a for a in win._reset_btn.menu().actions() if not a.isSeparator()]
    for a in actions:
        a.trigger()
    assert called == ["esp", "dtr", "esp_boot", "break"]
    assert win._reconnect_action.isChecked() and win._chk_reconnect.isChecked()
    win._reconnect_action.trigger()
    assert not win._chk_reconnect.isChecked()
    win._chk_reconnect.setChecked(True)
    assert win._reconnect_action.isChecked()
