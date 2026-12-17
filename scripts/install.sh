#!/usr/bin/env bash
# Clash Node Lock - one-click installer
set -euo pipefail

REPO="platxuanpu/clash-taiwan-guard"
INSTALL_DIR="$HOME/clash-taiwan-guard"
LAUNCH_AGENT_DIR="$HOME/Library/LaunchAgents"
PLIST_NAME="com.platxuanpu.clashnodelock.plist"

echo "🔒 Clash Node Lock Installer"
echo "============================"
echo ""

if [ -d "$INSTALL_DIR" ]; then
    echo "Updating..."
    cd "$INSTALL_DIR"
    git pull 2>/dev/null || echo "  (no git, using existing files)"
else
    echo "Downloading..."
    git clone "https://github.com/$REPO.git" "$INSTALL_DIR" 2>/dev/null || {
        mkdir -p "$INSTALL_DIR"
        curl -fsSL "https://codeload.github.com/$REPO/tar.gz/main" | tar xz -C "$INSTALL_DIR" --strip-components=1
    }
fi
echo "OK: $INSTALL_DIR"

# Stop old daemon
PID_FILE="$HOME/.clash-node-lock/daemon.pid"
[ -f "$PID_FILE" ] && kill "$(cat "$PID_FILE")" 2>/dev/null && rm -f "$PID_FILE"

# Unload old LaunchAgent (from old name)
OLD_PLIST="$LAUNCH_AGENT_DIR/com.platxuanpu.clashtaiwan.plist"
[ -f "$OLD_PLIST" ] && launchctl unload "$OLD_PLIST" 2>/dev/null || true

# Install LaunchAgent
mkdir -p "$LAUNCH_AGENT_DIR"
cat > "$LAUNCH_AGENT_DIR/$PLIST_NAME" << PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.platxuanpu.clashnodelock</string>
    <key>ProgramArguments</key>
    <array>
        <string>/usr/bin/python3</string>
        <string>-m</string>
        <string>clash_taiwan_guard</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>WorkingDirectory</key>
    <string>$INSTALL_DIR</string>
</dict>
</plist>
PLIST

launchctl load "$LAUNCH_AGENT_DIR/$PLIST_NAME" 2>/dev/null || true
echo "OK: LaunchAgent installed"

# Build .app
bash "$INSTALL_DIR/scripts/make_app.sh" 2>/dev/null && echo "App: $INSTALL_DIR/dist/ClashNodeLock.app" || true

echo ""
echo "============================"
echo "  Clash Node Lock installed!"
echo "  GUI: $INSTALL_DIR/dist/ClashNodeLock.app"
echo "  Status: python3 -m clash_taiwan_guard --status"
echo "============================"