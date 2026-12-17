#!/usr/bin/env bash
# ClashNodeLock.command — 双击启动
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"
xattr -dr com.apple.quarantine "$DIR" 2>/dev/null || true
/usr/bin/python3 -m clash_node_lock &
sleep 1
/usr/bin/python3 -m clash_node_lock --gui
