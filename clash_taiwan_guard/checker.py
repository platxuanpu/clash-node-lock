"""
Clash Taiwan Guardian — 节点检测与切换逻辑。
"""

from __future__ import annotations

import json
import time
import urllib.request
from pathlib import Path
from typing import Optional

from .mihomo import MihomoClient

# ── 配置 ──────────────────────────────────────
GROUP_NAME = "🔰节点选择"
DELAY_THRESHOLD_MS = 500          # 超过此延迟视为质量差
MIN_ACCEPTABLE_DELAY_MS = 300     # 低于此延迟保持不动
AUTO_SWITCH_TIMEOUT_S = 600       # 10 分钟不确认自动切换
IP_CHECK_INTERVAL_S = 1800        # 30 分钟检查一次出口 IP
DELAY_TEST_URL = "https://www.google.com"
IP_CHECK_TIMEOUT_S = 10
TAIWAN_KEYWORDS = ["台湾", "台灣", "taiwan", "tw", "🇹🇼"]

_STATE_DIR = Path.home() / ".clash-taiwan-guard"
_STATE_DIR.mkdir(parents=True, exist_ok=True)

STATE_FILE = _STATE_DIR / "state.json"
LOG_FILE = _STATE_DIR / "guard.log"


def log(msg: str):
    """追加一行日志。"""
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FILE, "a") as f:
        f.write(f"[{ts}] {msg}\n")


def is_taiwan_node(name: str) -> bool:
    return any(kw in name for kw in TAIWAN_KEYWORDS)


def filter_taiwan(nodes: list[str]) -> list[str]:
    return [n for n in nodes if is_taiwan_node(n)]


def check_exit_ip() -> str:
    """返回出口 IP 的国家代码，如 TW/US/UNKNOWN。"""
    ip = None
    for url in ["https://ifconfig.me", "https://api.ipify.org"]:
        try:
            req = urllib.request.Request(url)
            resp = urllib.request.urlopen(req, timeout=IP_CHECK_TIMEOUT_S)
            ip = resp.read().decode().strip()
            break
        except Exception:
            continue
    if not ip:
        return "UNKNOWN"

    for service in [
        f"http://ip-api.com/json/{ip}?fields=countryCode",
        f"https://ipapi.co/{ip}/country/",
    ]:
        try:
            req = urllib.request.Request(service, headers={"User-Agent": "clash-tw-guard/1.0"})
            resp = urllib.request.urlopen(req, timeout=IP_CHECK_TIMEOUT_S)
            data = resp.read().decode().strip()
            if len(data) == 2 and data.isalpha():
                return data
            # Try parsing as JSON
            cc = json.loads(data).get("countryCode", "")
            if len(cc) == 2:
                return cc
        except Exception:
            continue
    return "UNKNOWN"


def find_best_taiwan(
    client: MihomoClient,
    nodes: list[str],
    current: str,
    delays: dict[str, int] | None = None,
) -> tuple[Optional[str], int]:
    """找出延迟最低且低于阈值的台湾节点。
    
    可传入已获取的 delays 避免重复 API 调用。
    """
    if not nodes:
        return None, 0

    if delays is None:
        delays = client.test_delays(GROUP_NAME, DELAY_TEST_URL)
    if not delays:
        return None, 0

    # 过滤台湾节点
    tw_delays = {n: d for n, d in delays.items() if is_taiwan_node(n)}
    if not tw_delays:
        return None, 0

    sorted_nodes = sorted(tw_delays.items(), key=lambda x: x[1])

    # 如果当前节点延迟可接受，保持不变
    if current in tw_delays and tw_delays[current] <= MIN_ACCEPTABLE_DELAY_MS:
        return current, tw_delays[current]

    # 找最好的
    for name, delay in sorted_nodes:
        if delay <= DELAY_THRESHOLD_MS:
            return name, delay

    # 都超阈值，返回延迟最低的
    best = sorted_nodes[0]
    return best[0], best[1]


def switch_to(client: MihomoClient, node_name: str) -> bool:
    """切换节点并验证。"""
    try:
        client.switch_node(GROUP_NAME, node_name)
        log(f"切换成功: → {node_name}")
        return True
    except Exception as e:
        log(f"切换失败: → {node_name}, error={e}")
        return False