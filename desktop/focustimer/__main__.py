"""Composition root: picks the adapters, wires them together and starts the UI (ADR-0010).

Run with:  py -m focustimer  (from the desktop folder)
"""

import tkinter as tk

from focustimer.infrastructure.folder import ExplorerFolderOpener
from focustimer.infrastructure.settings_file import JsonSettingsStore
from focustimer.infrastructure.sound import WinsoundOutput
from focustimer.infrastructure.worklog_file import WorkLogFile
from focustimer.ui.app import PomodoroApp


def main():
    try:  # crisp text on high-DPI Windows displays
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    work_log = WorkLogFile()
    root = tk.Tk()
    PomodoroApp(root, JsonSettingsStore(), work_log, WinsoundOutput(), ExplorerFolderOpener(work_log.folder))
    root.mainloop()


if __name__ == "__main__":
    main()
