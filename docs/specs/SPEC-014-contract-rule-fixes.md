---
id: SPEC-014
title: Settle the rule differences found by the contract
status: Todo
priority: High
labels: [logic, ui, log, settings]
created: 2026-12-04
completed:
adr: [ADR-0011]
---

# SPEC-014: Settle the rule differences found by the contract

## Problem
Writing the contract scenarios in SPEC-012 showed eight places where the desktop app and the specs disagree (SPEC-012, "Findings from writing the scenarios"). The scenarios describe the code as it is. Before the web app is built against the contract (SPEC-013), each difference is settled: either the code changes or the spec text changes.

## Scope
The numbers are those of the findings in SPEC-012.

### Behaviour changes
1. **Next into a Pomodoro writes `[Pomodoro]`.** When Next starts a Pomodoro, it is a fresh Pomodoro and writes `[Pomodoro] <task>`, as Start does.
   Scenario: `contract/worklog/next_into_pomodoro.json` gets the line `2026-10-02 09:30 [Pomodoro] Issue 9`.
2. **A Switch during an Interruption is logged when it is committed.** Committing a changed Task with `Enter` or by leaving the field writes `[Switch] <new task>` at once, also while the Pomodoro is paused. The timer stays paused. A Task that is still uncommitted at Resume is committed by Resume, which writes `[Switch]` before `[Resume]`, as today.
   Scenario: `contract/tasks/task_changed_during_interruption.json` gets `2026-10-02 09:01 [Switch] Second` after the first `[Pause]`.
4. **Esc keeps the earlier Note.** Closing the Interruption panel with `Esc` logs `[Pause]` without a Note and leaves the Note that is already shown. The Note is replaced only by a new saved Note and cleared only when the Pomodoro is Done or Stopped.
   Scenario: in `contract/tasks/cancel_note.json` the last step expects `"note": "Phone"`.
5. **The Work log uses the committed Task.** Every use case that writes a Work log line first commits the text in the Task field. If the text differs from the committed Task during a started Pomodoro, `[Switch] <new task>` is written first. A fresh `[Pomodoro]`, `[Done]` and `[Stopped]` therefore always name the committed Task.
   Scenario: `contract/tasks/typed_task_not_committed.json` is renamed `typed_task_committed_before_logging.json` and its log becomes `[Pomodoro] Draft`, `[Switch] Second`, `[Stopped] 2 min – Second`.
7. **Turning the feature off while the Interruption panel is open** closes the panel without writing anything, and the Start, Reset and Skip buttons are shown again.
8. **Settings have upper limits when loaded.** A stored value above the maximum of the settings view falls back to its default, as a value below 1 does: 120 for the three durations, 12 for `pomodoros_before_long`, 60 for `sound_seconds` and 100 for `volume`.
   Table: in `contract/tables/settings.json` the row `"volume": 150` expects 50, and rows are added for each limit and the value just below it.

### Spec text changes (the code stays as it is)
3. **Reset on a Finished Pomodoro.** The SPEC-005 Note is corrected: Reset moves to the next Pomodoro Step without starting it, skipping the Break, and the finished Pomodoro stays counted.
6. **When the Note is shown.** SPEC-009 and `CONTEXT.md` are corrected: "↩ You were: …" is shown as soon as the Interruption panel closes, while the timer is still paused.

### Glossary
- `CONTEXT.md`: **Switch** is replacing the current Task during a started Pomodoro, whether it is running or interrupted. **Note** is shown from the moment the Interruption panel closes.

### Out of scope
- Park and Return (SPEC-010).
- The web app. It has no Tasks or Work log yet, so findings 2, 4, 5 and 7 apply to the desktop app only. Findings 1 and 8 are in the contract and apply to both apps.

## Acceptance criteria
- [ ] The contract scenarios and the settings table are changed as listed, and `contract/README.md` describes the new behaviour of `cancel_note`, `edit_task` and the logging use cases
- [ ] `py -m unittest` from `desktop/` passes with the changed contract
- [ ] In the running desktop app: Next into a Pomodoro writes `[Pomodoro]`; a Task committed during a pause writes `[Switch]` at once; `Esc` keeps the earlier "↩ You were: …"
- [ ] Turning the feature off with the Interruption panel open shows Start, Reset and Skip again
- [ ] A `settings.json` with `"volume": 150` loads with volume 50
- [ ] SPEC-005, SPEC-009 and `CONTEXT.md` describe findings 3 and 6 as the app behaves
- [ ] The findings list in SPEC-012 links to this spec

## Notes
- Do this spec before SPEC-013, so that the web app is built against the settled contract.
- Finding 5 makes `edit_task` the only way the UI passes the field text to `FocusTimer`. Committing becomes a step inside the use cases that log, so the UI no longer decides when a Switch is written.
