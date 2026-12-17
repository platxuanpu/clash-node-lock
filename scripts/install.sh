#!/usr/bin/env bash
# Clash Taiwan Guardian — 一键安装脚本
set -euo pipefail

REPO="platxuanpu/clash-taiwan-guard"
INSTALL_DIR="$HOME/clash-taiwan-guard"
LAUNCH_AGENT_DIR="$HOME/Library/LaunchAgents"
PLIST_NAME="com.platxuanpu.clashtaiwan.plist"

echo "🇹🇼 Clash Taiwan Guardian 安装"
echo "=============================="
echo ""

# 1. 安装/更新
if [ -d "$INSTALL_DIR" ]; then
    echo "📦 更新已有安装..."
    cd "$INSTALL_DIR"
    if command -v git &>/dev/null; then
        git pull 2>/dev/null || echo "    (git pull failed, using existing files)"
    fi
else
    echo "📥 下载..."
    if command -v git &>/dev/null; then
        git clone "https://github.com/$REPO.git" "$INSTALL_DIR" 2>/dev/null || {
            echo "    git clone failed, trying tarball..."
            mkdir -p "$INSTALL_DIR"
            curl -fsSL "https://codeload.github.com/$REPO/tar.gz/main" | tar xz -C "$INSTALL_DIR" --strip-components=1
        }
    else
        mkdir -p "$INSTALL_DIR"
        curl -fsSL "https://codeload.github.com/$REPO/tar.gz/main" | tar xz -C "$INSTALL_DIR" --strip-components=1
    fi
fi

echo "✅ 文件就绪: $INSTALL_DIR"

# 2. 停止旧进程
echo "🛑 停止旧进程..."
PID_FILE="$HOME/.clash-taiwan-guard/daemon.pid"
if [ -f "$PID_FILE" ]; then
    PID=$(cat "$PID_FILE" 2>/dev/null || true)
    if [ -n "$PID" ]; then
        kill "$PID" 2>/dev/null || true
        echo "   已停止 PID $PID"
    fi
    rm -f "$PID_FILE"
fi

# 3. 卸载旧 LaunchAgent（如果存在）
OLD_PLIST="$LAUNCH_AGENT_DIR/$PLIST_NAME"
if [ -f "$OLD_PLIST" ]; then
    launchctl unload "$OLD_PLIST" 2>/dev/null || true
    echo "   已卸载旧 LaunchAgent"
fi

# 4. 安装 LaunchAgent
echo "🚀 安装开机自启..."
mkdir -p "$LAUNCH_AGENT_DIR"
cp "$INSTALL_DIR/scripts/$PLIST_NAME" "$OLD_PLIST"
launchctl load "$OLD_PLIST" 2>/dev/null || true
echo "✅ LaunchAgent 已安装"

# 5. 构建 .app
echo "📱 构建 .app..."
bash "$INSTALL_DIR/scripts/make_app.sh" 2>/dev/null && {
    echo "✅ App 已生成: $INSTALL_DIR/dist/ClashTaiwanGuard.app"
} || echo "⚠️  App 构建跳过（可手动构建）"

echo ""
echo "═══════════════════════════════════════"
echo "  ✅ Clash Taiwan Guardian 安装完成！"
echo ""
echo "  守护进程已启动并设为开机自启。"
echo "  双击 $INSTALL_DIR/dist/ClashTaiwanGuard.app 启动"
echo "  运行 python3 -m clash_taiwan_guard --status 查看状态"
echo "═══════════════════════════════════════"