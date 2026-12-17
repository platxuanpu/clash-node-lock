# Clash Node Lock 🔒

> 锁定 Clash Verge 线路到指定区域 · 全自动 · 跨平台

[![Release](https://img.shields.io/github/v/release/platxuanpu/clash-node-lock)](https://github.com/platxuanpu/clash-node-lock/releases)

## 📥 下载

| 平台 | 双击运行 | 说明 |
|---|---|---|
| 🍎 macOS | [源码包](https://github.com/platxuanpu/clash-node-lock/releases/latest) | 下载解压，双击 `ClashNodeLock.command` |
| 🪟 Windows | `install.bat` | 右键 → 另存为 → 双击 |
| 🐧 Linux | `git clone` | 见下方命令 |

**macOS 用户**：下载仓库后，双击 `ClashNodeLock.command`，首次可能会弹窗要求确认，点击「打开」即可。之后每次都直接运行。

**Windows 用户**：右键保存 [install.bat](https://raw.githubusercontent.com/platxuanpu/clash-node-lock/main/scripts/install.bat) → 双击运行。

## 🚀 命令行安装

```bash
# macOS / Linux
git clone https://github.com/platxuanpu/clash-node-lock.git ~/clash-node-lock
cd ~/clash-node-lock
python3 -m clash_node_lock &
```

```batch
:: Windows
git clone https://github.com/platxuanpu/clash-node-lock.git %USERPROFILE%\clash-node-lock
cd %USERPROFILE%\clash-node-lock
python -m clash_node_lock
```

## ✨ 功能

- 🔍 每 5 分钟自动检测节点是否在目标区域
- ⚡ 延迟测试，质量下降自动找更优节点
- 🔔 系统通知（macOS / Windows / Linux）
- ⏱️ 紧急漂移/节点失效立即切换
- 🖥️ 控制面板：`python main.py --gui`
- 🔄 订阅切换 / Clash Verge 升级自动适配
- 🍎 macOS 菜单栏实时状态图标

## 📖 命令

```bash
python -m clash_node_lock              # 启动守护
python -m clash_node_lock --gui        # 控制面板
python -m clash_node_lock --status     # 查看状态
python -m clash_node_lock --stop       # 停止
```

## 📄 License

MIT © platxuanpu