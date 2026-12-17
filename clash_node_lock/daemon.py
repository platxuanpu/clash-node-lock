"""
Clash Node Lock — 守护进程主循环 v1.1.0

独立运行，零外部依赖。
配置从 ~/.clash-node-lock/config.json 读取。
"""

from __future__ import annotations

import json
import os
import signal
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from clash_node_lock.checker import (
    DELAY_TEST_URL,
    IP_CHECK_INTERVAL_S,
    LOG_FILE,
    STATE_FILE,
    check_exit_ip,
    filter_target,
    find_best_node,
    get_auto_switch_timeout,
    get_delay_threshold,
    get_group_name,
    get_subscription_name,
    get_target_keywords,
    is_target_node,
    load_config,
    log,
    switch_to,
)
from clash_node_lock.mihomo import MihomoClient, notify

__version__ = "1.1.0"
CHECK_INTERVAL_S = 300
MIN_SWITCH_INTERVAL_S = 1800  # 30min 最小切换间隔（非紧急）


def _unlink(path: Path):
    try: path.unlink()
    except FileNotFoundError: pass


def load_state() -> dict:
    if STATE_FILE.exists():
        try: return json.loads(STATE_FILE.read_text())
        except Exception: pass
    return {"status": "ok", "history": []}


def save_state(s: dict):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(s, ensure_ascii=False, indent=2))


def _notif(state: dict) -> str | None:
    s = state.get("status", "")
    if s == "switched":
        a = "自动" if state.get("auto_switched") else "已确认"
        return f"✅ {a}切换: → {state.get('switched_to','?')}"
    if s != "needs_switch": return None
    cur = state.get("current_node","?")
    prop = state.get("proposed_node","?")
    pd = state.get("proposed_delay_ms","?")
    r = state.get("reason","")
    if r == "non_target": return f"⚠️ 线路漂移！{cur} 非目标区域\n→ {prop} ({pd}ms)"
    if r == "group_gone": return f"⚠️ 订阅切换！代理组已变化\n→ {prop} ({pd}ms)"
    if r == "high_delay": return f"⚠️ {cur} {state.get('current_delay_ms','?')}ms → {prop} ({pd}ms)"
    if r == "node_dead": return f"⚠️ 节点失效 {cur} → {prop} ({pd}ms)"
    return f"⚠️ {cur} → {prop}"


def auto_detect_group(client: MihomoClient) -> str | None:
    """自动找最大的 Selector 组。"""
    try:
        data = client.get("/group")
        groups = data.get("proxies", data) if isinstance(data, dict) else data
        if isinstance(groups, dict): groups = list(groups.values())
        best, best_n = None, 0
        for g in (groups if isinstance(groups, list) else []):
            if isinstance(g, dict) and g.get("type") == "Selector":
                n = len(g.get("all", []))
                if n > best_n:
                    best, best_n = g["name"], n
        return best
    except Exception:
        return None


def can_switch(state: dict, now: float) -> bool:
    r = state.get("reason", "")
    if r in ("non_target", "node_dead", "group_gone"):
        return True  # 紧急，立即切
    last = max(state.get("switched_at", 0),
               *(h.get("time_ts", 0) for h in state.get("history", [])))
    return not last or now - last >= MIN_SWITCH_INTERVAL_S


