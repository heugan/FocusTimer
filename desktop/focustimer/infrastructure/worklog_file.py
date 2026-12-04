"""The Work log as monthly text files in <Documents>\\FocusTimer (ADR-0007)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from .paths import work_log_folder


class WorkLogFile:
    """`WorkLogSink` that appends to one UTF-8 file per calendar month."""

    def __init__(self, folder: Path | None = None):
        self.folder = folder or work_log_folder()

    def path_for(self, when: datetime) -> Path:
        """The file of the month of `when`. The name comes only from the date."""
        return self.folder / f"worklog-{when:%Y-%m}.txt"

    def write(self, when: datetime, line: str) -> bool:
        path = self.path_for(when)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8", newline="\n") as file:
                file.write(line + "\n")
            return True
        except OSError:
            return False
