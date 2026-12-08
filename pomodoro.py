#!/usr/bin/env python3
"""A small always-on-top Pomodoro timer for Linux and macOS (Tkinter, no dependencies)."""

import argparse
import datetime
import socket
import subprocess
import sys
import time
import tkinter as tk
import tkinter.font as tkfont
from pathlib import Path

FOCUS = "focus"
BREAK = "break"

ASSETS = Path(__file__).resolve().parent / "assets"
DEFAULT_LOG_DIR = Path.home() / "Documents" / "pomodoro-logs"

BG = "#1c1c22"  # must match BG in tools/make_icons.py
SURFACE = "#2b2b33"
SURFACE_HOVER = "#3a3a44"
TEXT = "#f4f4f6"
MUTED = "#8e8e9a"
ACCENT = {FOCUS: "#ff6b5b", BREAK: "#3ccb9a"}
ACCENT_HOVER = {FOCUS: "#ff8577", BREAK: "#5ad8ad"}

FONT_CHOICES = ["SF Pro Display", "Helvetica Neue", "Inter", "Ubuntu", "Cantarell", "Noto Sans", "DejaVu Sans"]

TICK_MS = 200
FOCUS_RANGE = (1, 180)
BREAK_RANGE = (1, 60)


def notify(title, message):
    if sys.platform == "darwin":
        script = f'display notification "{message}" with title "{title}" sound name "Glass"'
        subprocess.Popen(["osascript", "-e", script])
    else:
        subprocess.Popen(["notify-send", "-a", "Pomodoro", "-i", str(ASSETS / "icon-128.png"), title, message])


def open_folder(path):
    opener = "open" if sys.platform == "darwin" else "xdg-open"
    subprocess.Popen([opener, str(path)])


def format_minutes(minutes):
    hours, mins = divmod(round(minutes), 60)
    if hours:
        return f"{hours}h {mins}m"
    return f"{mins}m"


def pick_font_family():
    families = set(tkfont.families())
    for name in FONT_CHOICES:
        if name in families:
            return name
    return "TkDefaultFont"


class SessionLog:
    """Writes one Markdown file per day per device, with one table row per finished phase.

    The host name is in the file name so two devices that sync the same folder
    never write to the same file.
    """

    def __init__(self, log_dir):
        self.log_dir = log_dir
        self.host = socket.gethostname().split(".")[0]
        system = "macOS" if sys.platform == "darwin" else "Linux"
        self.device = f"{self.host} ({system})"

    def path_for(self, day):
        return self.log_dir / f"{day.isoformat()} {self.host}.md"

    def append(self, started_at, ended_at, phase, outcome, planned_seconds, actual_seconds, pauses):
        path = self.path_for(started_at.date())
        if not path.exists():
            self.log_dir.mkdir(parents=True, exist_ok=True)
            path.write_text(self.header(started_at))
        row = (
            f"| {started_at:%H:%M:%S} | {ended_at:%H:%M:%S} | {phase} | {outcome} "
            f"| {planned_seconds / 60:g} | {actual_seconds / 60:.1f} | {pauses} |\n"
        )
        with path.open("a") as file:
            file.write(row)

    def header(self, started_at):
        day = started_at.date().isoformat()
        offset = started_at.strftime("%z")
        timezone = f"{offset[:3]}:{offset[3:]}"
        return (
            "---\n"
            f"date: {day}\n"
            f"device: {self.device}\n"
            f"timezone: \"{timezone}\"\n"
            "source: pomodoro\n"
            "---\n\n"
            f"# Pomodoro log {day} · {self.device}\n\n"
            "One row per finished phase. Outcome is `completed` (the timer ran out), "
            "`skipped`, `reset`, or `closed` (the app was closed during the phase). "
            "Actual minutes count running time only, without pauses.\n\n"
            "| Start | End | Phase | Outcome | Planned (min) | Actual (min) | Pauses |\n"
            "| --- | --- | --- | --- | --- | --- | --- |\n"
        )

    def today_focus(self):
        """Returns (completed focus sessions, focused minutes) from today's file."""
        path = self.path_for(datetime.date.today())
        sessions = 0
        minutes = 0.0
        if not path.exists():
            return sessions, minutes
        for line in path.read_text().splitlines():
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if len(cells) != 7 or cells[2] != FOCUS:
                continue
            minutes += float(cells[5])
            if cells[3] == "completed":
                sessions += 1
        return sessions, minutes


