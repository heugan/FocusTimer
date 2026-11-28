"""Test doubles shared by the test modules."""


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


class RecordingLog:
    def __init__(self):
        self.events = []

    def write(self, event, text=""):
        self.events.append((event, text))
        return True
