"""
Clash Taiwan Guardian — Mihomo / Clash Verge API 客户端。

通过 Unix socket 与 mihomo 内核通信，不依赖外部依赖。
"""

from __future__ import annotations

import json
import socket
from http.client import HTTPConnection


class MihomoClient:
    """通过 Unix socket 连接 mihomo 的 REST API。"""

    def __init__(self, socket_path: str = "/var/run/clash-verge-service/users/501/verge-mihomo.sock"):
        self._socket_path = socket_path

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