---
id: ADR-0013
title: Web storage for settings and the running Period, no Work log in the web app yet
status: Accepted
date: 2026-12-04
specs: [SPEC-013]
---

# ADR-0013: Web storage for settings and the running Period, no Work log in the web app yet

## Context
ADR-0004 stores settings in a JSON file and ADR-0007 writes the Work log to text files in Documents. A browser has no such file system. ADR-0009 says that the web app's storage needs its own decisions.

The Work log in a browser raises several hard questions: where the log lives, how a user gets at it, how it survives cleared site data, and how logs from several devices end up in one folder without sync conflicts. The Work log is mainly used on the Windows desktop.

A page reload is common in a web app: a service worker update (ADR-0012), a tab restored by the browser, or the user pressing F5. A reload should not lose a running Period.

## Decision
1. **No Tasks and no Work log in the web app for now.** The web app is the timer only. Its `WorkLogSink` reports the capability as unavailable, and the settings view does not show the "Tasks and work log" checkbox. The `work_log` field stays in `Settings` so that the shared settings table in the contract applies unchanged, but the web app ignores it. A later spec can add Tasks and the Work log to the web app with its own storage ADR.
2. **Settings** are stored in `localStorage` under the key `focustimer.settings`, as JSON with the same field names as `settings.json`. They are loaded with the same validation as on the desktop, which the contract table `contract/tables/settings.json` defines. Missing, invalid or unreadable data gives the defaults, field by field.
3. **The running Period** is stored in `sessionStorage` under the key `focustimer.period`: the Mode, the Step, the finished-Pomodoro count, whether it is running, paused or finished, and either the wall-clock time when it ends or the remaining seconds when it is paused. The app writes it on every change of state, not on every tick. On start-up it restores the Period from it. A Period whose end time has passed while the page was gone is restored as Finished, without the alert.
4. **Notification preference** is stored in `localStorage` under `focustimer.notify`. It is a preference of the web UI, not a field in `Settings`, because the desktop app has no notifications.

`sessionStorage` survives a reload but not closing the tab or the installed app's window. That matches a Session: a reload continues the Session, and closing the app ends it.

## Alternatives considered
- **Work log in IndexedDB, mirrored to a folder chosen with the File System Access API**: gives the web app a log, but the folder permission can lapse between sessions, Firefox and Safari lack the API, and several devices writing to one synced folder need per-device file names. Deferred until the web app needs a log.
- **Everything in IndexedDB**: one store, but it is asynchronous, and settings and the Period are small values that are read once at start-up.
- **The running Period in `localStorage`**: survives closing the app too, which would carry a Period over into the next Session.
- **No restore after a reload**: simpler, but a silent service worker update or an accidental F5 would lose the running Period.

## Consequences
- The web app has no "Open log folder" button and no task UI. Contract scenarios in `contract/tasks/` and `contract/worklog/` do not apply to the web app until a spec adds the Work log to it.
- Restoring a Period uses the wall clock, because the monotonic clock (`performance.now`) starts again at a reload. A change of the system clock while the page is gone can make the restored Period end early or late.
- Settings are stored per browser and per device. They are not shared with the desktop app.
