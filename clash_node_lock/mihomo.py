"""
Clash Node Lock - Mihomo / Clash Verge API client.

通过 Unix socket 与 mihomo 内核通信，零外部依赖。
支持自动发现 socket 路径（Clash Verge 升级后无需手动配置）。
"""

from __future__ import annotations

import json
import os
import socket
from http.client import HTTPConnection
from pathlib import Path


_SOCKET_CANDIDATES: list[str] | None = None


def auto_detect_socket() -> str | None:
    """自动扫描常见 mihomo Unix socket 路径。"""
    uid = os.getuid()

    # 1. 标准 Clash Verge Service 路径
    standard = f"/var/run/clash-verge-service/users/{uid}/verge-mihomo.sock"
    if os.path.exists(standard):
        return standard

    # 2. 扫描 TMPDIR 下的 verge-mihomo.sock
    import glob
    for pattern in ["/var/folders/**/verge-mihomo.sock",
                     "/tmp/verge-mihomo.sock",
                     f"/tmp/verge-mihomo-{uid}.sock"]:
        matches = glob.glob(pattern, recursive="**" in pattern)
        for m in matches:
            if os.path.exists(m):
                return m

    # 3. 通过 lsof 查找（macOS）
    try:
        import subprocess
        out = subprocess.run(
            ["lsof", "-c", "verge-mihomo", "-Fn", "-a", "-U"],
            capture_output=True, text=True, timeout=5
        )
        for line in out.stdout.splitlines():
            if line.startswith("n") and "verge-mihomo.sock" in line:
                path = line[1:]
                if os.path.exists(path):
                    return path
    except Exception:
        pass

    return None


class MihomoClient:
    """通过 Unix socket 连接 mihomo 的 REST API。"""

    def __init__(self, socket_path: str | None = None):
        self._socket_path = socket_path or auto_detect_socket() or (
            f"/var/run/clash-verge-service/users/{os.getuid()}/verge-mihomo.sock")

    def request(self, method: str, path: str, body: dict | None = None) -> dict:
        """发送 HTTP 请求到 mihomo API。"""
        conn = _UnixHTTPConnection(self._socket_path)
        headers = {"Host": "localhost"}
        data_bytes = None
        if body is not None:
            data_bytes = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
            headers["Content-Length"] = str(len(data_bytes))

        try:
            conn.request(method, path, body=data_bytes, headers=headers)
            resp = conn.getresponse()
            raw = resp.read()
            return json.loads(raw.decode("utf-8")) if raw else {}
        finally:
            conn.close()

    def get(self, path: str) -> dict:
        return self.request("GET", path)

    def put(self, path: str, data: dict) -> dict:
        return self.request("PUT", path, data)

    # ── 高级 API ──

    def get_group(self, group_name: str) -> dict:
        """获取代理组详情（含当前节点和全部节点列表）。"""
        from urllib.parse import quote
        return self.get(f"/group/{quote(group_name, safe='')}")

    def switch_node(self, group_name: str, node_name: str) -> dict:
        """切换代理组到指定节点。"""
        from urllib.parse import quote
        return self.put(f"/proxies/{quote(group_name, safe='')}", {"name": node_name})

    def test_delays(self, group_name: str, test_url: str = "https://www.google.com", timeout_ms: int = 5000) -> dict[str, int]:
        """批量测试代理组下所有节点的延迟。"""
        from urllib.parse import quote
        qs = f"url={quote(test_url, safe='')}&timeout={timeout_ms}"
        data = self.get(f"/group/{quote(group_name, safe='')}/delay?{qs}")
        result = {}
        for name, delay in data.items():
            if isinstance(delay, int) and 0 < delay < timeout_ms:
                result[name] = delay
        return result


class _UnixHTTPConnection(HTTPConnection):
    """HTTPConnection 子类，通过 Unix socket 连接。"""

    def __init__(self, socket_path: str):
        super().__init__("localhost")
        self._socket_path = socket_path

    def connect(self):
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.settimeout(15)
        sock.connect(self._socket_path)
        self.sock = sock