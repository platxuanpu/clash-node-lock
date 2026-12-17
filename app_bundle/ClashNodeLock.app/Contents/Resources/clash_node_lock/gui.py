"""Clash Node Lock - GUI control panel.

tkinter window, macOS built-in, zero external dependencies.
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from clash_node_lock import __version__
from clash_node_lock.mihomo import MihomoClient

CONFIG_DIR = Path.home() / ".clash-node-lock"
CONFIG_FILE = CONFIG_DIR / "config.json"
STATE_FILE = CONFIG_DIR / "state.json"
PID_FILE = CONFIG_DIR / "daemon.pid"

DEFAULT_CONFIG = {
    "target_keywords": ["台湾", "台灣", "Taiwan", "TW", "🇹🇼"],
    "target_label": "台湾 (Taiwan)",
    "group_name": "🔰节点选择",
    "delay_threshold_ms": 500,
    "auto_switch_timeout_s": 600,
    "check_interval_s": 300,
}

COUNTRY_PRESETS = {
    "台湾 (Taiwan)": ["台湾", "台灣", "Taiwan", "TW", "🇹🇼"],
    "香港 (Hong Kong)": ["香港", "Hong Kong", "HK", "🇭🇰"],
    "日本 (Japan)": ["日本", "Japan", "JP", "🇯🇵"],
    "新加坡 (Singapore)": ["新加坡", "Singapore", "SG", "🇸🇬"],
    "美国 (United States)": ["美国", "United States", "US", "USA", "🇺🇸"],
    "自定义...": [],
}


def load_config() -> dict:
    if CONFIG_FILE.exists():
        try:
            cfg = json.loads(CONFIG_FILE.read_text())
            # 合并默认值
            merged = dict(DEFAULT_CONFIG)
            merged.update(cfg)
            return merged
        except Exception:
            pass
    return dict(DEFAULT_CONFIG)


def save_config(cfg: dict):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2))


def is_daemon_running() -> bool:
    if PID_FILE.exists():
        try:
            pid = int(PID_FILE.read_text().strip())
            os.kill(pid, 0)
            return True
        except Exception:
            pass
    return False


def load_state() -> dict:
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text())
        except Exception:
            pass
    return {}


def detect_selector_groups() -> list[str]:
    """从 mihomo API 获取所有 Selector 类型代理组名称。"""
    try:
        client = MihomoClient()
        data = client.get("/group")
        groups = data.get("proxies", data) if isinstance(data, dict) else data
        if isinstance(groups, dict):
            groups = list(groups.values())
        selectors = []
        for g in groups if isinstance(groups, list) else []:
            if isinstance(g, dict) and g.get("type") == "Selector":
                selectors.append(g["name"])
        return selectors
    except Exception:
        return []


class GuardianGUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title(f"Clash Node Lock v{__version__}")
        self.root.resizable(False, False)

        # macOS 风格
        try:
            self.root.tk.call("::tk::unsupported::MacWindowStyle", "appearance", "dark")
        except Exception:
            pass

        self.config = load_config()
        self._polling = False
        self._last_state = {}

        self._build_ui()
        self._start_polling()

    # ── UI ──────────────────────────────────────────

    def _build_ui(self):
        main = ttk.Frame(self.root, padding=16)
        main.pack(fill="both", expand=True)

        # ── 标题 ──
        ttk.Label(main, text="🔒 Clash Node Lock", font=("Helvetica", 16, "bold")).pack(anchor="w")

        # ── 状态区 ──
        status_frame = ttk.LabelFrame(main, text="运行状态", padding=10)
        status_frame.pack(fill="x", pady=(10, 0))

        self.status_label = ttk.Label(status_frame, text="检测中...", font=("Helvetica", 12))
        self.status_label.pack(anchor="w")

        self.node_label = ttk.Label(status_frame, text="")
        self.node_label.pack(anchor="w")

        self.delay_label = ttk.Label(status_frame, text="")
        self.delay_label.pack(anchor="w")

        self.ip_label = ttk.Label(status_frame, text="")
        self.ip_label.pack(anchor="w")

        self.uptime_label = ttk.Label(status_frame, text="")
        self.uptime_label.pack(anchor="w")

        # ── 控制按钮 ──
        ctrl_frame = ttk.Frame(main)
        ctrl_frame.pack(fill="x", pady=(10, 0))

        self.start_btn = ttk.Button(ctrl_frame, text="▶ 启动守护", command=self._start_daemon)
        self.start_btn.pack(side="left", padx=(0, 8))

        self.stop_btn = ttk.Button(ctrl_frame, text="⏹ 停止守护", command=self._stop_daemon)
        self.stop_btn.pack(side="left")

        self._update_buttons()

        # ── 目标区域设置 ──
        region_frame = ttk.LabelFrame(main, text="目标区域", padding=10)
        region_frame.pack(fill="x", pady=(10, 0))

        ttk.Label(region_frame, text="选择要锁定的国家/地区：").pack(anchor="w")

        preset_names = list(COUNTRY_PRESETS.keys())
        self.country_var = tk.StringVar()
        self.country_combo = ttk.Combobox(region_frame, textvariable=self.country_var,
                                            values=preset_names, state="readonly", width=28)
        self.country_combo.pack(anchor="w", pady=(4, 4))
        self.country_combo.bind("<<ComboboxSelected>>", self._on_country_changed)

        ttk.Label(region_frame, text="自定义关键词（逗号分隔）：").pack(anchor="w")
        self.keywords_var = tk.StringVar()
        self.keywords_entry = ttk.Entry(region_frame, textvariable=self.keywords_var, width=40)
        self.keywords_entry.pack(anchor="w", fill="x", pady=(4, 4))

        # ── 代理组 ──
        group_frame = ttk.LabelFrame(main, text="代理组", padding=10)
        group_frame.pack(fill="x", pady=(10, 0))

        ttk.Label(group_frame, text="当前订阅的代理组（自动检测）：").pack(anchor="w")

        self.group_var = tk.StringVar()
        self.group_combo = ttk.Combobox(group_frame, textvariable=self.group_var,
                                          state="readonly", width=28)
        self.group_combo.pack(anchor="w", pady=(4, 4))

        ttk.Button(group_frame, text="🔄 重新检测代理组", command=self._detect_groups).pack(anchor="w")

        # ── 高级设置 ──
        adv_frame = ttk.LabelFrame(main, text="高级设置", padding=10)
        adv_frame.pack(fill="x", pady=(10, 0))

        ttk.Label(adv_frame, text="延迟阈值 (ms)：").pack(anchor="w")
        self.delay_var = tk.IntVar(value=self.config.get("delay_threshold_ms", 500))
        ttk.Scale(adv_frame, from_=100, to=2000, variable=self.delay_var,
                  orient="horizontal", command=self._on_delay_changed).pack(fill="x")
        self.delay_val_label = ttk.Label(adv_frame, text=f"{self.delay_var.get()} ms")
        self.delay_val_label.pack(anchor="e")

        ttk.Label(adv_frame, text="自动切换超时 (秒)：").pack(anchor="w", pady=(8, 0))
        self.timeout_var = tk.IntVar(value=self.config.get("auto_switch_timeout_s", 600))
        ttk.Scale(adv_frame, from_=60, to=1800, variable=self.timeout_var,
                  orient="horizontal", command=self._on_timeout_changed).pack(fill="x")
        self.timeout_val_label = ttk.Label(adv_frame,
                                            text=f"{self.timeout_var.get()}s ({self.timeout_var.get()//60}min)")
        self.timeout_val_label.pack(anchor="e")

        # ── 保存按钮 ──
        btn_frame = ttk.Frame(main)
        btn_frame.pack(fill="x", pady=(12, 0))
        ttk.Button(btn_frame, text="💾 保存设置", command=self._save_settings).pack(side="right")

        # 初始化控件值
        self._load_settings_to_ui()

    # ── 设置加载/保存 ──

    def _load_settings_to_ui(self):
        """从 config 加载到 UI 控件。"""
        cfg = self.config
        # 匹配预设
        keywords = cfg.get("target_keywords", [])
        matched_preset = None
        for name, kws in COUNTRY_PRESETS.items():
            if kws and kws == keywords:
                matched_preset = name
                break
        if matched_preset:
            self.country_var.set(matched_preset)
        else:
            self.country_var.set("自定义...")
        self.keywords_var.set(", ".join(keywords))
        self.group_var.set(cfg.get("group_name", "🔰节点选择"))
        self.delay_var.set(cfg.get("delay_threshold_ms", 500))
        self.timeout_var.set(cfg.get("auto_switch_timeout_s", 600))

    def _save_settings(self):
        cfg = dict(self.config)
        cfg["target_keywords"] = [k.strip() for k in self.keywords_var.get().split(",") if k.strip()]
        cfg["group_name"] = self.group_var.get()
        cfg["delay_threshold_ms"] = self.delay_var.get()
        cfg["auto_switch_timeout_s"] = self.timeout_var.get()
        save_config(cfg)
        self.config = cfg
        messagebox.showinfo("已保存", "设置已保存。如果守护进程正在运行，建议重启以生效。")

    # ── 事件处理 ──

    def _on_country_changed(self, event=None):
        name = self.country_var.get()
        kws = COUNTRY_PRESETS.get(name)
        if kws:
            self.keywords_var.set(", ".join(kws))

    def _on_delay_changed(self, val):
        self.delay_val_label.config(text=f"{int(float(val))} ms")

    def _on_timeout_changed(self, val):
        v = int(float(val))
        self.timeout_val_label.config(text=f"{v}s ({v//60}min)")

    # ── 代理组检测 ──

    def _detect_groups(self):
        groups = detect_selector_groups()
        if groups:
            self.group_combo["values"] = groups
            # 选节点数最多的作为默认
            if self.group_var.get() not in groups:
                # 常见的主选择组名
                for g in groups:
                    if "节点选择" in g or "Proxy" in g:
                        self.group_var.set(g)
                        break
                else:
                    self.group_var.set(groups[0])
            messagebox.showinfo("检测完成", f"找到 {len(groups)} 个代理组")
        else:
            messagebox.showerror("检测失败", "无法连接 Clash API。请确认 Clash Verge 正在运行。")

    # ── 守护进程控制 ──

    def _start_daemon(self):
        if is_daemon_running():
            messagebox.showinfo("提示", "守护进程已在运行")
            return
        # 先保存当前设置
        self._save_settings_silent()
        # 启动
        subprocess.Popen(
            [sys.executable, "-m", "clash_node_lock"],
            cwd=str(Path(__file__).parent.parent),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        time.sleep(0.5)
        self._update_buttons()
        if is_daemon_running():
            self.status_label.config(text="✅ 守护进程已启动")
        else:
            self.status_label.config(text="❌ 启动失败，查看日志")

    def _stop_daemon(self):
        if PID_FILE.exists():
            try:
                pid = int(PID_FILE.read_text().strip())
                os.kill(pid, signal.SIGTERM)
                time.sleep(0.5)
            except Exception:
                pass
        self._update_buttons()
        self.status_label.config(text="⏸ 守护进程已停止")

    def _save_settings_silent(self):
        cfg = dict(self.config)
        cfg["target_keywords"] = [k.strip() for k in self.keywords_var.get().split(",") if k.strip()]
        cfg["group_name"] = self.group_var.get()
        cfg["delay_threshold_ms"] = self.delay_var.get()
        cfg["auto_switch_timeout_s"] = self.timeout_var.get()
        save_config(cfg)
        self.config = cfg

    def _update_buttons(self):
        running = is_daemon_running()
        if running:
            self.start_btn.config(state="disabled")
            self.stop_btn.config(state="normal")
        else:
            self.start_btn.config(state="normal")
            self.stop_btn.config(state="disabled")

    # ── 状态轮询 ──

    def _start_polling(self):
        self._polling = True
        t = threading.Thread(target=self._poll_loop, daemon=True)
        t.start()

    def _poll_loop(self):
        while self._polling:
            self._update_buttons()
            state = load_state()
            if state != self._last_state:
                self._last_state = state
                self.root.after(0, self._refresh_status, state)
            time.sleep(3)

    def _refresh_status(self, state: dict):
        status = state.get("status", "unknown")
        if status == "ok":
            self.status_label.config(text="✅ 线路正常")
        elif status == "needs_switch":
            self.status_label.config(text="⚠️ 需要切换")
        elif status == "switched":
            self.status_label.config(text="🔄 已切换")
        elif status == "error":
            self.status_label.config(text="❌ 错误")

        current = state.get("current_node", "-")
        delay = state.get("current_delay_ms", "-")
        country = state.get("last_verified_country", "-")
        self.node_label.config(text=f"当前节点: {current}")
        self.delay_label.config(text=f"延迟: {delay}ms" if delay != "-" else "延迟: -")
        self.ip_label.config(text=f"出口 IP: {country}")

        # 运行时间（从守护进程 PID 判断）
        running = is_daemon_running()
        if running:
            self.uptime_label.config(text="守护进程: 运行中")
        else:
            self.uptime_label.config(text="守护进程: 未运行")

    def run(self):
        self.root.mainloop()


def main():
    try:
        gui = GuardianGUI()
        gui.run()
    except Exception as e:
        import traceback
        msg = traceback.format_exc()
        print(msg, file=sys.stderr)
        # Also write to a file so we can debug
        with open(Path.home() / ".clash-node-lock/gui_error.log", "w") as f:
            f.write(msg)
        # Fallback: show error in tkinter window
        import tkinter as tk
        root = tk.Tk()
        root.title("Clash Node Lock - Error")
        tk.Label(root, text=f"启动失败:\n{str(e)}", fg="red", wraplength=400).pack(padx=20, pady=20)
        tk.Button(root, text="关闭", command=root.destroy).pack()
        root.mainloop()


if __name__ == "__main__":
    main()