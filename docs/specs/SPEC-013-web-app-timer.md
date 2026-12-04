---
id: SPEC-013
title: Web app with the timer, cycle, sounds and settings
status: Backlog
priority: High
labels: [web, logic, ui, sound, settings]
created: 2026-12-04
completed:
adr: [ADR-0009, ADR-0010, ADR-0011, ADR-0012, ADR-0013]
---

# SPEC-013: Web app with the timer, cycle, sounds and settings

## Problem
The timer only runs on Windows. The user also wants it on a Chromebook and in an ordinary web browser, installed as an app where the browser allows it (ADR-0009).

## Scope

### The app
- A PWA in `web/`, written in plain TypeScript (ADR-0012), in the layers and with the port names of ADR-0010:
  - `domain`: the Session and Cycle, `Settings` with validation, `format_time`.
  - `application`: `FocusTimer` with the timer use cases, and the ports.
  - `infrastructure`: settings and Period storage, sound, notifications.
  - `ui`: the timer view and the settings view.
- It works offline once it has been loaded, and it can be installed in Chrome on ChromeOS and in Chrome and Edge on Windows.

### Behaviour, the same as on the desktop
- The timer, the Cycle, the session card with progress, Start, Pause, Resume, Reset, Skip and Next, as in SPEC-001 and SPEC-005 to SPEC-008.
- The three alert sounds with length, volume and a Test button, as in SPEC-002 and SPEC-003. The sounds are synthesized in code, as in ADR-0003, and played with the Web Audio API.
- The settings view behind the ⚙ icon, as in SPEC-007, without the WORK LOG section (ADR-0013).
- The keyboard shortcuts `Space`, `R`, `N` and `Esc`.
- The look of SPEC-004: the same "summer morning sky" colours per Mode and the same layout. The layout adapts to the window, from a phone-sized width to a full screen.

### Web-specific behaviour
- **Alert when a Period ends.** When a Period starts or resumes, the alert is scheduled in Web Audio for the moment it ends, so it plays on time even when the tab is in the background and its timers are slowed down. The app must be open, in a tab or as an installed app. Pause, Reset, Skip and changing Mode cancel the scheduled alert.
- **Notification.** A setting "Notify when a Period ends", off by default, stored as in ADR-0013. Turning it on asks the browser for permission. If permission is denied, the setting turns itself off and a short hint says so. With permission, a notification is shown when a Period ends and the page is not visible. This is the web app's `Attention` adapter.
- **Window title.** It shows the remaining time and the Mode while a Period runs, and "Done – <mode>" when it has finished, as on the desktop.
- **Restore after reload.** A running, paused or finished Period is restored after the page is reloaded (ADR-0013). Closing the tab or the app ends the Session.
- **Updates** are installed silently and take effect at the next start or reload (ADR-0012).

### Contract
- A Vitest runner reads `contract/` and drives the web `FocusTimer`, as `desktop/tests/test_contract.py` does.
- It runs every file in `contract/session/` and `contract/tables/` that applies to the timer: `settings.json` and `format_time.json`. `clean_text.json` and the folders `contract/tasks/` and `contract/worklog/` are skipped, because the web app has no Tasks or Work log yet (ADR-0013). The runner lists what it skips, so nothing is skipped by mistake.
- The web app passes the contract as it stands after [SPEC-014](SPEC-014-contract-rule-fixes.md).

### Hosting and CI (ADR-0012)
- A GitHub Actions workflow deploys `web/` to GitHub Pages on every push to `main`. The site is served under `/FocusTimer/`.
- A workflow runs on every pull request: `py -m unittest` in `desktop/` on `windows-latest`, and the web type check, `vitest run` and build on `ubuntu-latest`.

### Out of scope
- Tasks, the Interruption panel, Park and Return, and the Work log in the web app. A later spec adds them with its own storage ADR.
- Sharing settings or anything else between devices.
- Playing the alert when the app is closed. A browser cannot do that without a push server.
- Testing in Firefox and Safari. They should work but are not checked.

## Acceptance criteria
- [ ] `web/` holds the app in the four layers, and a layer check like `desktop/tests/test_layers.py` fails if `domain` or `application` uses the DOM, `localStorage`, `sessionStorage`, Web Audio or `fetch`
- [ ] The web contract runner passes every applicable scenario and table, and lists the skipped ones
- [ ] The app is live on GitHub Pages and can be installed in Chrome on ChromeOS and in Chrome or Edge on Windows
- [ ] After the first load, the app starts and works with the network turned off
- [ ] The alert plays when a Period ends while the tab is in the background, with the chosen sound, length and volume
- [ ] With "Notify when a Period ends" on and permission granted, a notification appears when a Period ends and the app is not visible
- [ ] Reloading the page during a running, paused or finished Period restores it, and a Period that ended during the reload is shown as Finished
- [ ] Settings survive closing and reopening the app, and invalid stored values fall back to the defaults
- [ ] The views look like the desktop app and work from a phone-sized width to a full screen
- [ ] The PR workflow runs the desktop and web tests, and a failing test fails the check
- [ ] The README describes how to run, test and build the web app

## Notes
- GitHub Pages must be enabled in the repository settings, with GitHub Actions as the source, before the first deploy.
- The ADR-0009 consequence applies from here: a rule change is not Done until both apps pass the new scenarios. Scenarios in `tasks/` and `worklog/` are desktop-only until the web app gets the Work log.
- The desktop `Attention` adapter brings the window to the front. A browser cannot do that, so the notification and the window title take its place.
- The spec can be split into smaller PRs, for example: the domain and contract runner first, then the UI, then the PWA, hosting and CI.
