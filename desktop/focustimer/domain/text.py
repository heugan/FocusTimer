"""Safe free text (SPEC-011)."""

from __future__ import annotations

import unicodedata

TEXT_LIMIT = 200


def clean_text(text: str, limit: int = TEXT_LIMIT) -> str:
    """Normalise free text so it is safe to display, persist and log."""
    text = unicodedata.normalize("NFC", text)
    text = "".join(" " if char in "\r\n\t\v\f\u0085  " else char for char in text)
    text = "".join(char for char in text if unicodedata.category(char) not in {"Cc", "Cf", "Cs", "Co"})
    text = text.replace("|", "/")
    return " ".join(text.split())[:limit].strip()
