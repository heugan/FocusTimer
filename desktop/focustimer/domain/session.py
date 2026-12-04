"""Timer and Cycle rules (SPEC-001, SPEC-005, SPEC-006, ADR-0002)."""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Callable

if TYPE_CHECKING:
    from .settings import Settings

POMODORO, SHORT, LONG = "pomodoro", "short", "long"
MODES = (POMODORO, SHORT, LONG)
STEP_LETTERS = {POMODORO: "P", SHORT: "S", LONG: "L"}  # the Cycle as a string, e.g. "PSPSPSPL"


class PomodoroSession:
    """Timer and cycle logic, independent of the UI."""

    def __init__(self, settings: Settings, clock: Callable[[], float] = time.monotonic):
        self.settings = settings
        self.clock = clock
        self.mode = POMODORO
        self.finished_pomodoros = 0
        self.running = False
        self.finished = False  # current period ran to zero; waiting for Next
        self._remaining = self.duration()
        self._end = 0.0

    def duration(self, mode: str | None = None) -> float:
        return self.settings.minutes_for(mode or self.mode) * 60

    @property
    def remaining(self) -> float:
        if self.running:
            return max(0.0, self._end - self.clock())
        return self._remaining

    @property
    def started(self) -> bool:
        """Whether any time has run in this Period."""
        return self.remaining < self.duration()

    def start(self) -> None:
        if not self.running and self._remaining > 0:
            self._end = self.clock() + self._remaining
            self.running = True

    def pause(self) -> None:
        if self.running:
            self._remaining = self.remaining
            self.running = False

    def reset(self) -> None:
        self.running = False
        self.finished = False
        self._remaining = self.duration()

    def set_mode(self, mode: str) -> None:
        self.mode = mode
        self.reset()

    def next_mode(self) -> str:
        """Mode that follows the current one (after a finished pomodoro has been counted)."""
        if self.mode != POMODORO:
            return POMODORO
        n = self.settings.pomodoros_before_long
        return LONG if self.finished_pomodoros % n == 0 else SHORT

    def upcoming_mode(self) -> str:
        """Mode of the Step after the current one, as "Next: …" shows it."""
        if self.finished or self.mode != POMODORO:
            return self.next_mode()
        n = self.settings.pomodoros_before_long
        return LONG if (self.finished_pomodoros + 1) % n == 0 else SHORT

    def advance(self) -> None:
        """Go to the next period: "Next" after a finished period, "Skip" otherwise.

        A skipped pomodoro isn't counted and leads to a short break."""
        if self.finished:
            self.set_mode(self.next_mode())
        elif self.mode == POMODORO:
            self.set_mode(SHORT)
        else:
            self.set_mode(POMODORO)

    def tick(self) -> bool:
        """Return True exactly once when the running period reaches zero."""
        if self.running and self.remaining <= 0:
            self.running = False
            self.finished = True
            self._remaining = 0
            if self.mode == POMODORO:
                self.finished_pomodoros += 1
            return True
        return False

    def progress(self) -> float:
        """Fraction (0-1) of the current period that has elapsed."""
        return 1 - self.remaining / self.duration()

    def elapsed_minutes(self) -> int:
        """Whole active minutes in the current period; paused time is excluded."""
        return max(0, int((self.duration() - self.remaining) // 60))

    def cycle_steps(self) -> tuple[list[str], int]:
        """Modes of one full cycle (P S P S ... P L) and the index of the current step."""
        n = self.settings.pomodoros_before_long
        steps = []
        for i in range(n):
            steps += [POMODORO, LONG if i == n - 1 else SHORT]
        done = self.finished_pomodoros
        if self.mode == POMODORO:
            if self.finished:
                done -= 1
            index = 2 * (done % n)
        elif self.mode == LONG:
            index = 2 * n - 1
        else:
            index = 2 * ((done - 1) % n) + 1 if done else 1
            index = min(index, max(1, 2 * n - 3))  # the last break slot is the long one
        return steps, index


def whole_seconds(seconds: float) -> int:
    """Seconds rounded up, as the timer shows them, so 0:00 appears only at the very end."""
    return int(seconds + 0.999)


def format_time(seconds: float) -> str:
    total = whole_seconds(seconds)
    return f"{total // 60:02d}:{total % 60:02d}"
