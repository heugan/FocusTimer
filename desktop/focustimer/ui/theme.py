"""Colours, fonts, sizes and drawing helpers for the Tk views (SPEC-004, ADR-0005)."""

from __future__ import annotations

from ..domain.session import LONG, POMODORO, SHORT

MODE_LABELS = {POMODORO: "Pomodoro", SHORT: "Short Break", LONG: "Long Break"}

# Morning summer sky: (sky top, horizon, accent). Breaks use related tones.
THEMES = {
    POMODORO: ("#8ec5ea", "#fde2c8", "#e0745a"),
    SHORT: ("#9fd8df", "#e6f5e9", "#2f8f83"),
    LONG: ("#b7b2ea", "#fbdbe3", "#7468c4"),
}
INK, INK_SOFT, PANEL = "#1f3a5f", "#4a6382", "#f6f8fb"
FONT = "Segoe UI"
WIDTH, HEIGHT = 400, 520  # logical pixels at 96 dpi
TASK_LAYOUT_HEIGHT = 70
NOTICE = "Don't enter personal data – the log is stored unencrypted in Documents\\FocusTimer."
STATUS = {POMODORO: "Focus", SHORT: "Short break – stretch your legs", LONG: "Long break – well done"}


def rgb(color: str) -> tuple[int, int, int]:
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


def blend(c1: str, c2: str, t: float) -> str:
    """Mix two hex colors: t=0 gives c1, t=1 gives c2."""
    return "#%02x%02x%02x" % tuple(round(a + (b - a) * t) for a, b in zip(rgb(c1), rgb(c2)))


def round_rect(x1, y1, x2, y2, r):
    """Points for a rounded rectangle drawn as a smoothed canvas polygon."""
    r = max(0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    return [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
            x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
