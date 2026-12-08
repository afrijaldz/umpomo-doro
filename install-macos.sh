#!/bin/sh
# Builds ~/Applications/Pomodoro.app so it can be started from Launchpad, Spotlight, or the Dock.
# Usage: sh install-macos.sh [log folder]
set -eu

app_dir="$(cd "$(dirname "$0")" && pwd)"
python="$(command -v python3)"
bundle="$HOME/Applications/Pomodoro.app"

log_args=""
if [ $# -ge 1 ]; then
    log_args="--log-dir \"$1\""
fi

mkdir -p "$bundle/Contents/MacOS" "$bundle/Contents/Resources"

# Build the .icns icon from the 1024 px PNG.
iconset="$(mktemp -d)/Pomodoro.iconset"
mkdir -p "$iconset"
for size in 16 32 128 256 512; do
    sips -z $size $size "$app_dir/assets/icon-1024.png" --out "$iconset/icon_${size}x${size}.png" >/dev/null
    double=$((size * 2))
    sips -z $double $double "$app_dir/assets/icon-1024.png" --out "$iconset/icon_${size}x${size}@2x.png" >/dev/null
done
iconutil -c icns "$iconset" -o "$bundle/Contents/Resources/Pomodoro.icns"

cat > "$bundle/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleName</key><string>Pomodoro</string>
  <key>CFBundleIdentifier</key><string>local.pomodoro</string>
  <key>CFBundleExecutable</key><string>Pomodoro</string>
  <key>CFBundleIconFile</key><string>Pomodoro</string>
  <key>CFBundlePackageType</key><string>APPL</string>
</dict>
</plist>
PLIST

cat > "$bundle/Contents/MacOS/Pomodoro" <<LAUNCHER
#!/bin/sh
exec "$python" "$app_dir/pomodoro.py" $log_args
LAUNCHER
chmod +x "$bundle/Contents/MacOS/Pomodoro"

echo "Installed $bundle (Python: $python)"
