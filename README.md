# Clash Node Lock 🔒

> 锁定 Clash Verge 线路到指定区域 · 全自动 · 24 小时不漂移

## 功能

- 🔍 每 5 分钟自动检测当前节点是否在目标区域
- ⚡ 测试节点延迟，质量下降自动找更优节点
- 🔔 切换前弹出 macOS 系统通知
- ⏱️ 紧急情况（漂移/节点失效）立即切换，非紧急情况超时自动切换
- 📍 定期检测出口 IP 国家，双重保障
- 🖥️ 图形控制面板（`python3 main.py --gui`）
- 🔄 订阅切换自动适配（代理组自动发现 + 节点列表变化检测）
- 🔌 Clash Verge 升级自动适配（socket 路径自动发现）

## 安装（macOS）

```bash
git clone https://github.com/platxuanpu/clash-taiwan-guard.git ~/clash-taiwan-guard
cd ~/clash-taiwan-guard
python3 -m clash_taiwan_guard &
```

## 使用

```bash
# 启动守护进程
python3 -m clash_taiwan_guard

# 打开控制面板
python3 -m clash_taiwan_guard --gui

# 查看状态
python3 -m clash_taiwan_guard --status

# 停止
python3 -m clash_taiwan_guard --stop
```

## 控制面板

图形界面支持：
- 选择目标区域（台湾/香港/日本/新加坡/美国/自定义）
- 自动检测代理组（点击「重新检测代理组」）
- 延迟阈值和切换超时滑块
- 实时状态显示
- 一键启动/停止守护进程
- 设置保存到 `~/.clash-node-lock/config.json`

## Clash Verge 升级 / 订阅切换

无需手动干预：
- **Socket 路径**：自动扫描 `/var/run/clash-verge-service/`、TMPDIR、lsof
- **代理组变化**：当前代理组不存在时，自动发现最大的 Selector 组
- **节点列表变化**：检测到当前节点不在列表中，立即重锁

## 依赖

- Python 3.9+（macOS 自带）
- Clash Verge / mihomo
- 零 pip 依赖（纯标准库）

## License

MIT © platxuanpu