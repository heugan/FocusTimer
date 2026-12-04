"""The settings view behind the gear icon (SPEC-007, ADR-0006)."""

from __future__ import annotations

import tkinter as tk
from typing import TYPE_CHECKING

from ..domain.settings import SOUND_LABELS, Settings
from .theme import FONT, HEIGHT, INK, INK_SOFT, PANEL, WIDTH

if TYPE_CHECKING:
    from .app import PomodoroApp


class SettingsView:
    def __init__(self, app: PomodoroApp, settings: Settings, can_open_log_folder: bool):
        self.app = app
        self.px = app.px
        self._build(settings, can_open_log_folder)

    def _build(self, settings: Settings, can_open_log_folder: bool):
        app, px = self.app, self.px
        f = self.frame = tk.Frame(app.root, bg=PANEL, width=px(WIDTH), height=px(HEIGHT + 80))
        f.pack_propagate(False)
        label = dict(bg=PANEL, fg=INK, font=(FONT, 10))

        header = tk.Frame(f, bg=PANEL)
        header.pack(fill="x", padx=12, pady=(12, 6))
        tk.Button(header, text="←  Back", command=app.show_timer, relief="flat", bd=0, bg=PANEL,
                  fg=INK, activebackground="#e6ebf2", font=(FONT, 10), cursor="hand2",
                  padx=6, pady=2).pack(side="left")
        tk.Label(header, text="Settings", bg=PANEL, fg=INK, font=(FONT, 14, "bold")).pack(side="left", padx=10)

        body = tk.Frame(f, bg=PANEL)
        body.pack(fill="x", padx=28)
        body.columnconfigure(0, weight=1)
        self.vars = {}
        row = 0

        def section(title):
            nonlocal row
            tk.Label(body, text=title, bg=PANEL, fg=INK_SOFT, font=(FONT, 9, "bold")).grid(
                row=row, column=0, columnspan=2, sticky="w", pady=(14, 4))
            row += 1

        def spin(name, text, maximum):
            nonlocal row
            tk.Label(body, text=text, **label).grid(row=row, column=0, sticky="w", pady=3)
            var = self.vars[name] = tk.IntVar(value=getattr(settings, name))
            tk.Spinbox(body, from_=1, to=maximum, width=5, textvariable=var, font=(FONT, 10),
                       command=app.apply_settings).grid(row=row, column=1, sticky="e", pady=3)
            row += 1

        section("TIMER")
        spin("pomodoro_min", "Pomodoro (min)", 120)
        spin("short_break_min", "Short break (min)", 120)
        spin("long_break_min", "Long break (min)", 120)
        spin("pomodoros_before_long", "Long break after (pomodoros)", 12)

        section("SOUND")
        tk.Label(body, text="Sound", **label).grid(row=row, column=0, sticky="w", pady=3)
        sound_row = tk.Frame(body, bg=PANEL)
        sound_row.grid(row=row, column=1, sticky="e", pady=3)
        row += 1
        self.sound_var = tk.StringVar(value=SOUND_LABELS[settings.sound])
        menu = tk.OptionMenu(sound_row, self.sound_var, *SOUND_LABELS.values(),
                             command=lambda _: app.on_sound_changed())
        menu.configure(width=11, font=(FONT, 9), bg="white", relief="flat", highlightthickness=0)
        menu.pack(side="left")
        self.test_button = tk.Button(sound_row, text="▶ Test", width=7, command=app.test_sound,
                                     bg="white", relief="flat", cursor="hand2")
        self.test_button.pack(side="left", padx=(6, 0))

        tk.Label(body, text="Volume (%)", **label).grid(row=row, column=0, sticky="w", pady=3)
        self.vars["volume"] = tk.IntVar(value=settings.volume)
        volume = tk.Scale(body, from_=5, to=100, resolution=5, orient="horizontal", length=px(120),
                          variable=self.vars["volume"], command=lambda _: app.apply_settings(),
                          bg=PANEL, fg=INK, highlightthickness=0, troughcolor="#dde3ec", font=(FONT, 8))
        volume.grid(row=row, column=1, sticky="e")
        volume.bind("<ButtonRelease-1>", lambda e: app.play_sound())  # preview new level
        row += 1
        spin("sound_seconds", "Sound length (sec)", 60)

        section("WORK LOG")
        self.work_log_var = tk.BooleanVar(value=settings.work_log)
        tk.Checkbutton(body, text="Tasks and work log", variable=self.work_log_var, command=app.apply_settings,
                       bg=PANEL, fg=INK, activebackground=PANEL, font=(FONT, 10),
                       highlightthickness=0).grid(row=row, column=0, columnspan=2, sticky="w", pady=3)
        row += 1
        if can_open_log_folder:
            tk.Button(body, text="Open log folder", command=app.open_log_folder, bg="white", relief="flat",
                      cursor="hand2").grid(row=row, column=0, columnspan=2, sticky="w", pady=3)

        footer = tk.Frame(f, bg=PANEL)
        footer.pack(side="bottom", fill="x", padx=28, pady=18)
        tk.Label(footer, text="Changes apply immediately and are saved\nwhen you go back.",
                 bg=PANEL, fg=INK_SOFT, font=(FONT, 8), justify="left").pack(side="left")
        tk.Button(footer, text="Defaults", width=9, command=app.restore_defaults, bg="white",
                  relief="flat", cursor="hand2").pack(side="right")

    def read(self) -> Settings | None:
        """The settings in the fields, or None while a field holds no valid number."""
        try:
            values = {k: int(v.get()) for k, v in self.vars.items()}
        except (tk.TclError, ValueError):
            return None
        if any(v < 1 for v in values.values()):
            return None
        sound = next(k for k, label in SOUND_LABELS.items() if label == self.sound_var.get())
        return Settings(sound=sound, work_log=self.work_log_var.get(), **values)

    def show(self, settings: Settings) -> None:
        """Put these settings in the fields."""
        for name, var in self.vars.items():
            var.set(getattr(settings, name))
        self.sound_var.set(SOUND_LABELS[settings.sound])
        self.work_log_var.set(settings.work_log)

    def render_sound(self, playing: bool) -> None:
        text = "■ Stop" if playing else "▶ Test"
        if self.test_button.cget("text") != text:
            self.test_button.configure(text=text)
