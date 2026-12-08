<p align="center"><img src="assets/icon-256.png" width="96" alt="Pomodoro icon"></p>

# umpomo-doro

A small Pomodoro timer for Linux and macOS that stays on top of other windows
and keeps a daily log of your focus sessions. One Python file, no dependencies
beyond Tkinter.

## Features

- Set focus minutes (1–180) and break minutes (1–60) with the − and + buttons,
  or scroll over the number.
- Play / pause (also the space bar), reset, and skip to the next phase.
- Pin keeps the window above other windows. It starts pinned; click it to
  unpin.
- When a phase ends, the timer switches phase, keeps running, and shows a
  desktop notification.
- Every finished phase is written to a daily log. The window shows today's
  completed focus sessions and focus time. The folder button opens the log
  folder.

A new duration takes effect right away if the current phase has not been
started; otherwise it applies from the next phase.

## Session log

The app writes one Markdown file per day per device:

```
~/Documents/pomodoro-logs/2026-12-08 my-laptop.md
```

The device's host name is in the file name, so two devices can sync the same
folder without writing to the same file. Each file has front matter for tools
that read it, then one table row per finished phase:

```markdown
---
date: 2026-12-08
device: my-laptop (Linux)
timezone: "+07:00"
source: pomodoro
---

| Start | End | Phase | Outcome | Planned (min) | Actual (min) | Pauses |
| --- | --- | --- | --- | --- | --- | --- |
| 09:00:04 | 09:25:04 | focus | completed | 25 | 25.0 | 0 |
| 09:25:04 | 09:30:04 | break | completed | 5 | 5.0 | 0 |
| 09:30:10 | 09:41:52 | focus | skipped | 25 | 9.3 | 2 |
```

- **Outcome**: `completed` (the timer ran out), `skipped`, `reset`, or `closed`
  (the app was closed during the phase). A phase that was never started is not
  logged.
- **Actual (min)**: running time only, without pauses.
- **Today** in the window counts `completed` focus rows and sums the focus
  minutes of all focus rows in today's file for this device.

To keep the logs somewhere else, for example inside a notes vault that syncs
between devices, pass a folder to the install script or to the app:

```sh
python3 pomodoro.py --log-dir "/path/to/notes/Pomodoro"
```

## Install as a desktop app

Run the install script once. After that, start Pomodoro from the application
menu like any other app. The launcher points at this folder, so run the script
again if you move the folder. The optional argument is the log folder.

### Linux

```sh
sh install-linux.sh                         # logs in ~/Documents/pomodoro-logs
sh install-linux.sh "/path/to/notes/Pomodoro"
```

This writes `~/.local/share/applications/pomodoro.desktop`, which starts the
app with the system Python (`/usr/bin/python3`). The system Python has Tkinter;
Homebrew Python on Linux does not. Find "Pomodoro" in the application menu and
pin it to the dock if you like.

Notifications use `notify-send` (package `libnotify-bin` on Debian/Ubuntu).

### macOS

```sh
brew install python-tk
sh install-macos.sh                         # logs in ~/Documents/pomodoro-logs
sh install-macos.sh "/path/to/notes/Pomodoro"
```

This builds `~/Applications/Pomodoro.app` with the app icon. It starts the app
with the `python3` found on your `PATH` when the script ran. Open it from
Spotlight or Launchpad and keep it in the Dock if you like. Run the script
again if that Python moves.

Notifications use `osascript`, which ships with macOS.

## Run from a terminal

```sh
/usr/bin/python3 pomodoro.py   # Linux
python3 pomodoro.py            # macOS
```

## Icons

The app icon and button images in `assets/` are drawn by
`tools/make_icons.py`. Run it only when you change an icon; it needs Pillow.
