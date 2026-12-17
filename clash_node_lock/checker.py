"""Clash Node Lock - node check and switch logic.

All configurable options read from ~/.clash-node-lock/config.json.
"""

from __future__ import annotations

import json
import time
import urllib.request
from pathlib import Path

from .mihomo import MihomoClient

# ── 路径 ──
_STATE_DIR = Path.home() / ".clash-node-lock"
_STATE_DIR.mkdir(parents=True, exist_ok=True)

STATE_FILE = _STATE_DIR / "state.json"
LOG_FILE = _STATE_DIR / "guard.log"
CONFIG_FILE = _STATE_DIR / "config.json"

# ── 默认值 ──
DEFAULT_GROUP_NAME = "🔰节点选择"
DEFAULT_KEYWORDS = ["台湾", "台灣", "Taiwan", "TW", "🇹🇼"]
DEFAULT_DELAY_THRESHOLD = 500
DEFAULT_AUTO_SWITCH_TIMEOUT = 600
DELAY_TEST_URL = "https://www.google.com"
IP_CHECK_INTERVAL_S = 1800
IP_CHECK_TIMEOUT_S = 10
MIN_ACCEPTABLE_DELAY_MS = 300  # 低于此延迟保持不变


# ── 配置加载 ──

def load_config() -> dict:
    """加载配置文件，始终返回含默认值的完整配置。"""
    cfg = dict(DEFAULT_CONFIG)
    if CONFIG_FILE.exists():
        try:
            cfg.update(json.loads(CONFIG_FILE.read_text()))
        except Exception:
            pass
    return cfg

# 默认配置常量
DEFAULT_CONFIG = {
    "target_keywords": DEFAULT_KEYWORDS,
    "group_name": DEFAULT_GROUP_NAME,
    "delay_threshold_ms": DEFAULT_DELAY_THRESHOLD,
    "auto_switch_timeout_s": DEFAULT_AUTO_SWITCH_TIMEOUT,
}


def get_group_name() -> str:
    return load_config().get("group_name", DEFAULT_GROUP_NAME)


def get_target_keywords() -> list[str]:
    return load_config().get("target_keywords", DEFAULT_KEYWORDS)


def get_delay_threshold() -> int:
    return load_config().get("delay_threshold_ms", DEFAULT_DELAY_THRESHOLD)


def get_auto_switch_timeout() -> int:
    return load_config().get("auto_switch_timeout_s", DEFAULT_AUTO_SWITCH_TIMEOUT)





# ── 日志 ──

def log(msg: str):
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FILE, "a") as f:
        f.write(f"[{ts}] {msg}\n")


# ── 节点匹配 ──

def is_target_node(name: str) -> bool:
    return any(kw in name for kw in get_target_keywords())


def filter_target(nodes: list[str]) -> list[str]:
    return [n for n in nodes if is_target_node(n)]


# ── IP 检测 ──

def check_exit_ip() -> str:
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
            req = urllib.request.Request(service, headers={"User-Agent": "clash-guard/1.0"})
            resp = urllib.request.urlopen(req, timeout=IP_CHECK_TIMEOUT_S)
            data = resp.read().decode().strip()
            if len(data) == 2 and data.isalpha():
                return data
            cc = json.loads(data).get("countryCode", "")
            if len(cc) == 2:
                return cc
        except Exception:
            continue
    return "UNKNOWN"


# ── 节点选择 ──

