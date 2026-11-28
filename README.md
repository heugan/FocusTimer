# FocusTimer
Small Pomodoro like timer to help you keep focused.

A Windows desktop timer for the [Pomodoro Technique](https://en.wikipedia.org/wiki/Pomodoro_Technique),
written in Python with Tkinter (no third-party dependencies).

## Features
- Pomodoro (25 min), Short Break (5 min) and Long Break (15 min) defaults, all adjustable
- Start / Pause, Reset and Skip; when a period ends the timer waits at 00:00 and Skip becomes
  **Next**, which switches to the next period and starts it
- Automatic cycle: short break after each pomodoro, long break after every 4 (configurable)
- Session card showing the steps of the cycle, the current period's progress and what comes next
- Soft "summer morning sky" gradient per mode
- Alert sound (Chime, Alarm, Digital beep) with a Test button, adjustable volume (default 50 %)
  and length (default 5 s); the window comes to the front when a period ends
- Settings in their own view behind the ⚙ icon, saved to `%APPDATA%\Pomodoro\settings.json`
- Optional tasks and monthly work log, with interruption notes to help you find your way back
- Shortcuts: `Space` start/pause, `R` reset, `N` next/skip, `Esc` leave settings

## Run
From the `desktop` folder:
```
py -m focustimer
```
(or double-click `desktop\pomodoro.pyw` to start without a console window)

## Test
From the `desktop` folder:
```
py -m unittest
```
This runs the unit tests, the shared contract in [`contract/`](contract/README.md) and the layer check. The Tk
smoke tests are skipped when Tk or a display is unavailable.

## Build a standalone .exe
```
py -m pip install pyinstaller
.\desktop\build.ps1
```
The result is `desktop\dist\Pomodoro.exe`, runnable on Windows without Python installed.

## Layout
- `desktop/focustimer/` is the desktop app, a package in four layers ([ADR-0010](docs/adr/ADR-0010-layers-and-ports.md)):
  `domain` (the rules), `application` (`FocusTimer`, the use cases, and the ports), `infrastructure` (settings file,
  work log file, sound, folder opener) and `ui` (the Tk views). `__main__.py` wires them together.
- `desktop/tests/` holds the tests. `desktop/pyproject.toml` describes the package; it has no dependencies.
- `contract/` holds the scenarios and tables that every app must pass ([ADR-0011](docs/adr/ADR-0011-shared-contract-scenarios.md)).
  A web app will be added next to the desktop app ([ADR-0009](docs/adr/ADR-0009-desktop-and-pwa.md)).

## Docs
Specs (work items) and Architecture Decision Records live in [`docs/`](docs/README.md).
