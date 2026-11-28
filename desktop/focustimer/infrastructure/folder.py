"""Opening the Work log folder in Explorer (SPEC-009)."""

from __future__ import annotations

import os
from pathlib import Path


class ExplorerFolderOpener:
    """`FolderOpener` that uses `os.startfile`, which exists only on Windows."""

    def __init__(self, folder: Path):
        self.folder = folder
        self.available = hasattr(os, "startfile")

    def open(self) -> None:
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            if self.available:
                os.startfile(self.folder)
        except OSError:
            pass