def run_forever(client: MihomoClient):
    cfg = load_config()
    log(f"Clash Node Lock v{__version__} start | region: {cfg.get('target_keywords')} | group: {cfg.get('group_name')}")
    start_time = time.time()
    cycle = 0
    group_name = cfg.get("group_name", "🔰节点选择")

    while True:
        cycle += 1
        now = time.time()
        state = load_state()
        state["subscription_name"] = get_subscription_name()
        cfg = load_config()
        group_name = cfg.get("group_name", group_name)
        delay_thresh = get_delay_threshold()
        auto_timeout = get_auto_switch_timeout()

        try:
            # ── 检测代理组是否存在 ──
            group_exists = True
            try:
                gdata = client.get_group(group_name)
            except Exception:
                group_exists = False

            if not group_exists:
                # 订阅被换了！自动发现新组
                log(f"代理组 '{group_name}' 不存在，自动发现...")
                new_group = auto_detect_group(client)
                if new_group:
                    log(f"自动选择新代理组: {new_group}")
                    group_name = new_group
                    gdata = client.get_group(group_name)
                else:
                    log("无法找到任何 Selector 组，跳过本轮")
                    time.sleep(CHECK_INTERVAL_S)
                    continue

            current = gdata.get("now", "")
            all_nodes = gdata.get("all", [])
            target_nodes = filter_target(all_nodes)

            if not target_nodes:
                log(f"目标区域无匹配节点 (keywords={cfg.get('target_keywords')})")
                time.sleep(CHECK_INTERVAL_S)
                continue

            # ── 检测订阅更新（节点列表变化，当前节点丢失） ──
            if current and current not in ("DIRECT", "REJECT") and current not in all_nodes:
                log(f"订阅更新: {current} 不再存在")
                best, best_d = find_best_node(client, target_nodes, "", group_name, delay_threshold=delay_thresh)
                if best:
                    state["previous_node"] = current
                    switch_to(client, best, group_name)
                    state.update(status="switched", switched_to=best, switched_at=now,
                                 auto_switched=True, reason="group_gone")
                    save_state(state)
                    notify("Clash Node Lock", f"🔄 订阅变化，已重锁: {best}")
                time.sleep(CHECK_INTERVAL_S)
                continue

            # ════════════════════════════════════════
            #  状态机
            # ════════════════════════════════════════

            if state.get("status") == "switched":
                if current == state.get("switched_to", ""):
                    state["status"] = "ok"
                    state["last_switch_success"] = now
                    state.setdefault("history", []).append({
                        "time": datetime.now(timezone.utc).isoformat(), "time_ts": now,
                        "from": state.get("previous_node","?"),
                        "to": state.get("switched_to","?"),
                        "reason": state.get("reason",""),
                        "trigger": "auto" if state.get("auto_switched") else "user"})
                    n = _notif(state)
                    if n: notify("Clash Node Lock", n)
                save_state(state)
                time.sleep(CHECK_INTERVAL_S)
                continue

            if state.get("status") == "needs_switch":
                reason = state.get("reason", "")
                # 紧急情况直接切，不等
                if reason in ("non_target", "group_gone", "node_dead"):
                    prop = state.get("proposed_node", "")
                    if prop and prop != current:
                        state["previous_node"] = current
                        ok = switch_to(client, prop, group_name)
                        state.update(status="switched" if ok else "error",
                                     switched_to=prop if ok else current,
                                     switched_at=now, auto_switched=True)
                    else:
                        state["status"] = "ok"
                    save_state(state)
                    time.sleep(CHECK_INTERVAL_S)
                    continue

                if state.get("confirmed"):
                    prop = state.get("proposed_node", "")
                    if prop and prop != current:
                        state["previous_node"] = current
                        ok = switch_to(client, prop, group_name)
                        state.update(status="switched" if ok else "error",
                                     switched_to=prop if ok else current,
                                     switched_at=now, auto_switched=False)
                    else:
                        state["status"] = "ok"
                    save_state(state)
                    time.sleep(CHECK_INTERVAL_S)
                    continue

                elapsed = now - state.get("needs_switch_since", now)
                if elapsed > auto_timeout:
                    prop = state.get("proposed_node", "")
                    if prop and prop != current:
                        state["previous_node"] = current
                        ok = switch_to(client, prop, group_name)
                        state.update(status="switched" if ok else "error",
                                     switched_to=prop if ok else current,
                                     switched_at=now, auto_switched=True)
                        log(f"超时自动切换: {current} → {prop}")
                    else:
                        state["status"] = "ok"
                    save_state(state)
                    time.sleep(CHECK_INTERVAL_S)
                    continue

                # 等待中，30min 重发提醒
                if now - state.get("last_notification", 0) > 1800 and not state.get("notified_reminder"):
                    n = _notif(state)
                    if n: notify("Clash Node Lock ⏳", n)
                    state["notified_reminder"] = True
                    state["last_notification"] = now
                    save_state(state)
                time.sleep(CHECK_INTERVAL_S)
                continue

            # ── 正常状态：检查 ──

            if not is_target_node(current):
                best, best_d = find_best_node(client, target_nodes, current, group_name, delay_threshold=delay_thresh)
                state.update(status="needs_switch", reason="non_target",
                             current_node=current, needs_switch_since=now,
                             proposed_node=best, proposed_delay_ms=best_d,
                             auto_switch_timeout_s=auto_timeout,
                             confirmed=False, notified_reminder=False,
                             last_notification=now)
                save_state(state)
                n = _notif(state)
                if n: notify("Clash Node Lock ⚠️", n)
                log(f"⚠️ 漂移: {current} → {best}")

            else:
                delays = client.test_delays(group_name, DELAY_TEST_URL)
                delay = delays.get(current)
                need, reason = False, ""
                if delay is None:
                    need, reason = True, "node_dead"
                elif delay > delay_thresh:
                    need, reason = True, "high_delay"

                if need:
                    best, best_d = find_best_node(client, target_nodes, current, group_name,
                                                   delays=delays, delay_threshold=delay_thresh)
                    if best and best != current and can_switch({"reason": reason, "history": state.get("history", [])}, now):
                        state.update(status="needs_switch", reason=reason,
                                     current_node=current, current_delay_ms=delay,
                                     needs_switch_since=now, proposed_node=best,
                                     proposed_delay_ms=best_d, auto_switch_timeout_s=auto_timeout,
                                     confirmed=False, notified_reminder=False,
                                     last_notification=now)
                        save_state(state)
                        n = _notif(state)
                        if n: notify("Clash Node Lock ⚠️", n)
                        log(f"⚠️ {reason}: {current} d={delay} → {best} d={best_d}")
                    else:
                        state.update(status="ok", current_node=current, current_delay_ms=delay, last_check=now)
                        save_state(state)
                else:
                    state.update(status="ok", current_node=current, current_delay_ms=delay, last_check=now)
                    state["subscription_name"] = get_subscription_name()
                    if now - state.get("last_ip_check", 0) > IP_CHECK_INTERVAL_S:
                        country = check_exit_ip()
                        state["last_ip_check"] = now
                        state["last_verified_country"] = country
                    save_state(state)

        except Exception as e:
            log(f"异常: {e}")
            try: save_state(state)
            except Exception: pass

        if cycle % 60 == 0:
            h = int((now - start_time) / 3600)
            m = int(((now - start_time) % 3600) / 60)
            log(f"心跳 #{cycle} up={h}h{m}m node={current}")

        time.sleep(CHECK_INTERVAL_S)


