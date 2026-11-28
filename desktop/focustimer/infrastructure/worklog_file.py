"""The Work log as monthly text files in Documents (ADR-0007)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Callable

from ..domain.text import clean_text
from .paths import documents_path


class WorkLog:
    """Append-only monthly work log with an injectable wall clock and folder."""

    def __init__(self, folder: Path | None = None, clock: Callable[[], datetime] = datetime.now):
        self.folder = folder or documents_path() / "FocusTimer"
        self.clock = clock

    @staticmethod
    def format_line(event: str, text: str = "", when: datetime | None = None) -> str:
        when = when or datetime.now()
        text = clean_text(text)
        suffix = f" {text}" if text else ""
        return f"{when:%Y-%m-%d %H:%M} [{event}]{suffix}"

    def write(self, event: str, text: str = "") -> bool:
        when = self.clock()
        path = self.folder / f"worklog-{when:%Y-%m}.txt"
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8", newline="\n") as file:
                file.write(self.format_line(event, text, when) + "\n")
            return True
        except OSError:
            return False
