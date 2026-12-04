# Contract

The shared, executable form of the rules in `docs/specs` ([ADR-0011](../docs/adr/ADR-0011-shared-contract-scenarios.md)).
Each app has a small runner that reads every file here, drives its own application and domain layers, and compares
the results. If the two apps disagree, the contract decides, or it is changed through a spec.

The desktop runner is [`desktop/tests/test_contract.py`](../desktop/tests/test_contract.py). Run it from `desktop/`:

```
py -m unittest tests.test_contract
```

The contract covers the domain and application layers only. The GUI, storage adapters and sound playback are tested
separately in each app. Terms follow [`CONTEXT.md`](../CONTEXT.md).

A command, argument or state field is added here first, through a spec, and then implemented in both apps.

## Folders

| Folder | What |
|---|---|
| `session/` | Scenarios for the timer and the Cycle (SPEC-001, SPEC-005 to SPEC-008) |
| `tasks/` | Scenarios for the Task, Interruptions and the Note (SPEC-009, SPEC-011) |
| `worklog/` | Scenarios for the logging rules, one or more per row of the table in SPEC-009 |
| `tables/` | Table files for pure functions |

Files are UTF-8 JSON. Invisible characters are written as `\uXXXX` escapes so that a reader can see them.

## Scenario files

```json
{
  "name": "An Interruption asks for a Note, which stays until the Pomodoro is done",
  "spec": "SPEC-009",
  "settings": {"work_log": true},
  "start": "2026-10-02T09:00",
  "steps": [
    {"at": 0, "do": "set_task", "text": "Issue 123"},
    {"at": 0, "do": "start"},
    {"at": 60, "do": "pause", "expect": {"asking_note": true, "remaining": 1440}},
    {"at": 60, "do": "save_note", "text": "Section 3", "expect": {"note": "Section 3"}}
  ],
  "log": [
    "2026-10-02 09:00 [Pomodoro] Issue 123",
    "2026-10-02 09:01 [Pause] Section 3"
  ]
}
```

| Key | Required | Meaning |
|---|---|---|
| `name` | yes | What the scenario shows, as a sentence. |
| `spec` | yes | The spec whose rule it checks. |
| `settings` | no | Settings that differ from the defaults, by the field names of `Settings` (below). A key that is not a field fails the scenario. |
| `start` | no | Local date and time at `at` 0, as `YYYY-MM-DDTHH:MM`. Default `2026-10-02T09:00`. |
| `steps` | yes | The steps, in order. |
| `log` | no | The exact Work log lines the scenario must produce, in order. Default `[]`: no lines. |

Any other key fails the scenario.

### Steps

| Key | Meaning |
|---|---|
| `at` | Whole seconds from the start of the scenario. Never smaller than in the step before. The runner sets the monotonic clock and the wall clock (`start` plus `at`) from it before the command runs. |
| `do` | A command from the table below. A step without `do` only checks `expect`. |
| `text`, `mode`, `settings` | The command's arguments. |
| `expect` | State fields and their values, checked after the command. Only the fields named are checked. |

The runner does not tick by itself. The app polls about every 200 ms, so a scenario that lets a Period run out calls
`tick` at that moment. Until then the Period has not Finished.

Values in `expect` are whole numbers, booleans or strings, never floating-point numbers or lists. They are compared
by value and type: `1` is not `true`.

### Commands

A command whose precondition does not hold fails the scenario. The UI only offers a command when its precondition
holds, so the precondition is part of the contract: a scenario says `resume` for a paused Pomodoro and `start` for a
fresh one, though both are the same button.

