"""Test doubles for the ports (focustimer.application.ports)."""

import re
from datetime import datetime, timedelta

from focustimer.domain.settings import Settings


class FakeClock:
    """Monotonic clock that only moves when a test moves it."""

    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


class FakeWallClock:
    """Wall clock that follows a FakeClock from a fixed start time."""

    def __init__(self, clock: FakeClock, start: datetime = datetime(2026, 10, 2, 9, 0)):
        self.clock = clock
        self.base = clock.now
        self.start = start

    def __call__(self):
        return self.start + timedelta(seconds=self.clock.now - self.base)


class MemorySettingsStore:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or Settings()
        self.saved = []

    def load(self):
        return Settings(**self.settings.to_dict())

    def save(self, settings):
        self.saved.append(Settings(**settings.to_dict()))


class RecordingLog:
    """WorkLogSink that keeps the lines in memory."""

    _LINE = re.compile(r"^\d{4}-\d\d-\d\d \d\d:\d\d \[(?P<event>[^\]]+)\](?: (?P<text>.*))?$")

    def __init__(self):
        self.lines = []

    def write(self, when, line):
        self.lines.append(line)
        return True

    @property
    def events(self):
        """The lines as (event, text) pairs."""
        return [(m["event"], m["text"] or "") for m in map(self._LINE.match, self.lines)]


class SilentSound:
    """SoundOutput that records what it was asked to play."""

    def __init__(self, available=True):
        self.available = available
        self.played = []
        self.stopped = 0

    def prepare(self, name, seconds, volume):
        return None

    def play(self, name, seconds, volume):
        if not self.available:
            return False
        self.played.append((name, seconds, volume))
        return True

    def stop(self):
        self.stopped += 1


class RecordingAttention:
    def __init__(self):
        self.bells = 0
        self.raised = 0

    def bell(self):
        self.bells += 1

    def bring_to_front(self):
        self.raised += 1


class FakeFolderOpener:
    def __init__(self, available=True):
        self.available = available
        self.opened = 0

    def open(self):
        self.opened += 1
