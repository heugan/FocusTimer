"""Where the app keeps its files on Windows (ADR-0004, ADR-0007)."""

from __future__ import annotations

import os
import tempfile
import uuid
from pathlib import Path


def settings_path() -> Path:
    base = os.environ.get("APPDATA") or Path.home()
    return Path(base) / "Pomodoro" / "settings.json"


def sound_cache_folder() -> Path:
    """Where the synthesized WAV files are kept for winsound."""
    return Path(tempfile.gettempdir()) / "Pomodoro"


def work_log_folder() -> Path:
    return documents_path() / "FocusTimer"


def documents_path() -> Path:
    """Return the Windows Documents folder, including redirected locations."""
    if os.name == "nt":
        try:
            import ctypes
            class GUID(ctypes.Structure):
                _fields_ = [("Data1", ctypes.c_ulong), ("Data2", ctypes.c_ushort),
                           ("Data3", ctypes.c_ushort), ("Data4", ctypes.c_ubyte * 8)]

            folder_id = uuid.UUID("{FDD39AD0-238F-46AF-ADB4-6C85480369C7}")
            guid = GUID(folder_id.time_low, folder_id.time_mid, folder_id.time_hi_version,
                        (ctypes.c_ubyte * 8).from_buffer_copy(folder_id.bytes[8:]))
            path = ctypes.c_wchar_p()
            if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(guid), 0, None, ctypes.byref(path)) == 0:
                try:
                    return Path(path.value)
                finally:
                    ctypes.windll.ole32.CoTaskMemFree(path)
        except (AttributeError, OSError):
            pass
    return Path.home() / "Documents"
