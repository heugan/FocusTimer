---
id: ADR-0011
title: Shared contract scenarios as JSON, run by both test suites
status: Accepted
date: 2026-11-28
specs: [SPEC-012]
---

# ADR-0011: Shared contract scenarios as JSON, run by both test suites

## Context
The desktop app and the web app implement the same rules in two languages (ADR-0009). Without a shared check, they will slowly drift apart. The specs describe the rules in prose and tables, which a person can misread and a test suite cannot run.

The rules sit in the domain and application layers behind an explicit interface (ADR-0010), so they can be driven by data: commands in, state and Work log lines out.

## Decision
We will keep a folder, `contract/`, at the repository root. It holds JSON files that describe the expected behaviour. Each app has a small test runner that reads every file, drives its own application layer and compares the results. A scenario is the shared truth: if the two apps disagree, the scenario decides, or the scenario is changed through a spec.

There are two kinds of file:

1. **Scenario files** for behaviour over time, such as the Session, Tasks and the logging rules:
   ```json
   {
     "name": "An Interruption keeps the remaining time and logs the Note",
     "spec": "SPEC-009",
     "settings": { "pomodoro_min": 25, "work_log": true },
     "start": "2026-10-02T09:00",
     "steps": [
       { "at": 0,   "do": "set_task", "text": "Issue 123" },
       { "at": 0,   "do": "start" },
       { "at": 60,  "do": "pause", "expect": { "remaining": 1440, "running": false } },
       { "at": 60,  "do": "save_note", "text": "Section 3" },
       { "at": 600, "do": "tick",  "expect": { "remaining": 1440 } },
       { "at": 600, "do": "resume", "expect": { "running": true, "note": "Section 3" } }
     ],
     "log": [
       "2026-10-02 09:00 [Pomodoro] Issue 123",
       "2026-10-02 09:01 [Pause] Section 3",
       "2026-10-02 09:10 [Resume]"
     ]
   }
   ```
   - `settings` uses the field names of `Settings`. A key that is not a field makes the runner fail the scenario, so a misspelt key cannot fall back to the default unnoticed.
   - `at` is whole seconds from the start of the scenario. The runner sets both the monotonic clock and the wall clock (`start` plus `at`) from it.
   - `do` names a use case, using the terms in `CONTEXT.md`.
   - `expect` lists only the state fields the step checks. Fields are whole numbers, booleans or strings, never floating-point values or lists. A value that is a fraction or a sequence gets an integer or string form in the vocabulary, computed with integer arithmetic. For example, progress is `progress_percent`, `elapsed_seconds * 100 // duration_seconds`, and the Cycle is `steps` as a string such as `"PSPSPSPL"` with `step_index` as a whole number.
   - `log` is the exact list of Work log lines the scenario must produce, in order.
2. **Table files** for pure functions, such as `clean_text`, the settings fallback and `format_time`: a list of `{ "input": …, "expected": … }` cases.

`contract/README.md` defines the vocabulary: the allowed `do` commands and their arguments, and the state fields that `expect` can name. A command or field is added there first, through a spec, and then implemented in both apps.

The contract covers the domain and application layers only. The GUI, storage adapters and sound playback are tested separately in each app.

## Alternatives considered
- **Prose specs only, with separate tests per app**: no shared check, so drift is found by users.
- **Gherkin feature files with Cucumber or behave**: readable, but it brings in test frameworks in both languages and step definitions written in regular expressions. JSON keeps the runners small and the standard library is enough in Python.
- **Generate one app's tests from the other app's code**: ties the contract to one implementation and makes that implementation the truth.

## Consequences
- A rule change is made in three places: a scenario, the Python app and the TypeScript app. The scenario comes first and is the executable form of the spec.
- The interface of the application layer is shaped by what a scenario can express. This keeps it small and free of UI concerns.
- Python and JavaScript can classify Unicode characters differently, because each uses its own version of the Unicode database. A `clean_text` case that fails in one app is resolved by deciding the expected result in the contract and adapting the implementation, for example with an explicit list of characters.
- Scenario files are data, not code, so an agent or a reviewer can read them without knowing either language.
