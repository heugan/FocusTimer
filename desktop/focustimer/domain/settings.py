"""User settings with validation (SPEC-001, SPEC-002, SPEC-003, SPEC-009)."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, fields
from pathlib import Path

from .session import LONG, POMODORO, SHORT

# Sound names and the labels the settings view shows for them (SPEC-002)
SOUND_LABELS = {"chime": "Chime", "alarm": "Alarm", "digital": "Digital beep"}
SOUND_NAMES = tuple(SOUND_LABELS)


@dataclass
class Settings:
    pomodoro_min: int = 25
    short_break_min: int = 5
    long_break_min: int = 15
    pomodoros_before_long: int = 4
    sound: str = "chime"
    sound_seconds: int = 5
    volume: int = 50  # percent of full synthesized amplitude
    work_log: bool = False

    def minutes_for(self, mode: str) -> int:
        return {POMODORO: self.pomodoro_min,
                SHORT: self.short_break_min,
                LONG: self.long_break_min}[mode]

    @classmethod
    def load(cls, path: Path | None = None) -> "Settings":
        from ..infrastructure.paths import settings_path
        path = path or settings_path()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            defaults = cls()
            values = {}
            for f in fields(cls):
                default = getattr(defaults, f.name)
                v = data.get(f.name, default)
                if isinstance(default, bool):
                    ok = isinstance(v, bool)
                elif isinstance(default, int):
                    ok = isinstance(v, int) and not isinstance(v, bool) and v >= 1
                else:
                    ok = v in SOUND_NAMES
                values[f.name] = v if ok else default
            return cls(**values)
        except (OSError, ValueError, TypeError, AttributeError):
            return cls()

    def save(self, path: Path | None = None) -> None:
        from ..infrastructure.paths import settings_path
        path = path or settings_path()
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
        except OSError:
            pass
