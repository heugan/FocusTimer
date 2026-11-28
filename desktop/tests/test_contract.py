"""Runs every file in contract/ against FocusTimer and the domain (ADR-0011).

The format and the vocabulary are defined in contract/README.md. A failure names the
file and the step.
"""

import json
import unittest
from dataclasses import fields
from datetime import datetime, timedelta
from pathlib import Path

from focustimer.application.focus_timer import FocusTimer, TimerState
from focustimer.domain.session import MODES, format_time
from focustimer.domain.settings import Settings
from focustimer.domain.text import clean_text

from .fakes import MemorySettingsStore, RecordingAttention, RecordingLog, SilentSound

CONTRACT = Path(__file__).resolve().parents[2] / "contract"
DEFAULT_START = "2026-10-02T09:00"
SETTING_FIELDS = {f.name for f in fields(Settings)}
STATE_FIELDS = {f.name for f in fields(TimerState)} - {"progress"}  # progress is a float, not in the contract
SCENARIO_KEYS = {"name", "spec", "settings", "start", "steps", "log"}
STEP_KEYS = {"at", "do", "expect", "text", "mode", "settings"}


class ContractError(AssertionError):
    pass


class ScenarioClock:
    """Monotonic and wall clock, both set from the step's `at`."""

    def __init__(self, start: datetime):
        self.start = start
        self.at = 0

    def monotonic(self) -> float:
        return 1000.0 + self.at

    def wall(self) -> datetime:
        return self.start + timedelta(seconds=self.at)


def settings_from(data, where):
    if not isinstance(data, dict):
        raise ContractError(f"{where}: settings must be an object")
    unknown = set(data) - SETTING_FIELDS
    if unknown:
        raise ContractError(f"{where}: unknown settings {sorted(unknown)}")
    return data


def require(condition, what):
    def check(state):
        if not condition(state):
            raise ContractError(f"precondition does not hold: {what}")
    return check


# command: (precondition, required arguments, call)
COMMANDS = {
    "start": (require(lambda s: not s.running and not s.paused, "not running and not paused"), (),
              lambda t, step: t.start()),
    "pause": (require(lambda s: s.running, "running"), (), lambda t, step: t.pause()),
    "resume": (require(lambda s: s.paused, "paused"), (), lambda t, step: t.resume()),
    "reset": (None, (), lambda t, step: t.reset()),
    "skip": (require(lambda s: not s.finished, "not finished"), (), lambda t, step: t.skip()),
    "next": (require(lambda s: s.finished, "finished"), (), lambda t, step: t.next()),
    "select_mode": (None, ("mode",), lambda t, step: t.select_mode(step["mode"])),
    "tick": (None, (), lambda t, step: t.tick()),
    "set_task": (None, ("text",), lambda t, step: t.set_task(step["text"])),
    "edit_task": (None, ("text",), lambda t, step: t.edit_task(step["text"])),
    "complete_task": (None, (), lambda t, step: t.complete_task()),
    "save_note": (require(lambda s: s.asking_note, "asking_note"), ("text",),
                  lambda t, step: t.save_note(step["text"])),
    "cancel_note": (require(lambda s: s.asking_note, "asking_note"), (), lambda t, step: t.cancel_note()),
    "apply_settings": (None, ("settings",), lambda t, step: t.apply_settings(
        Settings(**{**t.settings.to_dict(), **settings_from(step["settings"], "apply_settings")}))),
}


