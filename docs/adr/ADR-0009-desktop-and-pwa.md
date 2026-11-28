---
id: ADR-0009
title: Two applications, a Python desktop app and a TypeScript PWA
status: Accepted
date: 2026-11-28
specs: [SPEC-012]
supersedes: ADR-0001
---

# ADR-0009: Two applications, a Python desktop app and a TypeScript PWA

## Context
ADR-0001 chose a single-file Python and Tkinter app for Windows. Two new needs have come up:

- The timer should run on a Chromebook and in an ordinary web browser. Tkinter does not run in a browser.
- The project is also a reference project for building and showing Python skills. Rewriting it in another language would lose that.

Some features depend on the operating system: alert sounds through `winsound`, the work log in the Windows Documents folder, opening the log folder in Explorer, and bringing the window to the front when a Period ends. A browser cannot do all of these in the same way.

## Decision
We will maintain two applications in this repository:

1. **Desktop app** in Python with Tkinter. It stays the main app for Windows and the reference for the Python code. It keeps the standard library as its only runtime dependency. A standalone `.exe` is still built with PyInstaller.
2. **Web app** in TypeScript as a Progressive Web App (PWA). It is a static site with no server. It runs offline once loaded, and can be installed as an app on ChromeOS and in Chrome or Edge on Windows.

The two apps share **no code**. They share the domain language in `CONTEXT.md`, the specs in `docs/specs`, and an executable contract of test scenarios that both test suites run (ADR-0011). Both apps are built in the same layers with the same ports (ADR-0010).

A feature that the environment cannot support is turned off by **capability**, not by checking the platform. For example, the web app has no "Open log folder" button because its log storage cannot open a folder.

This ADR supersedes ADR-0001. It was accepted together with ADR-0010 and ADR-0011, because it relies on them for the code structure and for keeping the two apps in step. The choice of Python, Tkinter and no runtime dependencies for the desktop app is carried over unchanged. The single-file structure is replaced by ADR-0010.

## Alternatives considered
- **Only a TypeScript PWA, also on Windows**: one codebase, but it drops Python and so the reference-project goal.
- **Python domain in the browser through Pyodide**: one domain, but about 10 MB to load, a slow first start, and a niche skill.
- **Python web backend (FastAPI) with a thin web frontend**: Python everywhere and a shared log between devices, but it needs hosting and authentication, and the web app would not work offline.
- **Run the Tk app in Linux on the Chromebook**: little work, but it requires the Linux container and gives no web version.

## Consequences
- The domain and application rules are written twice, once per language. The contract scenarios (ADR-0011) are what keeps the two in step.
- The GUI is also written twice and is the largest part of each app. The contract does not cover it.
- Every rule change needs a contract scenario and two implementations. A spec is not Done until both apps pass the new scenarios, or the spec says explicitly that it applies to one app only.
- Storage in the web app (settings, task state, work log) needs its own decisions, because ADR-0004 and ADR-0007 assume a file system. These are recorded in new ADRs when the PWA spec is written.
- The repository now holds two toolchains: Python for the desktop app and Node with TypeScript for the web app.
