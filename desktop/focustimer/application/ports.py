"""Ports: what the application layer needs from the outside world (ADR-0010).

Infrastructure and UI adapters implement these protocols. Adapters that can lack a
feature report it as a capability (`available`), and the UI shows or hides the
feature from that, not from the platform.
"""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from ..domain.settings import Settings


class Clock(Protocol):
    """Monotonic seconds, as `time.monotonic`."""

    def __call__(self) -> float: ...


class WallClock(Protocol):
    """Local date and time, as `datetime.now`."""

    def __call__(self) -> datetime: ...


class SettingsStore(Protocol):
    def load(self) -> Settings:
        """Return the stored settings, or the defaults if there are none or they cannot be read."""
        ...

    def save(self, settings: Settings) -> None:
        """Store the settings. A failure is ignored."""
        ...


class WorkLogSink(Protocol):
    def write(self, when: datetime, line: str) -> bool:
        """Append one formatted Work log line for the event at `when`.

        Return False if it could not be written. It must never raise."""
        ...


class SoundOutput(Protocol):
    available: bool  # whether sounds can be played at all

    def prepare(self, name: str, seconds: int, volume: int) -> object:
        """Get the sound ready so that it plays without delay."""
        ...

    def play(self, name: str, seconds: int, volume: int) -> bool:
        """Start playing without waiting. Return False if nothing plays."""
        ...

    def stop(self) -> None: ...


class Attention(Protocol):
    """Brings the app to the user's notice when a Period ends."""

    def bell(self) -> None:
        """A short system beep, used when the alert sound cannot play."""
        ...

    def bring_to_front(self) -> None: ...


class FolderOpener(Protocol):
    """Opens the Work log folder for the user."""

    available: bool  # whether a folder can be opened here

    def open(self) -> None:
        """Create the folder if needed and open it. A failure is ignored."""
        ...
