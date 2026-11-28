"""The current Task and its Note (SPEC-009, ADR-0008).

The parked stack and Park and Return come with SPEC-010.
"""

from __future__ import annotations

from .text import clean_text


class TaskBoard:
    """Holds the current Task and the Note of the last Interruption.

    `task` is the Task text as the user has typed it so far. `committed` is the Task
    as it was last committed: with Enter, by leaving the field, or when a Pomodoro
    starts or resumes. A Switch is a commit that changes the Task.
    """

    def __init__(self) -> None:
        self.task = ""
        self.committed = ""
        self.note = ""

    def edit(self, text: str) -> None:
        self.task = clean_text(text)

    def commit(self) -> bool:
        """Commit the typed Task. Return True if it differs from the last committed one."""
        changed = self.task != self.committed
        self.committed = self.task
        return changed

    def complete(self) -> str:
        """Mark the current Task Completed and clear it. Return the Task, or "" if there was none."""
        task = self.task
        if task:
            self.task = self.committed = ""
        return task

    def set_note(self, text: str) -> str:
        self.note = clean_text(text)
        return self.note

    def clear_note(self) -> None:
        self.note = ""
