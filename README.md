# Clash Node Lock 🔒

> 锁定 Clash Verge 线路到指定区域 · 全自动 · 跨平台

[![Release](https://img.shields.io/github/v/release/platxuanpu/clash-node-lock)](https://github.com/platxuanpu/clash-node-lock/releases)

## 📥 下载

| 平台 | 下载 | 说明 |
|---|---|---|
| 🍎 macOS | [ClashNodeLock.zip](https://github.com/platxuanpu/clash-node-lock/releases/latest/download/ClashNodeLock.zip) | 解压后双击 `ClashNodeLock.app`，菜单栏出现 🔒 图标 |
| 🪟 Windows | [install.bat](https://raw.githubusercontent.com/platxuanpu/clash-node-lock/main/scripts/install.bat) | 右键「另存为」→ 双击运行，含开机自启 |
| 🐧 Linux | `git clone` | 见下方 |

或通过命令行安装：

**macOS**
```bash
git clone https://github.com/platxuanpu/clash-node-lock.git ~/clash-node-lock
cd ~/clash-node-lock
python3 -m clash_node_lock &
```

**Windows**
```batch
git clone https://github.com/platxuanpu/clash-node-lock.git %USERPROFILE%\clash-node-lock
cd %USERPROFILE%\clash-node-lock
python -m clash_node_lock
```

## ✨ 功能

- 🔍 每 5 分钟自动检测节点是否在目标区域
- ⚡ 测试延迟，质量下降自动找更优节点
- 🔔 系统通知（macOS / Windows / Linux）
- ⏱️ 紧急漂移/节点失效立即切换
- 🖥️ 控制面板：`python main.py --gui`
- 🔄 订阅切换 / Clash Verge 升级自动适配
- 🍎 macOS 原生菜单栏状态提示

## 📖 使用

```bash
python -m clash_node_lock              # 启动守护
python -m clash_node_lock --gui        # 控制面板
python -m clash_node_lock --status     # 查看状态
python -m clash_node_lock --stop       # 停止
```

## 📋 依赖

- Python 3.9+
- Clash Verge / mihomo
- 零 pip 依赖

## 🔧 常见问题

### macOS 提示「已损坏，无法打开」

这是 Gatekeeper 拦截未签名应用。右键（或 Control+点击）`ClashNodeLock.app` → **打开** → 在弹窗中点击「打开」即可。

或终端运行：
```bash
xattr -cr ~/clash-node-lock/dist/ClashNodeLock.app
```

## 📄 License

MIT © platxuanpu