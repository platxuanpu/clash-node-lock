#!/usr/bin/env bash
# Build macOS .app bundle for Clash Node Lock
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
APP_NAME="ClashNodeLock"
APP_DIR="$PROJECT_DIR/dist/$APP_NAME.app"
CONTENTS="$APP_DIR/Contents"
MACOS_DIR="$CONTENTS/MacOS"
RESOURCES_DIR="$CONTENTS/Resources"

echo "Building $APP_NAME.app..."

rm -rf "$APP_DIR"
mkdir -p "$MACOS_DIR" "$RESOURCES_DIR"

# Executable script - launches the GUI
cat > "$MACOS_DIR/$APP_NAME" << 'EXEC'
#!/usr/bin/env bash
APP_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
PROJECT_DIR="$(dirname "$APP_DIR")"
cd "$PROJECT_DIR" 2>/dev/null || cd "$HOME/clash-taiwan-guard"
export PYTHONPATH="$PROJECT_DIR:$HOME/clash-taiwan-guard:$PYTHONPATH"
exec /usr/bin/python3 main.py --gui
EXEC

chmod +x "$MACOS_DIR/$APP_NAME"

# Info.plist
cat > "$CONTENTS/Info.plist" << 'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleExecutable</key>
    <string>ClashNodeLock</string>
    <key>CFBundleIdentifier</key>
    <string>com.platxuanpu.clashnodelock</string>
    <key>CFBundleName</key>
    <string>Clash Node Lock</string>
    <key>CFBundleDisplayName</key>
    <string>Clash Node Lock</string>
    <key>CFBundleVersion</key>
    <string>1.1.0</string>
    <key>CFBundleShortVersionString</key>
    <string>1.1.0</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>CFBundleInfoDictionaryVersion</key>
    <string>6.0</string>
    <key>LSMinimumSystemVersion</key>
    <string>10.14</string>
    <key>NSHighResolutionCapable</key>
    <true/>
</dict>
</plist>
PLIST

# Icon generation
RESOURCES_DIR="$RESOURCES_DIR" python3 << 'PYICON'
import struct, zlib, os
from math import sqrt

out_dir = os.environ.get('RESOURCES_DIR', '/tmp')
iconset = os.path.join(out_dir, 'icon.iconset')
os.makedirs(iconset, exist_ok=True)

def create_png(w, h):
    def chunk(t, d):
        c = t + d
        return struct.pack('>I', len(d)) + c + struct.pack('>I', zlib.crc32(c) & 0xFFFFFFFF)
    raw = b''
    for y in range(h):
        raw += b'\x00'
        for x in range(w):
            d = sqrt((x - w/2)**2 + (y - h/2)**2)
            if d > w * 0.44:
                raw += b'\x1a\x1a\x2e'
            elif y < h * 0.35:
                raw += b'\xd4\x44\x44'
            elif y < h * 0.65:
                raw += b'\xf0\xf0\xf0'
            else:
                raw += b'\x3a\x6e\xc4'
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')

for s, scale in [(16,1),(32,1),(32,2),(128,1),(128,2),(256,1),(256,2)]:
    rs = s // scale if scale > 1 else s
    png = create_png(rs, rs)
    fn = f'icon_{s}x{s}.png' if scale == 1 else f'icon_{s//2}x{s//2}@2x.png'
    with open(os.path.join(iconset, fn), 'wb') as f: f.write(png)
print(f"Iconset: {iconset}")
PYICON

iconutil -c icns "$RESOURCES_DIR/icon.iconset" -o "$RESOURCES_DIR/icon.icns" 2>/dev/null || true

echo "Done: $APP_DIR"