def main():
    import argparse
    p = argparse.ArgumentParser(description="Clash Node Lock")
    p.add_argument("--version", action="store_true")
    p.add_argument("--status", action="store_true")
    p.add_argument("--stop", action="store_true")
    p.add_argument("--gui", action="store_true")
    a = p.parse_args()

    if a.version:
        print(f"Clash Node Lock v{__version__}"); return
    if a.gui:
        from clash_node_lock.gui import main as gm; gm(); return
    if a.status:
        print(json.dumps({"config": load_config(), "state": load_state()}, ensure_ascii=False, indent=2)); return

    pf = Path.home() / ".clash-node-lock/daemon.pid"
    if a.stop:
        if pf.exists():
            try: os.kill(int(pf.read_text().strip()), signal.SIGTERM if hasattr(signal, 'SIGTERM') else signal.SIGINT); print("已停止")
            except (ValueError, ProcessLookupError): _unlink(pf); print("未在运行")
        else: print("无 PID 文件")
        return
    if pf.exists():
        try: os.kill(int(pf.read_text().strip()), 0); print("已在运行"); return
        except (ValueError, ProcessLookupError): _unlink(pf)

    pf.write_text(str(os.getpid()))
    def cleanup(*_): _unlink(pf); sys.exit(0)
    if hasattr(signal, 'SIGTERM'): signal.signal(signal.SIGTERM, cleanup)
    signal.signal(signal.SIGINT, cleanup)

    client = MihomoClient()
    try: run_forever(client)
    finally: _unlink(pf)


if __name__ == "__main__":
    main()