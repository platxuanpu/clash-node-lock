"""
Clash Node Lock - cross-platform Mihomo API client.

macOS/Linux: Unix socket auto-detect
Windows: TCP http://127.0.0.1:9097
"""

from __future__ import annotations

import json
import os
import socket
import sys
from http.client import HTTPConnection, HTTPResponse


def _is_unix() -> bool:
    return sys.platform != "win32"


def auto_detect_endpoint() -> tuple[str, int] | str:
    """Returns (host, port) for TCP or str path for Unix socket."""
    # 1. TCP: try common external-controller ports (all platforms)
    for port in (9097, 9090):
        try:
            conn = HTTPConnection("127.0.0.1", port, timeout=3)
            conn.request("GET", "/version")
            resp = conn.getresponse()
            if resp.status == 200:
                conn.close()
                return ("127.0.0.1", port)
            conn.close()
        except Exception:
            pass

    # 2. Unix socket (macOS/Linux only)
    if _is_unix():
        from pathlib import Path
        uid = os.getuid()
        candidates = [
            f"/var/run/clash-verge-service/users/{uid}/verge-mihomo.sock",
        ]
        for c in candidates:
            if Path(c).exists():
                try:
                    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                    sock.settimeout(3)
                    sock.connect(c)
                    sock.close()
                    return c
                except Exception:
                    pass

    return ("127.0.0.1", 9097)  # fallback


def notify(title: str, body: str):
    """Cross-platform notification."""
    if sys.platform == "darwin":
        import subprocess
        subprocess.run(
            ["osascript", "-e",
             f'display notification "{body}" with title "{title}" sound name "default"'],
            capture_output=True, timeout=5,
        )
    elif sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, body, title, 0x40)
        except Exception:
            pass
    else:
        # Linux: try notify-send
        import subprocess
        subprocess.run(["notify-send", title, body],
                       capture_output=True, timeout=5)


class MihomoClient:
    """Cross-platform mihomo REST API client."""

    def __init__(self, endpoint=None):
        ep = endpoint or auto_detect_endpoint()
        if isinstance(ep, tuple):
            self._host, self._port = ep
            self._unix_path = None
        else:
            self._host = "localhost"
            self._port = 0
            self._unix_path = ep

    def request(self, method: str, path: str, body: dict | None = None) -> dict:
        data_bytes = None
        headers = {"Host": "localhost"}
        if body is not None:
            data_bytes = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"

        if self._unix_path:
            conn = _UnixConnection(self._unix_path)
        else:
            conn = HTTPConnection(self._host, self._port, timeout=15)

        try:
            conn.request(method, path, body=data_bytes, headers=headers)
            resp = conn.getresponse()
            raw = resp.read()
            return json.loads(raw.decode()) if raw else {}
        finally:
            conn.close()

    def get(self, path: str) -> dict:
        return self.request("GET", path)

    def put(self, path: str, data: dict) -> dict:
        return self.request("PUT", path, data)

    def get_group(self, group_name: str) -> dict:
        from urllib.parse import quote
        return self.get(f"/group/{quote(group_name, safe='')}")

    def switch_node(self, group_name: str, node_name: str) -> dict:
        from urllib.parse import quote
        return self.put(f"/proxies/{quote(group_name, safe='')}", {"name": node_name})

    def test_delays(self, group_name: str, test_url: str = "https://www.google.com",
                    timeout_ms: int = 5000) -> dict[str, int]:
        from urllib.parse import quote
        qs = f"url={quote(test_url, safe='')}&timeout={timeout_ms}"
        data = self.get(f"/group/{quote(group_name, safe='')}/delay?{qs}")
        return {n: d for n, d in data.items()
                if isinstance(d, int) and 0 < d < timeout_ms}


class _UnixConnection(HTTPConnection):
    def __init__(self, path: str):
        super().__init__("localhost")
        self._path = path

    def connect(self):
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.settimeout(15)
        sock.connect(self._path)
        self.sock = sock