| Command | Arguments | Precondition | What it does |
|---|---|---|---|
| `start` | | not `running` and not `paused` | Starts the Period. After a Finished Period it goes to the next Step and starts it. A fresh Pomodoro commits the Task as typed and logs `[Pomodoro]`. |
| `pause` | | `running` | Pauses. In a Pomodoro with the work log on, this is an Interruption: `asking_note` becomes true. |
| `resume` | | `paused` | Resumes. In a Pomodoro with the work log on, it commits the Task as typed (a change logs `[Switch]`), then logs `[Resume]`. |
| `reset` | | | Starts the Period again, not running. A started Pomodoro that has not Finished is Stopped. Closes the Interruption panel first and clears the Note. |
| `skip` | | not `finished` | Leaves the Period for the next Step without starting it. A Pomodoro leads to a Short break and is not counted; a Break leads to a Pomodoro. A started Pomodoro is Stopped. Closes the panel and clears the Note. |
| `next` | | `finished` | Goes from a Finished Period to the next Step of the Cycle and starts it. Clears the Note. |
| `select_mode` | `mode` | | Changes Mode and resets the Period, not running. A started Pomodoro that has not Finished is Stopped. Closes the panel and clears the Note. |
| `tick` | | | Polls the countdown. When a running Period reaches zero it Finishes; a finished Pomodoro is counted and, with the work log on, logs `[Done]` and clears the Note. |
| `set_task` | `text` | | Types the Task and commits it (Enter or leaving the field). A change while a Pomodoro is running is a Switch and logs `[Switch]`. |
| `edit_task` | `text` | | Types the Task without committing it. Logs nothing. |
| `complete_task` | | | ✓: if there is a Task, logs `[Complete]` and clears it. The timer is not affected. |
| `save_note` | `text` | `asking_note` | Closes the Interruption panel with this Note and logs `[Pause]` with it. |
| `cancel_note` | | `asking_note` | Esc: closes the panel without a Note and logs `[Pause]` alone. The Note becomes empty. |
| `apply_settings` | `settings` | | Applies settings at once: the current settings with these fields changed. If the Period has not started, it shows the new duration. Turning the work log off closes the panel without a line. |

`mode` is one of `"pomodoro"`, `"short"` and `"long"`. `text` is any string; the app cleans it with `clean_text`.
Lines are written only while the setting `work_log` is on.

### State fields

| Field | Type | Meaning |
|---|---|---|
| `mode` | string | `"pomodoro"`, `"short"` or `"long"`. |
| `running` | boolean | The countdown is running. |
| `paused` | boolean | Some time has run in this Period, the countdown is stopped, and the Period has not Finished. |
| `finished` | boolean | The Period ran to zero and waits for Next. |
| `remaining` | integer | Seconds left, rounded up as the timer shows them (`format_time`). |
| `duration` | integer | Seconds in the current Period, from the settings of its Mode. |
| `elapsed_seconds` | integer | `duration - remaining`. |
| `elapsed_minutes` | integer | Whole active minutes in the Period, rounded down; paused time is excluded. Done and Stopped log this number. |
| `progress_percent` | integer | `elapsed_seconds * 100 // duration`. |
| `finished_pomodoros` | integer | Pomodoros Finished in this Session. |
| `steps` | string | The Cycle, one letter per Step: `P` Pomodoro, `S` Short break, `L` Long break, for example `"PSPSPSPL"`. |
| `step_index` | integer | Index of the current Step in `steps`, from 0. |
| `upcoming_mode` | string | The Mode that "Next: …" names. |
| `task` | string | The Task as typed, cleaned. |
| `note` | string | The Note of the last Interruption, shown as "↩ You were: …". Empty when there is none. |
| `asking_note` | boolean | The Interruption panel asks "Where were you?". |

### Settings fields

`pomodoro_min` (25), `short_break_min` (5), `long_break_min` (15), `pomodoros_before_long` (4), `sound` (`"chime"`),
`sound_seconds` (5), `volume` (50) and `work_log` (`false`), with their defaults.

### Work log lines

`YYYY-MM-DD HH:MM [Type] text`, in local time from the wall clock. The types are `Pomodoro`, `Pause`, `Resume`,
`Switch`, `Done`, `Stopped` and `Complete`. Done and Stopped have the text `<N> min – <task>`, or `<N> min` without a
Task. An empty text leaves out the text part, as in `[Resume]`. The runner compares lines only; which file a line goes
to is up to each app's storage.

## Table files

```json
{
  "name": "format_time shows seconds as MM:SS, rounded up",
  "spec": "SPEC-001",
  "function": "format_time",
  "cases": [
    {"input": 59.2, "expected": "01:00"}
  ]
}
```

| Function | `input` | `expected` |
|---|---|---|
| `clean_text` | a string | the cleaned string (SPEC-011), with the limit of 200 characters |
| `settings_from_dict` | any JSON value, as read from a settings file | an object with all eight settings fields: each missing or invalid value replaced by its default. An input that is not an object gives the defaults. |
| `format_time` | seconds, a number | `MM:SS`, rounded up; minutes may exceed 59 |

Python and JavaScript classify Unicode characters with their own versions of the Unicode database. A `clean_text`
case that fails in one app is settled here first, then the implementation is adapted (ADR-0011).
