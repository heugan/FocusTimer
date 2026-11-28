"""The Tk app: timer view and settings view (SPEC-001 to SPEC-011)."""

from __future__ import annotations

import tkinter as tk
from dataclasses import fields
from datetime import datetime

from ..domain.session import LONG, POMODORO, SHORT, PomodoroSession, format_time
from ..domain.settings import SOUND_LABELS, Settings
from ..domain.text import TEXT_LIMIT, clean_text
from ..application.ports import FolderOpener, SettingsStore, SoundOutput, WallClock, WorkLogSink
from ..domain.worklog import format_line, minutes_text
from .theme import (FONT, HEIGHT, INK, INK_SOFT, MODE_LABELS, PANEL, STATUS, TASK_LAYOUT_HEIGHT, THEMES, WIDTH,
                    _blend, _round_rect)


class PomodoroApp:
    def __init__(self, root: tk.Tk, settings_store: SettingsStore, work_log: WorkLogSink, sound: SoundOutput,
                 folder_opener: FolderOpener, wall_clock: WallClock = datetime.now):
        self.root = root
        self.settings_store = settings_store
        self.settings = settings_store.load()
        self.session = PomodoroSession(self.settings)
        self.player = sound
        self.work_log = work_log
        self.folder_opener = folder_opener
        self.wall_clock = wall_clock
        self.sound_playing = None  # after-id that clears the "Stop" state
        self.k = root.winfo_fpixels("1i") / 96  # DPI scale for canvas coordinates
        self.view = "timer"
        self._theme_mode = None
        self._task_layout_offset = 0
        self.current_note = ""
        self.committed_task = ""
        self.interruption_panel_visible = False

        root.title("Pomodoro")
        root.resizable(False, False)
        root.configure(bg=PANEL)
        root.protocol("WM_DELETE_WINDOW", self.on_close)

        self._build_timer_view()
        self._build_settings_view()
        self._set_task_layout()
        self.canvas.pack()

        # Focused buttons/inputs handle their own keys; avoid double-triggering
        def shortcut(view, action):
            def handler(e):
                if self.view == view and not isinstance(e.widget, (tk.Button, tk.Spinbox, tk.Scale, tk.Entry)):
                    action()
            return handler
        root.bind("<space>", shortcut("timer", self.toggle))
        root.bind("<KeyPress-r>", shortcut("timer", self.reset))
        root.bind("<KeyPress-n>", shortcut("timer", self.next_step))
        root.bind("<Escape>", lambda e: self.cancel_interruption_panel() if self.interruption_panel_visible else (
            self.show_timer() if self.view == "settings" else None))
        root.bind("<Return>", lambda e: self.apply_settings())

        self.refresh()
        self.update_loop()
        # Generate the alert sound up front so it plays without delay when a period ends
        root.after(300, lambda: self.player.prepare(
            self.settings.sound, self.settings.sound_seconds, self.settings.volume))

    def px(self, v: float) -> int:
        return int(v * self.k)

    # --- timer view
    def _build_timer_view(self):
        px = self.px
        c = self.canvas = tk.Canvas(self.root, width=px(WIDTH), height=px(HEIGHT),
                                    highlightthickness=0, bd=0)

        def clickable(tag, action):
            c.tag_bind(tag, "<Button-1>", lambda e: action())
            c.tag_bind(tag, "<Enter>", lambda e: c.configure(cursor="hand2"))
            c.tag_bind(tag, "<Leave>", lambda e: c.configure(cursor=""))

        # Mode tabs
        self.tabs = {}
        for mode, x in ((POMODORO, 80), (SHORT, 185), (LONG, 290)):
            tag = f"tab_{mode}"
            pill = c.create_polygon(0, 0, 0, 0, smooth=True, fill="", outline="", tags=(tag,))
            text = c.create_text(px(x), px(34), text=MODE_LABELS[mode], fill=INK,
                                 font=(FONT, 10), tags=(tag,))
            x1, y1, x2, y2 = c.bbox(text)
            c.coords(pill, *_round_rect(x1 - px(10), y1 - px(4), x2 + px(10), y2 + px(4), px(12)))
            clickable(tag, lambda m=mode: self.select_mode(m))
            self.tabs[mode] = (pill, text)
        c.create_text(px(WIDTH - 24), px(34), text="⚙", fill=INK, font=(FONT, 16), tags=("gear",))
        clickable("gear", self.show_settings)

        # Time and status
        self.time_text = c.create_text(px(WIDTH / 2), px(125), fill=INK, font=(FONT, 60, "bold"))
        self.status_text = c.create_text(px(WIDTH / 2), px(185), fill=INK_SOFT, font=(FONT, 11))

        # Controls
        btn = dict(font=(FONT, 12, "bold"), width=7, relief="flat", bd=0, pady=5, bg="white",
                   activebackground="#eef2f7", cursor="hand2")
        self.start_button = tk.Button(c, text="Start", command=self.toggle, **btn)
        self.reset_button = tk.Button(c, text="Reset", command=self.reset, fg=INK, **btn)
        self.next_button = tk.Button(c, text="Skip", command=self.next_step, fg=INK, **btn)
        for b, dx in ((self.start_button, -105), (self.reset_button, 0), (self.next_button, 105)):
            c.create_window(px(WIDTH / 2 + dx), px(235), window=b, tags=("controls",))

        # Optional task UI. It remains hidden until the opt-in setting is enabled.
        self.task_var = tk.StringVar()
        self.task_var.trace_add("write", lambda *_: self._clean_var(self.task_var))
        self.task_entry = tk.Entry(c, textvariable=self.task_var, width=31, font=(FONT, 10), relief="flat")
        self.task_placeholder = False
        self.task_entry.bind("<FocusIn>", self.task_focus_in)
        self.task_entry.bind("<FocusOut>", self.task_focus_out)
        self.task_entry.bind("<Return>", self.commit_task)
        self.task_window = c.create_window(px(174), px(215), window=self.task_entry, tags=("task",))
        self.complete_button = tk.Button(c, text="✓", width=2, command=self.complete_task, bg="white",
                                         relief="flat", cursor="hand2", font=(FONT, 10, "bold"))
        self.complete_window = c.create_window(px(340), px(215), window=self.complete_button, tags=("task",))
        self.notice_text = c.create_text(px(WIDTH / 2), px(242), anchor="n", fill=INK_SOFT,
                                         font=(FONT, 8), tags=("task",),
                                         text="Don't enter personal data – the log is stored unencrypted in Documents\\FocusTimer.")
        self.note_text = c.create_text(px(WIDTH / 2), px(265), fill=INK_SOFT, font=(FONT, 9), tags=("task",))
        self._show_task_placeholder()

        panel = self.interruption_panel = tk.Frame(c, bg=PANEL)
        self.note_var = tk.StringVar()
        self.note_var.trace_add("write", lambda *_: self._clean_var(self.note_var))
        tk.Label(panel, text="Where were you? (optional)", bg=PANEL, fg=INK_SOFT,
                 font=(FONT, 8)).grid(row=0, column=0, columnspan=2, sticky="w")
        self.note_entry = tk.Entry(panel, textvariable=self.note_var, width=29, font=(FONT, 10))
        self.note_entry.grid(row=1, column=0, padx=(0, 6))
        self.note_entry.bind("<Return>", self.save_note)
        tk.Button(panel, text="Pause", command=self.save_note, bg="white", relief="flat").grid(row=1, column=1)
        tk.Label(panel, text="Don't enter personal data – the log is stored unencrypted in Documents\\FocusTimer.",
                 bg=PANEL, fg=INK_SOFT, font=(FONT, 8)).grid(row=2, column=0, columnspan=2, pady=(4, 0))
        self.interruption_window = c.create_window(px(WIDTH / 2), px(300), window=panel, state="hidden", tags=("interruption",))

        # Session progress card
        self.card = c.create_polygon(*_round_rect(px(20), px(280), px(WIDTH - 20), px(HEIGHT - 20), px(16)),
                                     smooth=True, outline="", tags=("session",))
        c.create_text(px(40), px(305), text="Session", anchor="w", fill=INK, font=(FONT, 10, "bold"), tags=("session",))
        self.finished_text = c.create_text(px(WIDTH - 40), px(305), anchor="e", fill=INK_SOFT,
                                            font=(FONT, 9), tags=("session",))
        self.step_text = c.create_text(px(WIDTH / 2), px(392), fill=INK, font=(FONT, 11, "bold"), tags=("session",))
        self.next_text = c.create_text(px(WIDTH / 2), px(414), fill=INK_SOFT, font=(FONT, 9), tags=("session",))
        self.bar_bg = c.create_polygon(*_round_rect(px(40), px(440), px(WIDTH - 40), px(450), px(5)),
                                       smooth=True, outline="", tags=("session",))
        self.bar = c.create_polygon(0, 0, 0, 0, smooth=True, outline="", tags=("session",))
        self.bar_text = c.create_text(px(WIDTH / 2), px(470), fill=INK_SOFT, font=(FONT, 9), tags=("session",))

    def _clean_var(self, var: tk.StringVar) -> None:
        """Keep entry text safe and bounded without swallowing a typed space."""
        value = var.get()
        cleaned = clean_text(value)
        # `clean_text` trims by design. Preserve one pending space so a user can
        # type the next word; committing the field applies the final trim.
        if value and value[-1].isspace() and cleaned and len(cleaned) < TEXT_LIMIT:
            cleaned += " "
        if value != cleaned:
            var.set(cleaned)

    def _show_task_placeholder(self) -> None:
        self.task_placeholder = True
        self.task_var.set("What are you working on? (optional)")
        self.task_entry.configure(fg=INK_SOFT)

    def _task_text(self) -> str:
        return "" if self.task_placeholder else clean_text(self.task_var.get())

    def task_focus_in(self, _event=None) -> None:
        if self.task_placeholder:
            self.task_placeholder = False
            self.task_var.set("")
            self.task_entry.configure(fg=INK)

    def task_focus_out(self, _event=None) -> None:
        self.commit_task()
        if not self.task_var.get():
            self._show_task_placeholder()

    def _set_task_layout(self) -> None:
        """Show or hide the opt-in task controls without changing the default view."""
        c, px = self.canvas, self.px
        target = TASK_LAYOUT_HEIGHT if self.settings.work_log else 0
        delta = target - self._task_layout_offset
        if delta:
            c.move("controls", 0, px(delta))
            c.move("session", 0, px(delta))
            self._task_layout_offset = target
        c.configure(height=px(HEIGHT + target))
        state = "normal" if self.settings.work_log else "hidden"
        c.itemconfigure("task", state=state)
        if not self.settings.work_log:
            self.interruption_panel_visible = False
            c.itemconfigure(self.interruption_window, state="hidden")
        self._theme_mode = None

    def _log(self, event: str, text: str = "") -> None:
        if self.settings.work_log:
            when = self.wall_clock()
            self.work_log.write(when, format_line(when, event, text))

    def _stop_text(self) -> str:
        return minutes_text(self.session.elapsed_minutes(), self._task_text())

    def _clear_note(self) -> None:
        self.current_note = ""
        self.canvas.itemconfigure(self.note_text, text="")

    def commit_task(self, _event=None):
        task = self._task_text()
        if not self.task_placeholder:
            self.task_var.set(task)
        if task != self.committed_task:
            if self.session.running and self.session.mode == POMODORO:
                self._log("Switch", task)
            self.committed_task = task
        return "break" if _event is not None else None

    def complete_task(self) -> None:
        task = self._task_text()
        if task:
            self._log("Complete", task)
            self.task_var.set("")
            self.committed_task = ""
            self._show_task_placeholder()

    def show_interruption_panel(self) -> None:
        self.note_var.set("")
        self.interruption_panel_visible = True
        self.canvas.itemconfigure("controls", state="hidden")
        self.canvas.itemconfigure(self.interruption_window, state="normal")
        self.note_entry.focus_set()

    def save_note(self, _event=None):
        note = clean_text(self.note_var.get())
        self.current_note = note
        self.canvas.itemconfigure(self.note_text, text=f"↩ You were: {note}" if note else "")
        self._log("Pause", note)
        self.interruption_panel_visible = False
        self.canvas.itemconfigure(self.interruption_window, state="hidden")
        self.canvas.itemconfigure("controls", state="normal")
        self.refresh()
        return "break" if _event is not None else None

    def cancel_interruption_panel(self) -> None:
        if not self.interruption_panel_visible:
            return
        self.note_var.set("")
        self.save_note()

    def _apply_theme(self, mode):
        """Redraw the sky gradient and recolor the card for a mode."""
        c, px = self.canvas, self.px
        top, horizon, accent = THEMES[mode]
        c.delete("sky")
        h, w, step = int(c.cget("height")), px(WIDTH), 2
        for y in range(0, h, step):
            color = _blend(top, horizon, y / h)
            c.create_rectangle(0, y, w, y + step, fill=color, outline="", tags=("sky",))
        c.tag_lower("sky")
        self.card_color = _blend(horizon, "#ffffff", 0.6)
        c.itemconfigure(self.card, fill=self.card_color)
        c.itemconfigure(self.bar_bg, fill=_blend(self.card_color, INK, 0.12))
        c.itemconfigure(self.bar, fill=accent)
        self.start_button.configure(fg=accent, activeforeground=accent)
        self._theme_mode = mode

    def _draw_steps(self):
        c, px = self.canvas, self.px
        c.delete("steps")
        steps, current = self.session.cycle_steps()
        y, left, right = px(352 + self._task_layout_offset), px(50), px(WIDTH - 50)
        gap = (right - left) / max(1, len(steps) - 1)
        upcoming = _blend(self.card_color, INK, 0.15)
        c.create_line(left, y, right, y, fill=upcoming, width=max(1, px(2)), tags=("steps",))
        for i, mode in enumerate(steps):
            x = left + i * gap
            r = min({POMODORO: px(10), SHORT: px(5), LONG: px(8)}[mode], gap * 0.42)
            accent = THEMES[mode][2]
            if i < current or (i == current and self.session.finished):
                fill, outline, width = accent, accent, 1
            elif i == current:
                fill, outline, width = "white", accent, max(2, px(3))
            else:
                fill, outline, width = upcoming, upcoming, 1
            c.create_oval(x - r, y - r, x + r, y + r, fill=fill, outline=outline, width=width,
                          tags=("steps",))

    # --- settings view
    def _build_settings_view(self):
        px = self.px
        f = self.settings_view = tk.Frame(self.root, bg=PANEL, width=px(WIDTH), height=px(HEIGHT + 80))
        f.pack_propagate(False)
        label = dict(bg=PANEL, fg=INK, font=(FONT, 10))

        header = tk.Frame(f, bg=PANEL)
        header.pack(fill="x", padx=12, pady=(12, 6))
        tk.Button(header, text="←  Back", command=self.show_timer, relief="flat", bd=0, bg=PANEL,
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
            var = self.vars[name] = tk.IntVar(value=getattr(self.settings, name))
            tk.Spinbox(body, from_=1, to=maximum, width=5, textvariable=var, font=(FONT, 10),
                       command=self.apply_settings).grid(row=row, column=1, sticky="e", pady=3)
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
        self.sound_var = tk.StringVar(value=SOUND_LABELS[self.settings.sound])
        menu = tk.OptionMenu(sound_row, self.sound_var, *SOUND_LABELS.values(),
                             command=lambda _: self.on_sound_changed())
        menu.configure(width=11, font=(FONT, 9), bg="white", relief="flat", highlightthickness=0)
        menu.pack(side="left")
        self.test_button = tk.Button(sound_row, text="▶ Test", width=7, command=self.test_sound,
                                     bg="white", relief="flat", cursor="hand2")
        self.test_button.pack(side="left", padx=(6, 0))

        tk.Label(body, text="Volume (%)", **label).grid(row=row, column=0, sticky="w", pady=3)
        self.vars["volume"] = tk.IntVar(value=self.settings.volume)
        volume = tk.Scale(body, from_=5, to=100, resolution=5, orient="horizontal", length=px(120),
                          variable=self.vars["volume"], command=lambda _: self.apply_settings(),
                          bg=PANEL, fg=INK, highlightthickness=0, troughcolor="#dde3ec", font=(FONT, 8))
        volume.grid(row=row, column=1, sticky="e")
        volume.bind("<ButtonRelease-1>", lambda e: self.play_sound())  # preview new level
        row += 1
        spin("sound_seconds", "Sound length (sec)", 60)

        section("WORK LOG")
        self.work_log_var = tk.BooleanVar(value=self.settings.work_log)
        tk.Checkbutton(body, text="Tasks and work log", variable=self.work_log_var, command=self.apply_settings,
                       bg=PANEL, fg=INK, activebackground=PANEL, font=(FONT, 10),
                       highlightthickness=0).grid(row=row, column=0, columnspan=2, sticky="w", pady=3)
        row += 1
        if self.folder_opener.available:
            tk.Button(body, text="Open log folder", command=self.open_log_folder, bg="white", relief="flat",
                      cursor="hand2").grid(row=row, column=0, columnspan=2, sticky="w", pady=3)

        footer = tk.Frame(f, bg=PANEL)
        footer.pack(side="bottom", fill="x", padx=28, pady=18)
        tk.Label(footer, text="Changes apply immediately and are saved\nwhen you go back.",
                 bg=PANEL, fg=INK_SOFT, font=(FONT, 8), justify="left").pack(side="left")
        tk.Button(footer, text="Defaults", width=9, command=self.restore_defaults, bg="white",
                  relief="flat", cursor="hand2").pack(side="right")

    def show_settings(self):
        self.canvas.pack_forget()
        self.settings_view.pack()
        self.view = "settings"

    def show_timer(self):
        self.apply_settings()
        self.settings_store.save(self.settings)
        self.settings_view.pack_forget()
        self.canvas.pack()
        self.view = "timer"
        self.refresh()

    def open_log_folder(self) -> None:
        self.folder_opener.open()

    # --- actions
    def toggle(self):
        self.stop_sound()
        if self.session.running:
            self.session.pause()
            if self.settings.work_log and self.session.mode == POMODORO:
                self.show_interruption_panel()
        else:
            fresh = self.session.remaining == self.session.duration()
            if self.session.finished:  # Start after time's up goes straight to the next period
                self.session.advance()
                fresh = True
            self.session.start()
            if self.settings.work_log and self.session.mode == POMODORO:
                if fresh:
                    self.committed_task = self._task_text()
                    self._log("Pomodoro", self.committed_task)
                else:
                    self.commit_task()
                    self._log("Resume")
        self.refresh()

    def reset(self):
        self.stop_sound()
        self.cancel_interruption_panel()
        if self.session.mode == POMODORO and self.session.remaining < self.session.duration() and not self.session.finished:
            self._log("Stopped", self._stop_text())
        self.session.reset()
        self._clear_note()
        self.refresh()

    def next_step(self):
        self.stop_sound()
        self.cancel_interruption_panel()
        finished = self.session.finished
        if self.session.mode == POMODORO and self.session.remaining < self.session.duration() and not self.session.finished:
            self._log("Stopped", self._stop_text())
        self.session.advance()
        if finished:  # Next (after time's up) starts the following period right away; Skip doesn't
            self.session.start()
        self._clear_note()
        self.refresh()

    def select_mode(self, mode):
        self.stop_sound()
        self.cancel_interruption_panel()
        if self.session.mode == POMODORO and self.session.remaining < self.session.duration() and not self.session.finished:
            self._log("Stopped", self._stop_text())
        self.session.set_mode(mode)
        self._clear_note()
        self.refresh()

    def read_settings(self) -> Settings | None:
        try:
            values = {k: int(v.get()) for k, v in self.vars.items()}
        except (tk.TclError, ValueError):
            return None
        if any(v < 1 for v in values.values()):
            return None
        sound = next(k for k, label in SOUND_LABELS.items() if label == self.sound_var.get())
        return Settings(sound=sound, work_log=self.work_log_var.get(), **values)

    def apply_settings(self):
        new = self.read_settings()
        if new is None or new == self.settings:
            return
        old_duration = self.session.duration()
        for f in fields(Settings):
            setattr(self.settings, f.name, getattr(new, f.name))
        self._set_task_layout()
        # Show a new duration right away if the timer hasn't been started in this period
        s = self.session
        if not s.running and not s.finished and s.remaining == old_duration:
            s.reset()
        self.refresh()

    def restore_defaults(self):
        defaults = Settings()
        for name, var in self.vars.items():
            var.set(getattr(defaults, name))
        self.sound_var.set(SOUND_LABELS[defaults.sound])
        self.work_log_var.set(defaults.work_log)
        self.apply_settings()

    def on_close(self):
        self.stop_sound()
        self.cancel_interruption_panel()
        self.apply_settings()
        self.settings_store.save(self.settings)
        self.root.destroy()

    # --- sound
    def play_sound(self) -> bool:
        self.stop_sound()
        st = self.settings
        if not self.player.play(st.sound, st.sound_seconds, st.volume):
            return False
        self.test_button.configure(text="■ Stop")
        self.sound_playing = self.root.after(st.sound_seconds * 1000, self._sound_finished)
        return True

    def _sound_finished(self):
        self.sound_playing = None
        self.test_button.configure(text="▶ Test")

    def stop_sound(self):
        if self.sound_playing is not None:
            self.root.after_cancel(self.sound_playing)
            self.player.stop()
            self._sound_finished()

    def test_sound(self):
        if self.sound_playing is not None:
            self.stop_sound()
        else:
            self.apply_settings()
            if not self.play_sound():
                self.root.bell()

    def on_sound_changed(self):
        self.apply_settings()
        self.play_sound()  # preview the newly selected sound

    # --- loop & rendering
    def update_loop(self):
        if self.session.tick():
            if self.settings.work_log and self.session.mode == POMODORO:
                self._log("Done", self._stop_text())
                self._clear_note()
            self.alert()
        self.refresh()
        self.root.after(200, self.update_loop)

    def alert(self):
        if not self.play_sound():
            self.root.bell()
        self.root.deiconify()
        self.root.lift()
        self.root.attributes("-topmost", True)
        self.root.after(1500, lambda: self.root.attributes("-topmost", False))
        self.root.focus_force()

    def refresh(self):
        s, c, px = self.session, self.canvas, self.px
        label = MODE_LABELS[s.mode]
        time_str = format_time(s.remaining)
        self.root.title(f"Done – {label}" if s.finished else f"{time_str} – {label}")
        if self.view != "timer":
            return
        if self._theme_mode != s.mode:
            self._apply_theme(s.mode)
        top, _, accent = THEMES[s.mode]

        for mode, (pill, text) in self.tabs.items():
            active = mode == s.mode
            c.itemconfigure(pill, fill=_blend(top, "#ffffff", 0.55) if active else "")
            c.itemconfigure(text, font=(FONT, 10, "bold" if active else "normal"))

        c.itemconfigure(self.time_text, text=time_str)
        if s.finished:
            status = "Time's up! Press Next to continue"
        elif s.running:
            status = STATUS[s.mode]
        elif s.remaining < s.duration():
            status = "Paused"
        else:
            status = "Ready when you are"
        c.itemconfigure(self.status_text, text=status)
        self.start_button.configure(text="Pause" if s.running else "Start")
        self.next_button.configure(text="Next" if s.finished else "Skip")

        # Session progress
        n = self.settings.pomodoros_before_long
        steps, index = s.cycle_steps()
        c.itemconfigure(self.finished_text, text=f"Pomodoros finished: {s.finished_pomodoros}")
        if s.mode == POMODORO:
            c.itemconfigure(self.step_text, text=f"Pomodoro {index // 2 + 1} of {n}")
        else:
            c.itemconfigure(self.step_text, text=label)
        upcoming = s.next_mode() if s.finished or s.mode != POMODORO else (
            LONG if (s.finished_pomodoros + 1) % n == 0 else SHORT)
        c.itemconfigure(self.next_text, text=f"Next: {MODE_LABELS[upcoming]}")
        self._draw_steps()

        offset = self._task_layout_offset
        x1, x2 = px(40), px(WIDTH - 40)
        fill_to = x1 + (x2 - x1) * s.progress()
        if fill_to - x1 < px(2):
            c.coords(self.bar, 0, 0, 0, 0)
        else:
            c.coords(self.bar, *_round_rect(x1, px(440 + offset), fill_to, px(450 + offset), px(5)))
        total = s.duration() / 60
        elapsed = total - s.remaining / 60
        c.itemconfigure(self.bar_text, text=f"{int(elapsed)} of {int(total)} min · {int(s.progress() * 100)}%")
