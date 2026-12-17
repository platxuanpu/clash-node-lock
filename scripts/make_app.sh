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

# 1. Compile Swift menu bar binary -> Resources (not main executable)
echo "  Compiling Swift..."
xcrun swiftc "$PROJECT_DIR/clash_node_lock/menu_bar.swift" \
  -o "$RESOURCES_DIR/$APP_NAME"Bar 2>&1
chmod +x "$RESOURCES_DIR/$APP_NAME"Bar

# Ad-hoc sign the Swift binary
codesign --force --sign - "$RESOURCES_DIR/$APP_NAME"Bar 2>/dev/null || true
echo "  Binary: $(wc -c < "$RESOURCES_DIR/$APP_NAME"Bar | tr -d ' ') bytes"

# 2. Main executable = shell script (bypasses Gatekeeper notarization)
cat > "$MACOS_DIR/$APP_NAME" << 'EXEC'
#!/usr/bin/env bash
DIR="$(cd "$(dirname "$0")" && pwd)"
exec "$DIR/../Resources/ClashNodeLockBar"
EXEC
chmod +x "$MACOS_DIR/$APP_NAME"

# 3. Info.plist
cat > "$CONTENTS/Info.plist" << PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleExecutable</key>
    <string>$APP_NAME</string>
    <key>CFBundleIdentifier</key>
    <string>com.platxuanpu.clashnodelock</string>
    <key>CFBundleName</key>
    <string>Clash Node Lock</string>
    <key>CFBundleDisplayName</key>
    <string>Clash Node Lock</string>
    <key>CFBundleVersion</key>
    <string>1.2.0</string>
    <key>CFBundleShortVersionString</key>
    <string>1.2.0</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>LSMinimumSystemVersion</key>
    <string>13.0</string>
    <key>LSUIElement</key>
    <true/>
</dict>
</plist>
PLIST

# 4. Icon
RESOURCES_DIR="$RESOURCES_DIR" python3 << 'PYICON'
import struct,zlib,os;from math import sqrt
out=os.environ.get('RESOURCES_DIR','/tmp')
isr=os.path.join(out,'icon.iconset');os.makedirs(isr,exist_ok=True)
def p(w,h):
    def c(t,d):v=t+d;return struct.pack('>I',len(d))+v+struct.pack('>I',zlib.crc32(v)&0xFFFFFFFF)
    r=b'';B,R,W,D=b'\x3a\x6e\xc4',b'\xd4\x44\x44',b'\xf0\xf0\xf0',b'\x1a\x1a\x2e'
    for y in range(h):
        r+=b'\x00'
        for x in range(w):
            d=sqrt((x-w/2)**2+(y-h/2)**2)
            if d>w*.44:r+=D
            elif y<h*.35:r+=R
            elif y<h*.65:r+=W
            else:r+=B
    return b'\x89PNG\r\n\x1a\n'+c(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+c(b'IDAT',zlib.compress(r))+c(b'IEND',b'')
for s,sc in [(16,1),(32,1),(32,2),(128,1),(128,2),(256,1),(256,2)]:
    rs=s//sc if sc>1 else s;fn=f'icon_{s}x{s}.png' if sc==1 else f'icon_{s//2}x{s//2}@2x.png'
    with open(os.path.join(isr,fn),'wb') as f:f.write(p(rs,rs))
PYICON
iconutil -c icns "$RESOURCES_DIR/icon.iconset" -o "$RESOURCES_DIR/icon.icns" 2>/dev/null || true

# Clear quarantine
xattr -cr "$APP_DIR" 2>/dev/null || true

echo "Done: $APP_DIR"