class ImageButton(tk.Label):
    """A flat round button.

    The image is a white icon on a see-through circle with corners painted in BG,
    so the label colour behind it becomes the button colour.
    """

    def __init__(self, parent, image, command, color, hover_color):
        super().__init__(parent, image=image, bg=color, bd=0, padx=0, pady=0, cursor="hand2")
        self.command = command
        self.color = color
        self.hover_color = hover_color
        self.hovering = False
        self.bind("<Enter>", lambda event: self.set_hover(True))
        self.bind("<Leave>", lambda event: self.set_hover(False))
        self.bind("<Button-1>", lambda event: self.command())

    def set_hover(self, hovering):
        self.hovering = hovering
        self.configure(bg=self.hover_color if hovering else self.color)

    def set_colors(self, color, hover_color):
        self.color = color
        self.hover_color = hover_color
        self.set_hover(self.hovering)


class Pomodoro:
    def __init__(self, root, log):
        self.root = root
        self.log = log

        self.focus_minutes = 25
        self.break_minutes = 5
        self.phase = FOCUS
        self.running = False
        self.started = False  # True once the current phase has been started at least once
        self.pinned = True
        self.end_time = 0.0  # monotonic time when the current phase ends, valid while running
        self.planned_seconds = self.phase_seconds()
        self.remaining = self.planned_seconds
        self.phase_started_at = None  # wall clock time of the first start of the current phase
        self.pauses = 0
        self.today_sessions, self.today_minutes = log.today_focus()

        family = pick_font_family()

        self.images = {}
        for name in ("play", "pause", "reset", "skip", "pin", "folder", "minus", "plus", "icon-128"):
            self.images[name] = tk.PhotoImage(file=str(ASSETS / f"{name}.png"))

        root.title("Pomodoro")
        root.configure(bg=BG)
        root.attributes("-topmost", True)
        root.resizable(False, False)
        root.iconphoto(True, self.images["icon-128"])
        root.protocol("WM_DELETE_WINDOW", self.close)

        frame = tk.Frame(root, bg=BG, padx=16, pady=12)
        frame.pack(fill="both", expand=True)

        top = tk.Frame(frame, bg=BG)
        top.pack(fill="x")
        self.phase_label = tk.Label(top, bg=BG, font=(family, 10, "bold"))
        self.phase_label.pack(side="left")
        self.folder_button = ImageButton(top, self.images["folder"], self.open_logs, SURFACE, SURFACE_HOVER)
        self.folder_button.pack(side="right")
        self.pin_button = ImageButton(top, self.images["pin"], self.toggle_pin, SURFACE, SURFACE_HOVER)
        self.pin_button.pack(side="right", padx=(0, 6))

        self.time_label = tk.Label(frame, bg=BG, fg=TEXT, font=(family, 44, "bold"))
        self.time_label.pack(pady=(2, 0))
        self.today_label = tk.Label(frame, bg=BG, fg=MUTED, font=(family, 9))
        self.today_label.pack()

        steppers = tk.Frame(frame, bg=BG)
        steppers.pack(pady=10)
        self.focus_value = self.stepper(steppers, "Focus", family, FOCUS)
        tk.Frame(steppers, bg=BG, width=14).pack(side="left")
        self.break_value = self.stepper(steppers, "Break", family, BREAK)

        controls = tk.Frame(frame, bg=BG)
        controls.pack()
        ImageButton(controls, self.images["reset"], self.reset, SURFACE, SURFACE_HOVER).pack(side="left")
        self.play_button = ImageButton(controls, self.images["play"], self.toggle, ACCENT[FOCUS], ACCENT_HOVER[FOCUS])
        self.play_button.pack(side="left", padx=14)
        ImageButton(controls, self.images["skip"], self.skip, SURFACE, SURFACE_HOVER).pack(side="left")

        root.bind("<space>", lambda event: self.toggle())

        self.render()
        self.tick()

    def stepper(self, parent, title, family, phase):
        tk.Label(parent, text=title, bg=BG, fg=MUTED, font=(family, 9)).pack(side="left", padx=(0, 6))
        ImageButton(parent, self.images["minus"], lambda: self.change_minutes(phase, -1), SURFACE, SURFACE_HOVER).pack(side="left")
        value = tk.Label(parent, bg=BG, fg=TEXT, width=3, font=(family, 11, "bold"))
        value.pack(side="left")
        ImageButton(parent, self.images["plus"], lambda: self.change_minutes(phase, 1), SURFACE, SURFACE_HOVER).pack(side="left")
        # Mouse wheel over the number: <MouseWheel> on macOS, buttons 4 and 5 on Linux.
        value.bind("<MouseWheel>", lambda event: self.change_minutes(phase, 1 if event.delta > 0 else -1))
        value.bind("<Button-4>", lambda event: self.change_minutes(phase, 1))
        value.bind("<Button-5>", lambda event: self.change_minutes(phase, -1))
        return value

    def phase_seconds(self):
        if self.phase == FOCUS:
            return self.focus_minutes * 60
        return self.break_minutes * 60

    def change_minutes(self, phase, step):
        if phase == FOCUS:
            low, high = FOCUS_RANGE
            self.focus_minutes = min(high, max(low, self.focus_minutes + step))
        else:
            low, high = BREAK_RANGE
            self.break_minutes = min(high, max(low, self.break_minutes + step))
        # A new duration only replaces the countdown when the current phase has not started yet.
        if not self.started:
            self.planned_seconds = self.phase_seconds()
            self.remaining = self.planned_seconds
        self.render()

    def toggle(self):
        if self.running:
            self.remaining = self.end_time - time.monotonic()
            self.running = False
            self.pauses += 1
        else:
            if not self.started:
                self.phase_started_at = datetime.datetime.now().astimezone()
                self.started = True
            self.end_time = time.monotonic() + self.remaining
            self.running = True
        self.render()

    def toggle_pin(self):
        self.pinned = not self.pinned
        self.root.attributes("-topmost", self.pinned)
        self.render()

    def open_logs(self):
        self.log.log_dir.mkdir(parents=True, exist_ok=True)
        open_folder(self.log.log_dir)

    def reset(self):
        self.finish_phase("reset")
        self.running = False
        self.begin_phase()
        self.render()

    def skip(self):
        self.finish_phase("skipped")
        self.switch_phase()

    def close(self):
        self.finish_phase("closed")
        self.root.destroy()

    def finish_phase(self, outcome):
        """Logs the current phase if it was ever started."""
        if not self.started:
            return
        if self.running:
            self.remaining = self.end_time - time.monotonic()
        actual_seconds = self.planned_seconds - max(0.0, self.remaining)
        ended_at = datetime.datetime.now().astimezone()
        self.log.append(self.phase_started_at, ended_at, self.phase, outcome,
                        self.planned_seconds, actual_seconds, self.pauses)
        if self.phase == FOCUS:
            self.today_sessions, self.today_minutes = self.log.today_focus()

    def begin_phase(self):
        """Starts a fresh countdown for the current phase; it keeps running if the timer was running."""
        self.planned_seconds = self.phase_seconds()
        self.remaining = self.planned_seconds
        self.pauses = 0
        self.started = self.running
        if self.running:
            self.phase_started_at = datetime.datetime.now().astimezone()
            self.end_time = time.monotonic() + self.remaining

    def switch_phase(self):
        self.phase = BREAK if self.phase == FOCUS else FOCUS
        self.begin_phase()
        self.render()

    def tick(self):
        if self.running:
            self.remaining = self.end_time - time.monotonic()
            if self.remaining <= 0:
                self.remaining = 0.0
                self.finish_phase("completed")
                if self.phase == FOCUS:
                    notify("Focus done", f"Take a {self.break_minutes} minute break.")
                else:
                    notify("Break over", "Time to focus.")
                self.root.bell()
                self.switch_phase()
            self.render()
        self.root.after(TICK_MS, self.tick)

    def render(self):
        # Round up so the display shows 25:00 right after start, not 24:59.
        seconds = max(0, int(self.remaining + 0.999))
        minutes, secs = divmod(seconds, 60)
        clock = f"{minutes:02d}:{secs:02d}"

        accent = ACCENT[self.phase]
        state = "  ·  paused" if self.started and not self.running else ""
        self.phase_label.configure(text=f"● {self.phase.upper()}{state}", fg=accent)
        self.time_label.configure(text=clock)
        self.focus_value.configure(text=str(self.focus_minutes))
        self.break_value.configure(text=str(self.break_minutes))

        sessions = "session" if self.today_sessions == 1 else "sessions"
        self.today_label.configure(text=f"Today: {self.today_sessions} {sessions} · {format_minutes(self.today_minutes)} focus")

        self.play_button.configure(image=self.images["pause" if self.running else "play"])
        self.play_button.set_colors(accent, ACCENT_HOVER[self.phase])
        if self.pinned:
            self.pin_button.set_colors(accent, ACCENT_HOVER[self.phase])
        else:
            self.pin_button.set_colors(SURFACE, SURFACE_HOVER)
        self.root.title(f"{clock} {self.phase}")


def main():
    parser = argparse.ArgumentParser(description="Small always-on-top Pomodoro timer.")
    parser.add_argument("--log-dir", type=Path, default=DEFAULT_LOG_DIR,
                        help=f"folder for the daily session logs (default: {DEFAULT_LOG_DIR})")
    args = parser.parse_args()

    root = tk.Tk(className="pomodoro")  # sets WM_CLASS so the launcher icon matches the window
    Pomodoro(root, SessionLog(args.log_dir.expanduser()))
    root.mainloop()


if __name__ == "__main__":
    main()