def run_scenario(data):
    unknown = set(data) - SCENARIO_KEYS
    if unknown:
        raise ContractError(f"unknown keys {sorted(unknown)}")
    for key in ("name", "spec", "steps"):
        if key not in data:
            raise ContractError(f"missing key {key!r}")
    settings = Settings(**settings_from(data.get("settings", {}), "settings"))
    clock = ScenarioClock(datetime.fromisoformat(data.get("start", DEFAULT_START)))
    log = RecordingLog()
    timer = FocusTimer(MemorySettingsStore(settings), log, SilentSound(), RecordingAttention(),
                       clock=clock.monotonic, wall_clock=clock.wall)

    for number, step in enumerate(data["steps"], 1):
        do = step.get("do")
        where = f"step {number}" + (f" ({do})" if do else "")
        try:
            unknown = set(step) - STEP_KEYS
            if unknown:
                raise ContractError(f"unknown keys {sorted(unknown)}")
            at = step.get("at")
            if not isinstance(at, int) or isinstance(at, bool) or at < clock.at:
                raise ContractError(f"'at' must be whole seconds, not before the previous step: {at!r}")
            clock.at = at
            if do is not None:
                if do not in COMMANDS:
                    raise ContractError(f"unknown command {do!r}")
                precondition, arguments, call = COMMANDS[do]
                missing = [a for a in arguments if a not in step]
                if missing:
                    raise ContractError(f"missing arguments {missing}")
                if do == "select_mode" and step["mode"] not in MODES:
                    raise ContractError(f"unknown mode {step['mode']!r}")
                if precondition:
                    precondition(timer.state)
                call(timer, step)
            elif "expect" not in step:
                raise ContractError("a step needs 'do' or 'expect'")
            state = timer.state
            for name, expected in step.get("expect", {}).items():
                if name not in STATE_FIELDS:
                    raise ContractError(f"unknown state field {name!r}")
                actual = getattr(state, name)
                if actual != expected or type(actual) is not type(expected):
                    raise ContractError(f"{name}: expected {expected!r}, got {actual!r}")
        except ContractError as error:
            raise ContractError(f"{where}: {error}") from None

    expected_log = data.get("log", [])
    if log.lines != expected_log:
        raise ContractError("log differs:\n  expected " + "\n           ".join(map(repr, expected_log))
                            + "\n  got      " + "\n           ".join(map(repr, log.lines)))


def settings_from_dict(data):
    return Settings.from_dict(data).to_dict()


TABLE_FUNCTIONS = {"clean_text": clean_text, "settings_from_dict": settings_from_dict, "format_time": format_time}


def run_table(data):
    function = TABLE_FUNCTIONS.get(data.get("function"))
    if function is None:
        raise ContractError(f"unknown function {data.get('function')!r}")
    for number, case in enumerate(data["cases"], 1):
        actual = function(case["input"])
        if actual != case["expected"]:
            raise ContractError(f"case {number}: input {case['input']!r}: expected {case['expected']!r}, "
                                f"got {actual!r}")


def contract_files(tables):
    return sorted(p for p in CONTRACT.glob("*/*.json") if (p.parent.name == "tables") == tables)


class ContractTests(unittest.TestCase):
    def run_files(self, files, runner):
        self.assertTrue(files, f"no contract files found in {CONTRACT}")
        for path in files:
            name = path.relative_to(CONTRACT.parent).as_posix()
            with self.subTest(file=name):
                data = json.loads(path.read_text(encoding="utf-8"))
                try:
                    runner(data)
                except ContractError as error:
                    self.fail(f"{name}: {error}")

    def test_scenarios(self):
        self.run_files(contract_files(tables=False), run_scenario)

    def test_tables(self):
        self.run_files(contract_files(tables=True), run_table)

    def test_readme_defines_every_command_and_state_field(self):
        readme = (CONTRACT / "README.md").read_text(encoding="utf-8")
        for name in sorted(set(COMMANDS) | STATE_FIELDS | set(TABLE_FUNCTIONS)):
            with self.subTest(name=name):
                self.assertIn(f"`{name}`", readme)


class RunnerTests(unittest.TestCase):
    """The runner itself rejects malformed scenarios."""

    def assertRejected(self, data, message):
        with self.assertRaises(ContractError) as caught:
            run_scenario({"name": "x", "spec": "SPEC-000", **data})
        self.assertIn(message, str(caught.exception))

    def test_rejects_unknown_settings_fields_and_commands(self):
        self.assertRejected({"settings": {"pomodoro_minutes": 30}, "steps": []}, "unknown settings")
        self.assertRejected({"steps": [{"at": 0, "do": "jump"}]}, "step 1 (jump): unknown command")
        self.assertRejected({"steps": [{"at": 0, "expect": {"progress": 0}}]}, "unknown state field")

    def test_rejects_a_command_whose_precondition_fails(self):
        self.assertRejected({"steps": [{"at": 0, "do": "resume"}]}, "precondition does not hold: paused")
        self.assertRejected({"steps": [{"at": 0, "do": "next"}]}, "precondition does not hold: finished")

    def test_reports_a_wrong_expectation_and_a_wrong_log(self):
        self.assertRejected({"steps": [{"at": 0, "do": "start"}, {"at": 60, "do": "tick",
                                                                    "expect": {"remaining": 1500}}]},
                            "step 2 (tick): remaining: expected 1500, got 1440")
        self.assertRejected({"steps": [], "log": ["2026-10-02 09:00 [Pomodoro]"]}, "log differs")

    def test_rejects_time_going_backwards(self):
        self.assertRejected({"steps": [{"at": 10, "do": "tick"}, {"at": 5, "do": "tick"}]}, "step 2 (tick)")


if __name__ == "__main__":
    unittest.main()
