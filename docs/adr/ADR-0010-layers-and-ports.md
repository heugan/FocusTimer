---
id: ADR-0010
title: Layered package with domain, application, infrastructure and UI
status: Accepted
date: 2026-11-28
specs: [SPEC-012]
---

# ADR-0010: Layered package with domain, application, infrastructure and UI

## Context
`pomodoro.py` is one module of about 1000 lines. ADR-0002 and ADR-0008 already separate the timer logic from the UI, but the separation is incomplete:

- The rules for Tasks, Interruptions and what goes into the Work log live in `PomodoroApp`, the Tk class. ADR-0008 describes a pure `TaskBoard` class, but it was never written. The logging rules can therefore only be tested by creating a Tk window.
- Operating-system code (`winsound`, the Windows known-folder API, `os.startfile`, DPI awareness) sits next to pure logic in the same module.

A second app in another language (ADR-0009) needs the same rules. For the rules to be ported and checked against a shared contract (ADR-0011), they must sit behind a small, explicit interface with no UI or I/O in it.

A single module this large is also not idiomatic Python. The usual structure is a package of modules, each with one responsibility.

## Decision
We will turn the desktop app into a package, `focustimer`, with four layers. Dependencies point inwards only: UI → application → domain, and infrastructure implements ports defined by the application layer.

| Layer | Contents | May depend on |
|---|---|---|
| `domain` | `PomodoroSession`, `TaskBoard`, `clean_text`, `Settings` with validation, Work log line format, `format_time` | the standard library only, no I/O |
| `application` | `FocusTimer`: the use cases (start, pause, resume, reset, skip, next, change mode, set task, complete, note an Interruption, later Park and Return). It decides which Work log events are written. Defines the ports. | `domain` |
| `infrastructure` | Adapters for the ports: JSON settings store, Work log file, sound synthesis and playback, folder opener, Windows paths | `application`, `domain`, OS libraries |
| `ui` | Tk views. They turn user events into use-case calls and render state. Adapters that need the window, such as `Attention`, also live here. | `application`, `domain`, `tkinter` |

The ports are `typing.Protocol` classes:

- `Clock` (monotonic seconds) and `WallClock` (local date and time)
- `SettingsStore`, and `TaskStore` when task state is stored (SPEC-010)
- `WorkLogSink`
- `SoundOutput`
- `Attention`, which brings the app to the user's notice when a Period ends
- `FolderOpener`, which is optional

Each adapter reports its **capabilities**, for example whether the log folder can be opened. The UI shows or hides features from these capabilities, not from the platform.

A composition root, `focustimer/__main__.py`, picks the adapters and wires them together. `pomodoro.pyw` and the PyInstaller build call it.

The web app (ADR-0009) uses the same four layers and the same port names, written in TypeScript.

## Alternatives considered
- **Keep one file and add section comments**: no work, but it does not enforce the layers. It also leaves the Task and logging rules in the Tk class, where they cannot be tested without a window.
- **Split into modules without layers**: shorter files, but nothing stops UI or I/O from leaking into the rules again.
- **A heavier architecture with a module per use case, DTOs and a dependency-injection container**: too much ceremony for an app this size.

## Consequences
- The logging rules and the Task rules can be tested without Tk, and they are what the contract scenarios exercise.
- Adding another adapter, for example sound playback on Linux, means writing one class in `infrastructure` and choosing it in the composition root.
- The layer rule can be checked by a test that parses the modules of `domain` and `application` and fails if they import a UI, OS or I/O module, or call the built-in `open()`. Such a test catches the common mistakes, not every way to reach the file system, so code review still matters.
- File paths, the build script and the onboarding docs change once, in SPEC-012.
- Supersedes nothing. ADR-0002 and ADR-0008 still hold. This ADR places their classes in layers and adds the missing application layer.