def find_best_node(
    client: MihomoClient,
    nodes: list[str],
    current: str,
    group_name: str | None = None,
    delays: dict[str, int] | None = None,
    delay_threshold: int | None = None,
) -> tuple[str | None, int]:
    """找出延迟最低且在阈值内的目标区域节点。
    
    选择策略：
    - 当前节点延迟可接受（≤MIN_ACCEPTABLE_DELAY_MS）时保持不变
    - 仅推荐延迟比当前节点低 30% 以上的节点
    - 确保推荐节点确实在目标区域内
    """
    if not nodes:
        return None, 0

    gn = group_name or get_group_name()
    thr = delay_threshold if delay_threshold is not None else get_delay_threshold()

    if delays is None:
        delays = client.test_delays(gn, DELAY_TEST_URL)
    if not delays:
        return None, 0

    target_delays = {n: d for n, d in delays.items() if is_target_node(n) and isinstance(d, int) and d > 0}
    if not target_delays:
        return None, 0

    sorted_nodes = sorted(target_delays.items(), key=lambda x: x[1])

    # 当前节点延迟足够好，保持不变
    cur_delay = target_delays.get(current, 999999)
    if cur_delay <= MIN_ACCEPTABLE_DELAY_MS:
        return current, cur_delay

    # 找出延迟在阈值内的节点
    acceptable = [(n, d) for n, d in sorted_nodes if d <= thr]
    if not acceptable:
        # 所有节点都超阈值，选最低的
        best = sorted_nodes[0]
        return best[0], best[1]

    # 如果当前节点也在可接受范围内，仅当新节点延迟低 30% 以上才推荐切换
    if current in target_delays and cur_delay <= thr:
        best_name, best_delay = acceptable[0]
        if best_delay < cur_delay * 0.7 and best_name != current:
            return best_name, best_delay
        # 没有明显更优的，保持当前
        return current, cur_delay

    # 当前节点不在可接受范围，选最优
    best = acceptable[0]
    return best[0], best[1]


def _find_switchable_groups(client: MihomoClient, node_name: str) -> list[str]:
    """找出所有包含指定节点的可切换代理组（Selector 和 URLTest）。"""
    try:
        data = client.get("/group")
        groups = data.get("proxies", data) if isinstance(data, dict) else data
        if isinstance(groups, dict): groups = list(groups.values())
        result = []
        for g in (groups if isinstance(groups, list) else []):
            if isinstance(g, dict) and g.get("type") in ("Selector", "URLTest"):
                all_nodes = g.get("all", [])
                if node_name in all_nodes and g.get("name"):
                    result.append(g["name"])
        return result
    except Exception:
        return []


def switch_to(client: MihomoClient, node_name: str, group_name: str | None = None) -> bool:
    """切换节点：同时切换所有包含该节点的 Selector/URLTest 组，保持线路一致。"""
    gn = group_name or get_group_name()
    # 找出所有需要切换的组
    groups_to_switch = _find_switchable_groups(client, node_name)
    if gn not in groups_to_switch:
        groups_to_switch.append(gn)

    success = True
    for gname in groups_to_switch:
        try:
            client.switch_node(gname, node_name)
            log(f"切换 [{gname}] → {node_name}")
        except Exception as e:
            log(f"切换失败 [{gname}] → {node_name}, error={e}")
            # URLTest 组可能不支持手动切换，忽略错误
            if "URLTest" not in str(e):
                success = False
    return success


# ── 订阅名称 ──

def get_subscription_name() -> str:
    """从 Clash Verge profiles.yaml 读取当前订阅名称。"""
    profiles_path = Path.home() / "Library" / "Application Support" / \
        "io.github.clash-verge-rev.clash-verge-rev" / "profiles.yaml"
    try:
        text = profiles_path.read_text(encoding="utf-8")
        # 找 current: <uid>
        current_uid = ""
        for line in text.splitlines():
            if line.startswith("current:"):
                current_uid = line.split(":", 1)[1].strip()
                break
        if not current_uid:
            return "未知"

        # 找 items 列表中 uid 匹配的 name
        lines = text.splitlines()
        in_item = False
        for i, line in enumerate(lines):
            if f"uid: {current_uid}" in line:
                # 往后找 name:
                for j in range(i, min(i + 5, len(lines))):
                    if lines[j].strip().startswith("name:"):
                        name = lines[j].split(":", 1)[1].strip()
                        if name and name != "null":
                            return name
                        return "未命名订阅"
        return "未知"
    except Exception:
        return "未知"


# ── 状态中文化 ──

def status_cn(status: str) -> str:
    """英文状态码转中文。"""
    mapping = {
        "ok": "✅ 正常",
        "needs_switch": "⚠️ 需要切换",
        "switched": "🔄 已切换",
        "error": "❌ 错误",
        "RUNNING": "🟢 运行中",
        "STOPPED": "⚪ 已停止",
    }
    return mapping.get(status, status)