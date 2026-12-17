# Clash Node Lock 🔒

> 锁定 Clash Verge 线路到指定区域 · 全自动 · 跨平台

[![Release](https://img.shields.io/github/v/release/platxuanpu/clash-node-lock)](https://github.com/platxuanpu/clash-node-lock/releases)

## 📥 下载

| 平台 | 方式 | 说明 |
|---|---|---|
| 🍎 macOS | `git clone` → 双击 `.command` | 首次右键 → 打开，之后直接双击 |
| 🪟 Windows | [install.bat](https://raw.githubusercontent.com/platxuanpu/clash-node-lock/main/scripts/install.bat) | 右键另存为 → 双击 |
| 🐧 Linux | `git clone` | 见下方 |

## 🚀 安装

```bash
# macOS / Linux
git clone https://github.com/platxuanpu/clash-node-lock.git ~/clash-node-lock
cd ~/clash-node-lock

# 双击 ClashNodeLock.command 启动面板
# 或命令行：
python3 -m clash_node_lock --gui
```

```batch
:: Windows
git clone https://github.com/platxuanpu/clash-node-lock.git %USERPROFILE%\clash-node-lock
cd %USERPROFILE%\clash-node-lock
python -m clash_node_lock --gui
```

## 📖 命令

```bash
python -m clash_node_lock              # 启动守护
python -m clash_node_lock --gui        # 控制面板
python -m clash_node_lock --status     # 查看状态
python -m clash_node_lock --stop       # 停止
```

## ✨ 功能

- 🔍 每 5 分钟检测节点区域
- ⚡ 延迟测试，自动找更优节点
- 🔔 系统通知（macOS / Windows / Linux）
- ⏱️ 紧急漂移立即切换
- 🖥️ tkinter 控制面板
- 🔄 订阅切换 / Clash Verge 升级自动适配
- 📦 零 pip 依赖

## 📄 License

MIT © platxuanpu
