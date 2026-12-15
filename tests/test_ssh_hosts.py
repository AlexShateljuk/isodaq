"""SSH host keys (core.ssh_hosts) in the SSH transport, against a real SSH server run
in-process with paramiko: an unknown host is asked about, an accepted key is
remembered, and a changed key is refused."""
import os
import socket
import threading
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PyQt6")
paramiko = pytest.importorskip("paramiko")

from core import ssh_hosts                      # noqa: E402
from core.ssh_reader import SSHReader           # noqa: E402


class _Server(paramiko.ServerInterface):
    def __init__(self, reply: bytes):
        self.reply = reply

    def check_auth_password(self, username, password):
        return (paramiko.AUTH_SUCCESSFUL if password == "pw"
                else paramiko.AUTH_FAILED)

    def get_allowed_auths(self, username):
        return "password"

    def check_channel_request(self, kind, chanid):
        return paramiko.OPEN_SUCCEEDED if kind == "session" else \
            paramiko.OPEN_FAILED_ADMINISTRATIVELY_PROHIBITED

    def check_channel_pty_request(self, *args):
        return True

    def check_channel_exec_request(self, channel, command):
        def answer():
            time.sleep(0.2)
            channel.sendall(self.reply)
            time.sleep(0.5)
            channel.send_exit_status(0)
            channel.close()
        threading.Thread(target=answer, daemon=True).start()
        return True


class SSHServer:
    """Accepts connections on localhost with *key* as its host key."""

    def __init__(self, key):
        self.key = key
        self.sock = socket.socket()
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(5)
        self.port = self.sock.getsockname()[1]
        self.transports = []
        self.channels = []
        threading.Thread(target=self._accept, daemon=True).start()

    def _accept(self):
        while True:
            try:
                conn, _ = self.sock.accept()
            except OSError:
                return
            t = paramiko.Transport(conn)
            t.add_server_key(self.key)
            self.transports.append(t)
            try:
                t.start_server(server=_Server(b"hello from ssh\r\n"))
                # Keep the channel: paramiko closes one that is garbage-collected.
                self.channels.append(t.accept(5))
            except (paramiko.SSHException, EOFError, OSError):
                pass

    def close(self):
        self.sock.close()
        for t in self.transports:
            t.close()


@pytest.fixture(scope="module")
def qapp():
    from PyQt6.QtWidgets import QApplication
    yield QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def own_known_hosts(tmp_path, monkeypatch):
    """Never the user's ~/.ssh/known_hosts or ~/.isodaq_studio/known_hosts."""
    path = tmp_path / "known_hosts"
    monkeypatch.setattr(ssh_hosts, "known_hosts_path", lambda: path)
    monkeypatch.setattr(paramiko.SSHClient, "load_system_host_keys", lambda self, *a: None)
    return path


@pytest.fixture
def server():
    s = SSHServer(paramiko.ECDSAKey.generate())
    yield s
    s.close()


def pump_until(qapp, predicate, sec=8.0) -> bool:
    end = time.monotonic() + sec
    while time.monotonic() < end:
        qapp.processEvents()
        if predicate():
            return True
        time.sleep(0.01)
    return False


def _reader(port):
    r = SSHReader()
    r.configure("127.0.0.1", port, "pi", "pw", command="cat /dev/ttyUSB0")
    seen = {"lines": [], "errors": [], "unknown": [], "connected": []}
    r.lines_received.connect(lambda b: seen["lines"].extend(t for t, *_ in b))
    r.error_occurred.connect(seen["errors"].append)
    r.host_key_unknown.connect(seen["unknown"].append)
    r.connected.connect(lambda *a: seen["connected"].append(a))
    return r, seen


def test_unknown_host_is_asked_about_not_trusted(qapp, server, own_known_hosts):
    r, seen = _reader(server.port)
    r.connect_port()
    assert pump_until(qapp, lambda: seen["unknown"])
    err = seen["unknown"][0]
    assert err.fingerprint == ssh_hosts.key_fingerprint(server.key)
    assert err.port == server.port
    assert not seen["connected"] and not seen["lines"]
    assert not own_known_hosts.exists()          # nothing remembered without a yes


def test_accepted_key_connects_and_is_remembered(qapp, server, own_known_hosts):
    r, seen = _reader(server.port)
    r.accept_key = ssh_hosts.key_fingerprint(server.key)
    r.connect_port()
    assert pump_until(qapp, lambda: "hello from ssh" in seen["lines"])
    r.disconnect_port()
    saved = own_known_hosts.read_text()
    assert saved.startswith(f"[127.0.0.1]:{server.port} ecdsa-sha2-nistp256 ")
    assert oct(own_known_hosts.stat().st_mode & 0o777) == "0o600"
    # Next time: known, so no question.
    r2, seen2 = _reader(server.port)
    r2.connect_port()
    assert pump_until(qapp, lambda: "hello from ssh" in seen2["lines"])
    assert not seen2["unknown"]
    r2.disconnect_port()


def test_wrong_fingerprint_is_not_accepted(qapp, server):
    r, seen = _reader(server.port)
    r.accept_key = "SHA256:someone-elses-key"
    r.connect_port()
    assert pump_until(qapp, lambda: seen["unknown"])
    assert not seen["connected"]


def test_changed_key_is_refused(qapp, server, own_known_hosts):
    ssh_hosts.remember("127.0.0.1", server.port, paramiko.ECDSAKey.generate())
    r, seen = _reader(server.port)
    r.accept_key = ssh_hosts.key_fingerprint(server.key)   # even if "accepted"
    r.connect_port()
    assert pump_until(qapp, lambda: seen["errors"])
    assert "isn't the one seen before" in seen["errors"][0]
    assert "ssh-keygen -R 127.0.0.1" in seen["errors"][0]
    assert r.fatal and not seen["connected"]


def test_window_asks_then_connects(qapp, server, tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QMessageBox

    from ui.controllers.update_manager import UpdateManager
    from ui.main_window import MainWindow
    monkeypatch.setattr(MainWindow, "_CONFIG_PATH", tmp_path / "config.json")
    monkeypatch.setattr(UpdateManager, "start", lambda self: None)
    answers = [QMessageBox.StandardButton.No, QMessageBox.StandardButton.Yes]
    asked = []
    monkeypatch.setattr(QMessageBox, "question",
                        lambda *a, **k: asked.append(a[2]) or answers.pop(0))
    w = MainWindow()
    try:
        w._transport_combo.setCurrentText("SSH")
        w._ssh_params = {"host": "127.0.0.1", "port": server.port, "username": "pi",
                         "password": "pw", "command": "cat /dev/ttyUSB0"}
        w._serial.toggle_connection()
        assert pump_until(qapp, lambda: len(asked) == 1)
        assert ssh_hosts.key_fingerprint(server.key) in asked[0]
        assert pump_until(qapp, lambda: "wasn't accepted" in w._terminal.toPlainText())
        assert not w._active_conn.reader.isRunning()

        w._serial.toggle_connection()                       # try again, say yes
        assert pump_until(qapp, lambda: "hello from ssh" in w._terminal.toPlainText())
        assert len(asked) == 2
    finally:
        if w._active_conn.reader.isRunning():
            w._active_conn.reader.disconnect_port()
        w.close()
