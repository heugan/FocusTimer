"""Synthesized alert sounds and winsound playback (ADR-0003)."""

from __future__ import annotations

import io
import math
import wave
from array import array
from pathlib import Path

from .paths import sound_cache_folder

try:
    import winsound
except ImportError:  # not on Windows
    winsound = None

SAMPLE_RATE = 22050


def _bell(buf, start, freq, length, volume):
    """Add a decaying bell tone (fundamental + inharmonic partial) into buf."""
    first = int(start * SAMPLE_RATE)
    for i in range(min(int(length * SAMPLE_RATE), len(buf) - first)):
        t = i / SAMPLE_RATE
        env = math.exp(-4.0 * t)
        buf[first + i] += volume * env * (math.sin(2 * math.pi * freq * t)
                                          + 0.35 * math.sin(2 * math.pi * freq * 2.76 * t))


def _beep(buf, start, freq, length, volume, square=False):
    """Add a steady tone with short fade in/out into buf."""
    first = int(start * SAMPLE_RATE)
    n = min(int(length * SAMPLE_RATE), len(buf) - first)
    fade = int(0.005 * SAMPLE_RATE)
    for i in range(n):
        s = math.sin(2 * math.pi * freq * i / SAMPLE_RATE)
        if square:  # soft-clipped sine: harsh but not ear-piercing
            s = max(-1.0, min(1.0, 3 * s))
        env = min(1.0, i / fade, (n - i) / fade)
        buf[first + i] += volume * env * s


def _chime(buf, seconds):
    # Rising three-note arpeggio (C6-E6-G6), repeated every 1.6 s
    t = 0.0
    while t < seconds:
        for k, f in enumerate((1046.5, 1318.5, 1568.0)):
            _bell(buf, t + k * 0.25, f, 1.5, 0.3)
        t += 1.6


def _alarm(buf, seconds):
    # Four fast harsh beeps, short pause, repeat
    t = 0.0
    while t < seconds:
        for k in range(4):
            _beep(buf, t + k * 0.14, 880, 0.08, 0.35, square=True)
        t += 0.9


def _digital(buf, seconds):
    # Classic watch beep-beep, once per second
    t = 0.0
    while t < seconds:
        _beep(buf, t, 2000, 0.1, 0.4)
        _beep(buf, t + 0.18, 2000, 0.1, 0.4)
        t += 1.0


# Keyed by the sound names in domain.settings.SOUND_NAMES
SYNTHS = {"chime": _chime, "alarm": _alarm, "digital": _digital}


def make_wav(name: str, seconds: float, volume: int = 100) -> bytes:
    """Synthesize the named sound as a 16-bit mono WAV of exactly `seconds` length.

    `volume` (0-100) scales the samples; winsound has no volume control of its own."""
    buf = [0.0] * int(seconds * SAMPLE_RATE)
    SYNTHS[name](buf, seconds)
    fade = min(len(buf), int(0.1 * SAMPLE_RATE))  # avoid a click if cut mid-tone
    for i in range(fade):
        buf[len(buf) - 1 - i] *= i / fade
    gain = max(0, min(100, volume)) / 100
    samples = array("h", (int(max(-1.0, min(1.0, s * gain)) * 32767) for s in buf))
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        w.writeframes(samples.tobytes())
    return out.getvalue()


class WinsoundOutput:
    """`SoundOutput` that plays synthesized sounds asynchronously with winsound.

    winsound can't play from memory asynchronously, so each sound is written once to
    a WAV file in the temp folder. Without winsound (not Windows) nothing plays."""

    def __init__(self, folder: Path | None = None):
        self.dir = folder or sound_cache_folder()
        self.available = winsound is not None
        self.cache: dict[tuple[str, int, int], Path] = {}

    def prepare(self, name: str, seconds: int, volume: int) -> Path | None:
        """Generate (once) and return the WAV file for this sound, length and volume."""
        key = (name, seconds, volume)
        path = self.cache.get(key)
        if path is None:
            try:
                self.dir.mkdir(parents=True, exist_ok=True)
                path = self.dir / f"{name}_{seconds}s_{volume}.wav"
                path.write_bytes(make_wav(name, seconds, volume))
            except OSError:
                return None
            self.cache[key] = path
        return path

    def play(self, name: str, seconds: int, volume: int) -> bool:
        if winsound is None:
            return False
        path = self.prepare(name, seconds, volume)
        if path is None:
            return False
        try:
            winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC)
            return True
        except RuntimeError:
            return False

    def stop(self) -> None:
        if winsound is not None:
            winsound.PlaySound(None, 0)
