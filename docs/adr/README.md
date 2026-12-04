# Architecture Decision Records

| ID | Decision | Status | Date |
|---|---|---|---|
| [ADR-0001](ADR-0001-python-tkinter.md) | Python + Tkinter, single file, no dependencies | Superseded by [ADR-0009](ADR-0009-desktop-and-pwa.md) | 2026-09-30 |
| [ADR-0002](ADR-0002-logic-ui-separation.md) | Timer logic separate from UI, driven by a monotonic clock | Accepted | 2026-09-30 |
| [ADR-0003](ADR-0003-synthesized-sounds.md) | Synthesize alert sounds in code and play them from temp WAV files | Accepted | 2026-09-30 |
| [ADR-0004](ADR-0004-settings-json-in-appdata.md) | Store settings as JSON in `%APPDATA%\Pomodoro` | Accepted | 2026-09-30 |
| [ADR-0005](ADR-0005-canvas-based-timer-view.md) | Draw the timer view on a Tk Canvas | Accepted | 2026-10-01 |
| [ADR-0006](ADR-0006-settings-as-in-window-view.md) | Settings as a view swapped in the main window | Accepted | 2026-10-01 |
| [ADR-0007](ADR-0007-work-log-format-and-location.md) | Work log as monthly append-only text files in Documents | Accepted | 2026-10-02 |
| [ADR-0008](ADR-0008-task-state-and-opt-in.md) | Opt-in task feature with separate task state and pure logic classes | Accepted | 2026-10-02 |
| [ADR-0009](ADR-0009-desktop-and-pwa.md) | Two applications, a Python desktop app and a TypeScript PWA | Accepted | 2026-11-28 |
| [ADR-0010](ADR-0010-layers-and-ports.md) | Layered package with domain, application, infrastructure and UI | Accepted | 2026-11-28 |
| [ADR-0011](ADR-0011-shared-contract-scenarios.md) | Shared contract scenarios as JSON, run by both test suites | Accepted | 2026-11-28 |
| [ADR-0012](ADR-0012-web-toolchain-and-hosting.md) | Web app in plain TypeScript with Vite, hosted on GitHub Pages | Accepted | 2026-12-04 |
| [ADR-0013](ADR-0013-web-storage.md) | Web storage for settings and the running Period, no Work log in the web app yet | Accepted | 2026-12-04 |

Next free ID: **ADR-0014**
