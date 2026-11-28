"""Composition root: starts the app.

Run with:  py -m focustimer  (from the desktop folder)
"""

import tkinter as tk

from focustimer.ui.app import PomodoroApp


def main():
    try:  # crisp text on high-DPI Windows displays
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    root = tk.Tk()
    PomodoroApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
