# Clash Taiwan Guardian 🇹🇼

> 确保 Clash Verge 线路固定在台湾节点 · 全自动 · 24 小时不漂移

## 功能

- 🔍 每 5 分钟自动检测当前节点是否为台湾
- ⚡ 测试节点延迟，质量下降时自动找更好的台湾节点
- 🔔 切换前弹出 macOS 系统通知
- ⏱️ 10 分钟内未回复确认 → 自动切换（确保线路不漂移）
- 📍 定期检测出口 IP 国家，双重保障

## 安装（macOS）

### 一键安装

```bash
curl -fsSL https://raw.githubusercontent.com/platxuanpu/clash-taiwan-guard/main/scripts/install.sh | bash
```

或者手动：

```bash
git clone https://github.com/platxuanpu/clash-taiwan-guard.git
cd clash-taiwan-guard
python3 -m clash_taiwan_guard &
```

### 设置开机自启

安装脚本会自动创建 LaunchAgent，开机即启动。

## 使用

```bash
# 启动守护进程
python3 -m clash_taiwan_guard

# 查看状态
python3 -m clash_taiwan_guard --status

# 停止守护进程
python3 -m clash_taiwan_guard --stop

# 显示版本
python3 -m clash_taiwan_guard --version
```

## 双击运行（.app）

构建后会在 `dist/` 目录生成 `ClashTaiwanGuard.app`，双击即可启动。
停止请在终端运行 `python3 -m clash_taiwan_guard --stop`。

## 原理

```
┌─────────────────────────────────────────┐
│            守护进程（常驻）                │
│                                          │
│  每 5 分钟 ──────────────────────────┐   │
│                                     │   │
│  ┌─ 查询 mihomo API（Unix socket）──┤   │
│  │                                  │   │
│  ├─ 当前节点是否台湾？               │   │
│  │   ├─ 是 → 测延迟                 │   │
│  │   │   ├─ 延迟 OK → 静默          │   │
│  │   │   └─ 延迟高 → 通知用户        │   │
│  │   └─ 否 → 立即通知               │   │
│  │                                  │   │
│  ├─ 等待确认（10 分钟）              │   │
│  │   ├─ 用户确认 → 立即切换          │   │
│  │   └─ 超时 → 自动切换              │   │
│  │                                  │   │
│  └─ 切换后验证生效                   │   │
└─────────────────────────────────────────┘
```

## 依赖

- Python 3.9+（macOS 自带）
- Clash Verge / mihomo（需要开启外部控制器）
- 无需 pip 安装任何第三方包（纯标准库）

## License

MIT © platxuanpu