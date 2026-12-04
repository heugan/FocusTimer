---
id: SPEC-012
title: Split the desktop app into a layered package and add the shared contract
status: Done
priority: High
labels: [architecture, logic, tests]
created: 2026-11-28
completed: 2026-12-04
adr: [ADR-0009, ADR-0010, ADR-0011]
---

# SPEC-012: Split the desktop app into a layered package and add the shared contract

## Problem
A web app is planned next to the desktop app (ADR-0009). It must follow the same rules, and a shared contract will check that (ADR-0011). Today the rules cannot be checked that way:

- All the code is in one 1000-line module, `pomodoro.py`.
- The rules for Tasks, Interruptions and the Work log live in the Tk class `PomodoroApp`. Their tests have to create a Tk window.
- `TaskBoard`, which ADR-0008 describes, does not exist.

SPEC-010 (Park and Return) adds more Task rules. It should be built on the new structure, not added to `PomodoroApp`.

This is a refactoring. Users must see no change in behaviour.

## Scope

### Repository layout
```
contract/                  shared scenarios and tables (ADR-0011)
  README.md                vocabulary: commands, state fields, file formats
  session/*.json
  tasks/*.json
  worklog/*.json
  tables/clean_text.json, settings.json, format_time.json
desktop/                   the Python app
  pyproject.toml           name, version, Python version, entry point; no dependencies
  pomodoro.pyw             launcher without a console window
  build.ps1                PyInstaller build
  focustimer/
    __init__.py
    __main__.py            composition root: picks adapters and starts the UI
    domain/                __init__.py, session.py, tasks.py, text.py, settings.py, worklog.py
    application/           __init__.py, ports.py, focus_timer.py
    infrastructure/        __init__.py, paths.py, settings_file.py, worklog_file.py, sound.py, folder.py
    ui/                    __init__.py, app.py, timer_view.py, settings_view.py, theme.py
  tests/                   __init__.py and the test modules
docs/
```
`web/` is added by the PWA spec.

The layout is flat (`desktop/focustimer/`, not `desktop/src/focustimer/`), so `py -m focustimer` and `py -m unittest` run from `desktop/` without an install step. Every package and `tests/` has an `__init__.py`, because `unittest` discovery does not search namespace packages.

`build.ps1` builds from `desktop/pomodoro.pyw`, which imports `focustimer`. `__main__.py` uses absolute imports only (`from focustimer.ui.app import …`), so it also works when it is run as a script.

### Layers ([ADR-0010](../adr/ADR-0010-layers-and-ports.md))
- **domain**: `PomodoroSession`, the Mode constants and `format_time`; `TaskBoard` with the current Task and Note (the parked stack comes with SPEC-010); `clean_text`; `Settings` with validation from a plain `dict`, and the catalogue of sound names and their labels ("chime" → "Chime"), which the validation and the settings view both need; the Work log line format.
- **application**: `FocusTimer` with one method per use case: `start`, `pause`, `resume`, `reset`, `skip`, `next`, `select_mode`, `tick`, `set_task`, `complete_task`, `save_note`, `cancel_note`, `apply_settings`. It owns the logging rules of SPEC-009 and writes through `WorkLogSink`. It exposes a read-only state for the UI, using the same field names as the contract. `ports.py` defines `Clock`, `WallClock`, `SettingsStore`, `WorkLogSink`, `SoundOutput`, `Attention` and `FolderOpener` as `typing.Protocol`.
- **infrastructure**: settings as JSON in `%APPDATA%\Pomodoro`; the Work log file in `<Documents>\FocusTimer`, including the known-folder lookup; sound synthesis, keyed by the sound names from `domain`, and `winsound` playback; opening a folder with `os.startfile`. Each adapter that can lack a feature reports it as a capability, for example `FolderOpener.available`.
- **ui**: the Tk views, theme helpers and the `Attention` adapter (lift and topmost), which needs the window. The views call `FocusTimer` and render its state. They hold no rules.
- `__main__.py` sets DPI awareness, builds the adapters, the `FocusTimer` and the UI, and starts the main loop.

### Contract ([ADR-0011](../adr/ADR-0011-shared-contract-scenarios.md))
- `contract/README.md` defines the scenario and table formats, every `do` command with its arguments, and every state field that `expect` can name.
- Scenarios cover the behaviour that exists today:
  - SPEC-001: countdown, Pause and Resume, Reset, the Cycle order with the Long break after N Pomodoros, changing Mode
  - SPEC-005 and SPEC-008: Finished state, Next and auto-start
  - SPEC-006: the Cycle Steps and progress, as `steps`, `step_index` and `progress_percent` (ADR-0011)
  - SPEC-009: every row of the logging table, the feature turned off (no log lines), and breaks not logged
