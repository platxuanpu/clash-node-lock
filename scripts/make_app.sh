#!/usr/bin/env bash
# Build macOS .app bundle (shell script executable, no binary)
set -euo pipefail
D="$(cd "$(dirname "$0")/.." && pwd)"
A="$D/dist/ClashNodeLock.app"
C="$A/Contents"
rm -rf "$A" && mkdir -p "$C/MacOS" "$C/Resources"

cat > "$C/MacOS/ClashNodeLock" << 'EXEC'
#!/usr/bin/env bash
DIR="$(cd "$(dirname "$0")/../../.." && pwd)"
cd "$DIR" 2>/dev/null || cd "$HOME/clash-node-lock"
xattr -dr com.apple.quarantine "$DIR" 2>/dev/null || true
/usr/bin/python3 -m clash_node_lock &
sleep 1
/usr/bin/python3 -m clash_node_lock --gui
EXEC
chmod +x "$C/MacOS/ClashNodeLock"

cat > "$C/Info.plist" << 'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleExecutable</key><string>ClashNodeLock</string>
<key>CFBundleIdentifier</key><string>com.platxuanpu.clashnodelock</string>
<key>CFBundleName</key><string>Clash Node Lock</string>
<key>CFBundleVersion</key><string>1.2.0</string>
<key>CFBundlePackageType</key><string>APPL</string>
</dict></plist>
PLIST

RESOURCES_DIR="$C/Resources" python3 -c "
import struct,zlib,os;from math import sqrt
out=os.environ['RESOURCES_DIR'];isr=os.path.join(out,'icon.iconset');os.makedirs(isr,exist_ok=True)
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
" 2>/dev/null
iconutil -c icns "$C/Resources/icon.iconset" -o "$C/Resources/icon.icns" 2>/dev/null||true
xattr -cr "$A" 2>/dev/null||true
echo "Done: $A"
