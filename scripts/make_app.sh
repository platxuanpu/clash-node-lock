#!/usr/bin/env bash
# 构建 macOS .app 捆绑包
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
APP_NAME="ClashTaiwanGuard"
APP_DIR="$PROJECT_DIR/dist/$APP_NAME.app"
CONTENTS="$APP_DIR/Contents"
MACOS_DIR="$CONTENTS/MacOS"
RESOURCES_DIR="$CONTENTS/Resources"

echo "🔨 构建 $APP_NAME.app..."

# 清理旧版本
rm -rf "$APP_DIR"
mkdir -p "$MACOS_DIR" "$RESOURCES_DIR"

# ── 生成可执行脚本（启动守护进程） ──
cat > "$MACOS_DIR/$APP_NAME" << 'EXEC'
#!/usr/bin/env bash
# ClashTaiwanGuard.app — 点击启动守护进程

APP_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
PROJECT_DIR="$(dirname "$APP_DIR")"
PID_FILE="$HOME/.clash-taiwan-guard/daemon.pid"

# 检查是否已在运行
if [ -f "$PID_FILE" ]; then
    PID=$(cat "$PID_FILE" 2>/dev/null)
    if [ -n "$PID" ] && kill -0 "$PID" 2>/dev/null; then
        osascript -e "display notification \"守护进程已在运行 (PID $PID)\" with title \"Clash Taiwan Guardian\""
        exit 0
    fi
fi

# 启动守护进程
cd "$PROJECT_DIR" 2>/dev/null || cd "$HOME/clash-taiwan-guard"
export PYTHONPATH="$PROJECT_DIR:$HOME/clash-taiwan-guard:$PYTHONPATH"

/usr/bin/python3 -m clash_taiwan_guard >> /tmp/clash-taiwan-guard-app.log 2>&1 &
PID=$!
sleep 0.5

if kill -0 "$PID" 2>/dev/null; then
    osascript -e "display notification \"守护进程已启动 (PID $PID)\" with title \"Clash Taiwan Guardian\""
else
    osascript -e "display notification \"启动失败，查看 /tmp/clash-taiwan-guard-app.log\" with title \"Clash Taiwan Guardian\""
fi
EXEC

chmod +x "$MACOS_DIR/$APP_NAME"

# ── Info.plist ──
cat > "$CONTENTS/Info.plist" << 'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleExecutable</key>
    <string>ClashTaiwanGuard</string>
    <key>CFBundleIdentifier</key>
    <string>com.platxuanpu.clashtaiwan</string>
    <key>CFBundleName</key>
    <string>Clash Taiwan Guardian</string>
    <key>CFBundleDisplayName</key>
    <string>Clash Taiwan Guardian</string>
    <key>CFBundleVersion</key>
    <string>1.0.0</string>
    <key>CFBundleShortVersionString</key>
    <string>1.0.0</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>CFBundleInfoDictionaryVersion</key>
    <string>6.0</string>
    <key>LSMinimumSystemVersion</key>
    <string>10.14</string>
    <key>NSHighResolutionCapable</key>
    <true/>
    <key>LSUIElement</key>
    <false/>
</dict>
</plist>
PLIST

# ── 生成图标（Python 生成 PNG → 转 ICNS） ──
RESOURCES_DIR="$RESOURCES_DIR" python3 << 'PYICON'
import struct, zlib, os, sys

out_dir = os.environ.get('RESOURCES_DIR', '/tmp')
iconset = os.path.join(out_dir, 'icon.iconset')
os.makedirs(iconset, exist_ok=True)

def create_png(width, height):
    """生成盾牌图标 PNG。"""
    def chunk(chunk_type, data):
        c = chunk_type + data
        return struct.pack('>I', len(data)) + c + struct.pack('>I', zlib.crc32(c) & 0xFFFFFFFF)

    header = b'\x89PNG\r\n\x1a\n'
    ihdr = chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0))

    raw_data = b''
    BLUE = b'\x00\x00\xcc'
    RED  = b'\xcc\x00\x00'
    WHITE= b'\xff\xff\xff'
    DARK = b'\x1a\x1a\x2e'

    from math import sqrt
    for y in range(height):
        raw_data += b'\x00'
        for x in range(width):
            cx, cy = width // 2, height // 2
            d = sqrt((x - cx)**2 + (y - cy)**2)
            r = width * 0.42

            if d > r:
                raw_data += DARK
            elif y < height * 0.35:
                raw_data += RED
            elif y < height * 0.65:
                raw_data += WHITE
            else:
                raw_data += BLUE

    compressed = zlib.compress(raw_data)
    idat = chunk(b'IDAT', compressed)
    iend = chunk(b'IEND', b'')
    return header + ihdr + idat + iend

# 只生成必要尺寸以加速
sizes = [(16,1), (32,1), (32,2), (128,1), (128,2), (256,1), (256,2)]
for s, scale in sizes:
    real_s = s // scale if scale > 1 else s
    png_data = create_png(real_s, real_s)
    if scale == 1:
        fname = os.path.join(iconset, f'icon_{s}x{s}.png')
    else:
        fname = os.path.join(iconset, f'icon_{s//2}x{s//2}@2x.png')
    with open(fname, 'wb') as f:
        f.write(png_data)

print(f"Iconset created at {iconset} with {len(sizes)} sizes")
PYICON

# 将 iconset 转为 ICNS
iconutil -c icns "$RESOURCES_DIR/icon.iconset" -o "$RESOURCES_DIR/icon.icns" 2>/dev/null || {
    echo "⚠️  iconutil failed, using PNG fallback"
    # 如果 iconutil 不可用（不应发生），复制 PNG 作为备选
    cp "$RESOURCES_DIR/icon.iconset/icon_128x128.png" "$RESOURCES_DIR/icon.png" 2>/dev/null || true
}

echo "✅ $APP_NAME.app 构建完成"
echo "   路径: $APP_DIR"