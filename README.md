# Clash Node Lock 🔒

> 锁定 Clash Verge 线路到指定区域 · 全自动 · 跨平台

[![Release](https://img.shields.io/github/v/release/platxuanpu/clash-node-lock)](https://github.com/platxuanpu/clash-node-lock/releases)

## 功能

- 🔍 每 5 分钟自动检测节点是否在目标区域
- ⚡ 测试延迟，质量下降自动找更优节点
- 🔔 系统通知（macOS / Windows / Linux）
- ⏱️ 紧急漂移/节点失效立即切换，非紧急超时自动切换
- 🖥️ 图形控制面板：`python main.py --gui`
- 🔄 订阅切换 / Clash Verge 升级自动适配
- 🌍 跨平台，零 pip 依赖

## 安装

### macOS
```bash
git clone https://github.com/platxuanpu/clash-node-lock.git ~/clash-node-lock
cd ~/clash-node-lock
python3 -m clash_node_lock &
```

### Windows
```batch
git clone https://github.com/platxuanpu/clash-node-lock.git %USERPROFILE%\clash-node-lock
cd %USERPROFILE%\clash-node-lock
python -m clash_node_lock
```
或双击运行 `scripts\install.bat`（含开机自启）。

## 使用

```bash
python -m clash_node_lock              # 启动守护
python -m clash_node_lock --gui        # 控制面板
python -m clash_node_lock --status     # 查看状态
python -m clash_node_lock --stop       # 停止
```

## 控制面板

选择目标区域（台湾/香港/日本/新加坡/美国/自定义）→ 自动检测代理组 → 一键启动

## License

MIT © platxuanpu