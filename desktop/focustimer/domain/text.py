"""Safe free text (SPEC-011)."""

from __future__ import annotations

import unicodedata

TEXT_LIMIT = 200


def clean_text(text: str, limit: int = TEXT_LIMIT) -> str:
    """Normalise free text so it is safe to display, persist and log."""
    text = unicodedata.normalize("NFC", text)
    text = "".join(" " if char in "\r\n\t\v\f\u0085\u2028\u2029" else char for char in text)
    text = "".join(char for char in text if unicodedata.category(char) not in {"Cc", "Cf", "Cs", "Co"})
    text = text.replace("|", "/")
    return " ".join(text.split())[:limit].strip()


def clean_typing(text: str) -> str:
    """`clean_text` for a field the user is still typing in.

    `clean_text` trims by design. One pending space is kept so that the user can type
    the next word; committing the field applies the final trim."""
    cleaned = clean_text(text)
    if text and text[-1].isspace() and cleaned and len(cleaned) < TEXT_LIMIT:
        cleaned += " "
    return cleaned