- Tables cover `clean_text` (every row of SPEC-011's table), the settings fallback per field, and `format_time`.
- `desktop/tests/test_contract.py` runs every scenario and table file against `FocusTimer` with fake clocks and a recording `WorkLogSink`. A failing file is reported by its name and step.

### Tests
- The current tests in `test_pomodoro.py` are split by module into `desktop/tests/`.
- The logging tests that now create a `PomodoroApp` (`WorkLogAppTests`) are moved to the application layer and run without Tk. A few Tk smoke tests stay, to check that the views are wired to `FocusTimer`.
- `test_layers.py` parses the modules in `domain` and `application` with `ast`. It fails if one imports `tkinter`, `winsound`, `ctypes`, `os`, `pathlib`, `tempfile`, `io`, `shutil` or any `focustimer.infrastructure` or `focustimer.ui` module, or calls the built-in `open()`.

### Docs
- README: new run, test and build commands.
- `docs/codex-onboarding.md`: new paths and test command.
- `CONTEXT.md`: the introduction already describes both apps (changed with ADR-0009). No new terms are expected. If the use-case names need a term the glossary lacks, add it there first.

### Out of scope
- The web app and its storage decisions.
- SPEC-010 (Park and Return) and `tasks.json`.
- Sound playback on Linux, and other new adapters.
- Moving from `unittest` to `pytest`.
- Changing where settings, sounds or the Work log are stored.

## Acceptance criteria
- [x] `pomodoro.py` and `pomodoro.pyw` at the root are gone. `py -m focustimer` and `desktop/pomodoro.pyw` start the app
- [x] All behaviour in SPEC-001 to SPEC-009 and SPEC-011 is unchanged, checked manually in the running app
- [x] Settings and Work log files are read from and written to the same places as before
- [x] `desktop/build.ps1` produces a working `Pomodoro.exe`
- [x] `TaskBoard` exists in `domain`, and `FocusTimer` in `application`. `PomodoroApp` contains no logging rules
- [x] The logging rules are tested without creating a Tk window
- [x] `contract/README.md` defines the vocabulary, and scenarios and tables exist for the behaviour listed above
- [x] `py -m unittest` from `desktop/` passes, including `test_contract.py` and `test_layers.py`
- [x] README and `docs/codex-onboarding.md` describe the new commands

## Notes
- Suggested order of commits, each with all tests passing:
  1. Move the code into the package unchanged, split only into modules.
  2. Move I/O behind the ports and into `infrastructure`.
  3. Add `TaskBoard` and `FocusTimer`, and move the rules and their tests out of `PomodoroApp`.
  4. Add `contract/` and the Python runner.
  5. Add `test_layers.py` and update the docs.
- Write the scenarios against today's behaviour. If a scenario shows that the code disagrees with a spec, record it in this spec and settle it before changing behaviour.
- `PomodoroSession.remaining` is a float in Python. The contract compares whole seconds, rounded up as `format_time` shows them.

### Findings from writing the scenarios (2026-11-28)
The scenarios describe today's behaviour. None of these was changed; each needs a decision before the behaviour
changes, and then a change to its scenario and to both apps. They are settled in [SPEC-014](SPEC-014-contract-rule-fixes.md).

1. **Next into a Pomodoro writes no `[Pomodoro]` line.** SPEC-008 makes Next start the following Period. When that
   Period is a Pomodoro, no `[Pomodoro]` line is written, although SPEC-009 logs the start of every fresh Pomodoro;
   its later `[Done]` or `[Stopped]` line has no start line. Start after a Finished Break does write one.
   Scenario: `contract/worklog/next_into_pomodoro.json`.
2. **A Task changed during an Interruption.** `CONTEXT.md` says an Interruption lasts until Resume or Switch, so a
   Switch can happen while paused. In the code, a Task committed during a Pause (Enter or leaving the field) writes
   no `[Switch]` line at all. A Task typed during a Pause but not yet committed is committed by Resume and writes
   `[Switch]` just before `[Resume]`. SPEC-009 says a Switch is committed with Enter or by leaving the field.
   Scenario: `contract/tasks/task_changed_during_interruption.json`.
3. **Reset on a Finished Pomodoro** does not start anything. SPEC-005 Notes say it "starts the next pomodoro straight
   away". The code moves to the next Pomodoro Step (the finished one stays counted) and waits, not running. Probably
   only the wording of SPEC-005. Scenario: `contract/session/reset_after_finish.json`.
4. **Esc on a later Interruption clears the earlier Note.** SPEC-009 says "↩ You were: …" stays until the Pomodoro is
   done or stopped. Each Interruption replaces the Note, so closing the panel with Esc leaves no Note even when an
   earlier one was shown. Scenario: `contract/tasks/cancel_note.json`.
5. **Done and Stopped use the Task as typed, not as committed.** A fresh Pomodoro, `[Done]` and `[Stopped]` take the
   text in the field even if it was never committed, and no `[Switch]` is written for it. SPEC-009 does not say which
   text is meant. The contract needs the command `edit_task` for this. Scenario:
   `contract/tasks/typed_task_not_committed.json`.
6. **The note is shown before Resume.** SPEC-009 says the Note is shown after the user resumes; the code shows it as
   soon as the panel closes, while still paused. UI only, not in the contract.
7. **Turning the feature off while the Interruption panel is open hides the Start, Reset and Skip buttons** until the
   app is restarted (the keyboard shortcuts still work). The panel is hidden but the controls are not shown again.
   A UI bug, not in the contract; kept as it is.
8. **Settings have no upper limit when loaded.** `settings.json` with `"volume": 150` loads as 150; only values below
   1 fall back. Scenario row in `contract/tables/settings.json`.

### Implementation notes
- `FocusTimer` has `edit_task` in addition to the use cases listed in Scope, for finding 5. It also owns playing and
  stopping the alert (SoundOutput) and bringing the window forward (Attention), so the rule that Start, Pause, Reset,
  Skip and Next stop a playing alert is no longer in the UI.
- `start` and `resume`, and `skip` and `next`, are the same buttons. `FocusTimer` decides from the state; the contract
  runner checks each command's precondition so that a scenario names the one that applies.
- The "Open log folder" button is shown only when `FolderOpener.available` is true, which it is on Windows.

