"""Checking SSH host keys, for the SSH transport and the Raspberry Pi setup.

A host's key must match what is already known: ``~/.ssh/known_hosts`` (read, never
written) and IsoDAQ's own list, ``~/.isodaq_studio/known_hosts``. An unknown host
raises :class:`UnknownHostKey` with the key's fingerprint, for the user to confirm;
connecting again with ``accept_key=<that fingerprint>`` accepts it and adds it to
IsoDAQ's list. A key that changed is refused, as ``ssh`` does: that is what someone
posing as the host looks like.
"""
from __future__ import annotations

import base64
import hashlib
import os
import threading
from pathlib import Path

_lock = threading.Lock()


def known_hosts_path() -> Path:
    return Path.home() / ".isodaq_studio" / "known_hosts"


class UnknownHostKey(Exception):
    """Not a known host. Confirm *fingerprint*, then connect with ``accept_key``."""

    def __init__(self, host: str, port: int, key_type: str, fingerprint: str):
        super().__init__(f"{host} isn't a known SSH host. Its {key_type} key is {fingerprint}")
        self.host, self.port = host, port
        self.key_type, self.fingerprint = key_type, fingerprint


def key_fingerprint(key) -> str:
    """OpenSSH's form: ``SHA256:…``."""
    digest = hashlib.sha256(key.asbytes()).digest()
    return "SHA256:" + base64.b64encode(digest).decode().rstrip("=")


def key_file_hint(key_type: str) -> str:
    """The host key file to compare against on the server."""
    short = {"ssh-ed25519": "ed25519", "ssh-rsa": "rsa"}.get(
        key_type, "ecdsa" if key_type.startswith("ecdsa") else "*")
    return f"ssh-keygen -lf /etc/ssh/ssh_host_{short}_key.pub"


def _entry_name(host: str, port: int) -> str:
    return host if port == 22 else f"[{host}]:{port}"


def changed_message(host: str, key) -> str:
    return (f"{host}'s SSH key isn't the one seen before (now {key_fingerprint(key)}). "
            "Someone could be posing as it. If the machine was reinstalled, remove its old "
            f"key: ssh-keygen -R {host}, and its line in {known_hosts_path()}")


def prepare(client, host: str, port: int = 22, accept_key: str = "") -> None:
    """Load the known keys into *client* (a ``paramiko.SSHClient``) and set the policy
    for an unknown host, before ``client.connect``."""
    import paramiko

    try:
        client.load_system_host_keys()
    except (OSError, paramiko.SSHException):
        pass
    path = known_hosts_path()
    if path.exists():
        try:
            client.get_host_keys().load(str(path))
        except (OSError, paramiko.SSHException):
            pass

    class _Policy(paramiko.MissingHostKeyPolicy):
        def missing_host_key(self, _client, hostname, key):
            fp = key_fingerprint(key)
            if accept_key and fp == accept_key:
                remember(host, port, key)      # the user confirmed this key
                return
            raise UnknownHostKey(host, port, key.get_name(), fp)

    client.set_missing_host_key_policy(_Policy())


def remember(host: str, port: int, key) -> None:
    """Add *key* to IsoDAQ's known hosts, readable only by this user."""
    path = known_hosts_path()
    line = f"{_entry_name(host, port)} {key.get_name()} {key.get_base64()}\n"
    with _lock:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        with os.fdopen(fd, "a") as f:
            f.write(line)
