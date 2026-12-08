#!/bin/sh
# Adds Pomodoro to the application menu so it can be started from the desktop.
# Usage: sh install-linux.sh [log folder]
set -eu

app_dir="$(cd "$(dirname "$0")" && pwd)"
desktop_file="$HOME/.local/share/applications/pomodoro.desktop"

exec_line="/usr/bin/python3 \"$app_dir/pomodoro.py\""
if [ $# -ge 1 ]; then
    exec_line="$exec_line --log-dir \"$1\""
fi

mkdir -p "$(dirname "$desktop_file")"
cat > "$desktop_file" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Pomodoro
Comment=Small always-on-top Pomodoro timer
Exec=$exec_line
Icon=$app_dir/assets/icon-256.png
Terminal=false
Categories=Utility;
StartupWMClass=Pomodoro
DESKTOP

echo "Installed $desktop_file"
