"""Settings as JSON in %APPDATA%\\Pomodoro (ADR-0004)."""

from __future__ import annotations

import json
from pathlib import Path

from ..domain.settings import Settings
from .paths import settings_path


class JsonSettingsStore:
    """`SettingsStore` that keeps the settings in one JSON file."""

    def __init__(self, path: Path | None = None):
        self.path = path or settings_path()

    def load(self) -> Settings:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return Settings()
        return Settings.from_dict(data)

    def save(self, settings: Settings) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(settings.to_dict(), indent=2), encoding="utf-8")
        except OSError:
            pass
