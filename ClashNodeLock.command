#!/usr/bin/env bash
# ClashNodeLock.command — 一键启动
#
# 双击此文件即可在菜单栏启动 Clash Node Lock。
# 首次运行可能需要右键 → 打开（仅一次）。
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"

# Compile Swift menu bar if not already built
if [ ! -f "$DIR/clash_node_lock/ClashNodeLockBar" ]; then
    echo "正在编译..."
    xcrun swiftc "$DIR/clash_node_lock/menu_bar.swift" -o "$DIR/clash_node_lock/ClashNodeLockBar" 2>&1
fi

"$DIR/clash_node_lock/ClashNodeLockBar" &
echo "已在菜单栏启动 🔒"