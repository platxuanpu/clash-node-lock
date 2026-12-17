# Clash Node Lock 🔒

> 锁定 Clash Verge 线路到指定区域 · 全自动 · 跨平台

[![Release](https://img.shields.io/github/v/release/platxuanpu/clash-node-lock)](https://github.com/platxuanpu/clash-node-lock/releases)

## 📥 macOS 安装

```bash
git clone https://github.com/platxuanpu/clash-node-lock.git ~/clash-node-lock
SUDO_ASKPASS="$__hermes_sudo_dir/a" sudo "${__hermes_sudo_o[@]}" xattr -cr ~/clash-node-lock
```

然后双击 `ClashNodeLock.app`（在 Finder 中找到它）。

### 或从 Release 下载

1. 下载 [ClashNodeLock.zip](https://github.com/platxuanpu/clash-node-lock/releases/latest)
2. 解压到任意位置
3. 终端运行 `sudo xattr -cr /解压路径/clash-node-lock`
4. 双击 `ClashNodeLock.app`

## 🪟 Windows

```batch
git clone https://github.com/platxuanpu/clash-node-lock.git %USERPROFILE%\clash-node-lock
cd %USERPROFILE%\clash-node-lock
python -m clash_node_lock --gui
```

## ✨ 功能

- 🔍 每 5 分钟检测节点区域
- ⚡ 延迟测试，自动切换更优节点
- 🔔 系统通知
- 🖥️ tkinter 控制面板
- 🔄 订阅切换 / Clash Verge 升级自动适配
- 📦 零 pip 依赖

## 📄 License

MIT © platxuanpu
