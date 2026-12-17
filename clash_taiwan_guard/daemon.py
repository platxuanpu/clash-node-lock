"""
Clash Taiwan Guardian — 守护进程主循环。

独立运行，不依赖 Hermes cron。
每 5 分钟检查线路状态，确保固定在台湾节点。
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from clash_taiwan_guard.checker import (
    AUTO_SWITCH_TIMEOUT_S,
    DELAY_THRESHOLD_MS,
    DELAY_TEST_URL,
    GROUP_NAME,
    IP_CHECK_INTERVAL_S,
    LOG_FILE,
    STATE_FILE,
    check_exit_ip,
    filter_taiwan,
    find_best_taiwan,
    is_taiwan_node,
    log,
    switch_to,
)
from clash_taiwan_guard.mihomo import MihomoClient

CHECK_INTERVAL_S = 300
__version__ = "1.0.0"


def _unlink(path: Path):
    try:
        path.unlink()
    except FileNotFoundError:
        pass


def load_state() -> dict:
    if STATE_FILE.exists():
        try:
            return json.loads(open(STATE_FILE).read())
        except Exception:
            pass
    return {"status": "ok", "history": []}


def save_state(state: dict):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def get_notification_body(state: dict) -> Optional[str]:
    """生成通知文本。正常时返回 None。"""
    status = state.get("status", "ok")
    reason = state.get("reason", "")

    if status == "switched":
        to_node = state.get("switched_to", "?")
        auto = state.get("auto_switched", False)
        label = "自动" if auto else "已确认"
        return f"✅ {label}切换: → {to_node}"

    if status != "needs_switch":
        return None

    current = state.get("current_node", "?")
    proposed = state.get("proposed_node", "?")
    proposed_delay = state.get("proposed_delay_ms", "?")

    if reason == "non_taiwan":
        return (
            f"⚠️ 线路漂移！当前 {current} 非台湾节点。\n"
            f"建议切换: {proposed}（延迟 {proposed_delay}ms）\n"
            f"10 分钟内无回复将自动切换。"
        )
    elif reason == "high_delay":
        delay = state.get("current_delay_ms", "?")
        return (
            f"⚠️ 节点质量下降！{current} 延迟 {delay}ms。\n"
            f"建议切换: {proposed}（延迟 {proposed_delay}ms）\n"
            f"10 分钟内无回复将自动切换。"
        )
    elif reason == "node_dead":
        return (
            f"⚠️ 节点失效！{current} 无响应。\n"
            f"建议切换: {proposed}（延迟 {proposed_delay}ms）\n"
            f"10 分钟内无回复将自动切换。"
        )
    return f"⚠️ 需要切换节点: {current} → {proposed}"


def send_notification(title: str, body: str):
    """macOS 系统通知。使用 subprocess 安全传参。"""
    subprocess.run(
        [
            "osascript", "-e",
            f'display notification "{body}"'
            f' with title "{title}"'
            f' sound name "default"'
        ],
        capture_output=True,
        timeout=5,
    )


def run_forever(client: MihomoClient):
    """主循环：正常时静默；异常时通知 + 超时自动切换。"""
    log("Clash Taiwan Guardian started (v" + __version__ + ")")
    start_time = time.time()
    cycle_count = 0

    while True:
        cycle_count += 1
        now = time.time()
        state = load_state()

        try:
            group = client.get_group(GROUP_NAME)
            current = group.get("now", "")
            all_nodes = group.get("all", [])
            tw_nodes = filter_taiwan(all_nodes)

            if not tw_nodes:
                log("无台湾节点可用，跳过本轮")
                time.sleep(CHECK_INTERVAL_S)
                continue

            # ── 状态: 刚完成切换，验证 ──
            if state.get("status") == "switched":
                new_node = state.get("switched_to", "")
                if current == new_node:
                    state["status"] = "ok"
                    state["last_switch_success"] = now
                    state["history"].append({
                        "time": datetime.now(timezone.utc).isoformat(),
                        "from": state.get("previous_node", "?"),
                        "to": new_node,
                        "reason": state.get("reason", ""),
                        "trigger": "auto" if state.get("auto_switched") else "user",
                    })
                    log(f"切换验证通过: {new_node}")
                    notify = get_notification_body(state)
                    if notify:
                        send_notification("Clash Taiwan Guardian", notify)
                else:
                    log(f"切换未生效: 期望 {new_node}, 实际 {current}")
                save_state(state)
                time.sleep(CHECK_INTERVAL_S)
                continue

            # ── 状态: 等待确认 ──
            if state.get("status") == "needs_switch":
                elapsed = now - state.get("needs_switch_since", now)

                if state.get("confirmed"):
                    proposed = state.get("proposed_node", "")
                    if proposed and proposed != current:
                        state["previous_node"] = current
                        ok = switch_to(client, proposed)
                        if ok:
                            state["status"] = "switched"
                            state["switched_to"] = proposed
                            state["switched_at"] = now
                            state["auto_switched"] = False
                        else:
                            state["status"] = "error"
                            state["last_error"] = f"切换到 {proposed} 失败"
                    else:
                        state["status"] = "ok"
                    save_state(state)
                    time.sleep(CHECK_INTERVAL_S)
                    continue

                elif elapsed > AUTO_SWITCH_TIMEOUT_S:
                    proposed = state.get("proposed_node", "")
                    if proposed and proposed != current:
                        state["previous_node"] = current
                        ok = switch_to(client, proposed)
                        if ok:
                            state["status"] = "switched"
                            state["switched_to"] = proposed
                            state["switched_at"] = now
                            state["auto_switched"] = True
                            log(f"超时自动切换: {current} → {proposed}")
                        else:
                            state["status"] = "error"
                    else:
                        state["status"] = "ok"
                    save_state(state)
                    time.sleep(CHECK_INTERVAL_S)
                    continue
                else:
                    # 每 30 分钟重发提醒
                    last_notif = state.get("last_notification", 0)
                    if now - last_notif > 1800 and not state.get("notified_reminder"):
                        notify = get_notification_body(state)
                        if notify:
                            send_notification("Clash Taiwan Guardian ⏳", notify)
                        state["notified_reminder"] = True
                        state["last_notification"] = now
                        save_state(state)
                    time.sleep(CHECK_INTERVAL_S)
                    continue

            # ── 状态: 正常 → 检查 ──
            if not is_taiwan_node(current):
                best, best_delay = find_best_taiwan(client, tw_nodes, current)
                state["status"] = "needs_switch"
                state["reason"] = "non_taiwan"
                state["current_node"] = current
                state["needs_switch_since"] = now
                state["proposed_node"] = best
                state["proposed_delay_ms"] = best_delay
                state["confirmed"] = False
                state["notified_reminder"] = False
                state["last_notification"] = now
                state["taiwan_available"] = len(tw_nodes)
                save_state(state)
                notify = get_notification_body(state)
                if notify:
                    send_notification("Clash Taiwan Guardian ⚠️", notify)
                log(f"⚠️ 线路漂移: {current} 非台湾, 建议 {best}")

            else:
                delays = client.test_delays(GROUP_NAME, DELAY_TEST_URL)
                delay = delays.get(current)

                if delay is None or delay > DELAY_THRESHOLD_MS:
                    best, best_delay = find_best_taiwan(client, tw_nodes, current, delays)
                    if best and best != current:
                        reason = "node_dead" if delay is None else "high_delay"
                        state["status"] = "needs_switch"
                        state["reason"] = reason
                        state["current_node"] = current
                        state["current_delay_ms"] = delay
                        state["needs_switch_since"] = now
                        state["proposed_node"] = best
                        state["proposed_delay_ms"] = best_delay
                        state["confirmed"] = False
                        state["notified_reminder"] = False
                        state["last_notification"] = now
                        save_state(state)
                        notify = get_notification_body(state)
                        if notify:
                            send_notification("Clash Taiwan Guardian ⚠️", notify)
                        log(f"⚠️ {reason}: {current} delay={delay}, 建议 {best} delay={best_delay}")
                    else:
                        state["status"] = "ok"
                        state["current_node"] = current
                        state["current_delay_ms"] = delay
                        state["last_check"] = now
                        save_state(state)
                else:
                    state["status"] = "ok"
                    state["current_node"] = current
                    state["current_delay_ms"] = delay
                    state["last_check"] = now
                    last_ip = state.get("last_ip_check", 0)
                    if now - last_ip > IP_CHECK_INTERVAL_S:
                        country = check_exit_ip()
                        state["last_ip_check"] = now
                        state["last_verified_country"] = country
                        if country != "TW" and country != "UNKNOWN":
                            log(f"⚠️ 出口 IP 国家异常: {country}（期望 TW）")
                    save_state(state)

        except Exception as e:
            log(f"守护循环异常: {e}")
            try:
                save_state(state)
            except Exception:
                pass

        if cycle_count % 60 == 0:
            uptime_s = now - start_time
            h = int(uptime_s / 3600)
            m = int((uptime_s % 3600) / 60)
            log(f"心跳: cycle={cycle_count}, uptime={h}h{m}m, node={current}")

        time.sleep(CHECK_INTERVAL_S)


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Clash Taiwan Guardian")
    parser.add_argument("--version", action="store_true", help="显示版本")
    parser.add_argument("--status", action="store_true", help="显示当前状态")
    parser.add_argument("--stop", action="store_true", help="停止守护进程")
    parser.add_argument("--socket", default="/var/run/clash-verge-service/users/501/verge-mihomo.sock",
                        help="mihomo Unix socket 路径")

    args = parser.parse_args()

    if args.version:
        print(f"Clash Taiwan Guardian v{__version__}")
        return

    if args.status:
        state = load_state()
        print(json.dumps(state, ensure_ascii=False, indent=2))
        return

    pid_file = Path.home() / ".clash-taiwan-guard/daemon.pid"

    if args.stop:
        if pid_file.exists():
            try:
                pid = int(pid_file.read_text().strip())
                os.kill(pid, signal.SIGTERM)
                print(f"已发送终止信号到 PID {pid}")
            except (ValueError, ProcessLookupError):
                print("守护进程未在运行")
                _unlink(pid_file)
        else:
            print("未找到 PID 文件")
        return

    # 检查是否已在运行
    if pid_file.exists():
        try:
            pid = int(pid_file.read_text().strip())
            os.kill(pid, 0)
            print(f"守护进程已在运行 (PID {pid})")
            return
        except (ValueError, ProcessLookupError):
            _unlink(pid_file)

    pid = os.getpid()
    pid_file.write_text(str(pid))

    def cleanup(signum, frame):
        _unlink(pid_file)
        log("守护进程已停止")
        sys.exit(0)

    signal.signal(signal.SIGTERM, cleanup)
    signal.signal(signal.SIGINT, cleanup)

    client = MihomoClient(args.socket)
    try:
        run_forever(client)
    finally:
        _unlink(pid_file)


if __name__ == "__main__":
    main()