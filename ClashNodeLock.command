#!/usr/bin/env bash
# ClashNodeLock.command — 一键启动
#
# 双击此文件即可在菜单栏启动 Clash Node Lock。
# 首次运行可能需要右键 → 打开（仅一次）。
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"

# 清除隔离标记：首次右键打开后，之后双击不再弹窗
xattr -dr com.apple.quarantine "$DIR" 2>/dev/null || true

# 编译 Swift 菜单栏（如未编译）
if [ ! -f "$DIR/clash_node_lock/ClashNodeLockBar" ]; then
    echo "编译中..."
    xcrun swiftc "$DIR/clash_node_lock/menu_bar.swift" -o "$DIR/clash_node_lock/ClashNodeLockBar" 2>&1
fi

xattr -d com.apple.quarantine "$DIR/clash_node_lock/ClashNodeLockBar" 2>/dev/null || true
"$DIR/clash_node_lock/ClashNodeLockBar" &
echo "🔒 已在菜单栏启动"