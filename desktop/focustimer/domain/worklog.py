"""The Work log line format (SPEC-009, ADR-0007)."""

from __future__ import annotations

from datetime import datetime

from .text import clean_text


def format_line(when: datetime, event: str, text: str = "") -> str:
    """One Work log line: `YYYY-MM-DD HH:mm [Type] text`. Empty text leaves out the text part."""
    text = clean_text(text)
    suffix = f" {text}" if text else ""
    return f"{when:%Y-%m-%d %H:%M} [{event}]{suffix}"


def minutes_text(minutes: int, task: str) -> str:
    """The text of a Done or Stopped line: `<N> min – <task>`, or `<N> min` without a Task."""
    return f"{minutes} min – {task}" if task else f"{minutes} min"
