# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project overview

番茄钟 (Pomodoro Timer) — a Python/tkinter GUI countdown timer with work (25 min), short break (5 min), and long break (15 min) modes. After every 4 work sessions, a long break is triggered automatically. Windows only.

## Running the app

```bash
# GUI mode (no console window) — preferred
start "" H:/develop/python/pythonw.exe pomodoro/pomodoro.py

# Debug mode (with console, for seeing errors)
H:/develop/python/python.exe pomodoro/pomodoro.py
```

Python 3.13 is at `H:/develop/python/`. The app requires `tkinter` and `winsound` — both are stdlib on Windows Python distributions.

## Architecture

- `pomodoro/pomodoro.py` — the full application: timer logic, tkinter UI (circular progress arc, mode switching, always-on-top), sound alerts via `winsound.Beep`. Single file, single class `PomodoroTimer`.
- `pomodoro/番茄钟.vbs` — VBScript launcher that locates `pythonw.exe` via registry / common paths / PATH, then runs `pomodoro.py` silently (no console). Useful as a desktop shortcut target.
- No tests, no build step, no package dependencies beyond Python stdlib.

## Key details

- `pythonw.exe` is used for GUI launch to suppress the console window; use `python.exe` only when debugging stdout/stderr.
- Audio alerts use `winsound.Beep` — requires a physical speaker/headphones connected; won't work over RDP.
- Window position is auto-centered. Window size is fixed at 380×480.
