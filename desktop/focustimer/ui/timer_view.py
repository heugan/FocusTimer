"""The timer view: a fixed-size canvas with the timer, the Task row and the Session card (ADR-0005)."""

from __future__ import annotations

import tkinter as tk
from typing import TYPE_CHECKING

from ..application.focus_timer import TimerState
from ..domain.session import LONG, POMODORO, SHORT, format_time
from ..domain.text import clean_text, clean_typing
from .theme import (FONT, HEIGHT, INK, INK_SOFT, MODE_LABELS, NOTICE, PANEL, STATUS, TASK_LAYOUT_HEIGHT, THEMES,
                    WIDTH, blend, round_rect)

if TYPE_CHECKING:
    from .app import PomodoroApp

PLACEHOLDER = "What are you working on? (optional)"
LETTER_MODES = {"P": POMODORO, "S": SHORT, "L": LONG}


class TimerView:
    def __init__(self, app: PomodoroApp):
        self.app = app
        self.px = app.px
        self._theme_mode = None
        self._task_layout_offset = 0
        self.interruption_panel_visible = False
        self._build()

    def _build(self):
        app, px = self.app, self.px
        c = self.canvas = tk.Canvas(app.root, width=px(WIDTH), height=px(HEIGHT), highlightthickness=0, bd=0)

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
            c.coords(pill, *round_rect(x1 - px(10), y1 - px(4), x2 + px(10), y2 + px(4), px(12)))
            clickable(tag, lambda m=mode: app.select_mode(m))
            self.tabs[mode] = (pill, text)
        c.create_text(px(WIDTH - 24), px(34), text="⚙", fill=INK, font=(FONT, 16), tags=("gear",))
        clickable("gear", app.show_settings)

        # Time and status
        self.time_text = c.create_text(px(WIDTH / 2), px(125), fill=INK, font=(FONT, 60, "bold"))
        self.status_text = c.create_text(px(WIDTH / 2), px(185), fill=INK_SOFT, font=(FONT, 11))

        # Controls
        btn = dict(font=(FONT, 12, "bold"), width=7, relief="flat", bd=0, pady=5, bg="white",
                   activebackground="#eef2f7", cursor="hand2")
        self.start_button = tk.Button(c, text="Start", command=app.toggle, **btn)
        self.reset_button = tk.Button(c, text="Reset", command=app.reset, fg=INK, **btn)
        self.next_button = tk.Button(c, text="Skip", command=app.next_step, fg=INK, **btn)
        for b, dx in ((self.start_button, -105), (self.reset_button, 0), (self.next_button, 105)):
            c.create_window(px(WIDTH / 2 + dx), px(235), window=b, tags=("controls",))

        # Optional task UI. It remains hidden until the opt-in setting is enabled.
        self.task_var = tk.StringVar()
        self.task_var.trace_add("write", lambda *_: self._task_typed())
        self.task_entry = tk.Entry(c, textvariable=self.task_var, width=31, font=(FONT, 10), relief="flat")
        self.task_placeholder = False
        self.task_entry.bind("<FocusIn>", self.task_focus_in)
        self.task_entry.bind("<FocusOut>", self.task_focus_out)
        self.task_entry.bind("<Return>", self._commit_task_key)
        self.task_window = c.create_window(px(174), px(215), window=self.task_entry, tags=("task",))
        self.complete_button = tk.Button(c, text="✓", width=2, command=app.complete_task, bg="white",
                                         relief="flat", cursor="hand2", font=(FONT, 10, "bold"))
        self.complete_window = c.create_window(px(340), px(215), window=self.complete_button, tags=("task",))
        self.notice_text = c.create_text(px(WIDTH / 2), px(242), anchor="n", fill=INK_SOFT,
                                         font=(FONT, 8), tags=("task",), text=NOTICE)
        self.note_text = c.create_text(px(WIDTH / 2), px(265), fill=INK_SOFT, font=(FONT, 9), tags=("task",))
        self.show_task_placeholder()

        panel = self.interruption_panel = tk.Frame(c, bg=PANEL)
        self.note_var = tk.StringVar()
        self.note_var.trace_add("write", lambda *_: self._clean_var(self.note_var))
        tk.Label(panel, text="Where were you? (optional)", bg=PANEL, fg=INK_SOFT,
                 font=(FONT, 8)).grid(row=0, column=0, columnspan=2, sticky="w")
        self.note_entry = tk.Entry(panel, textvariable=self.note_var, width=29, font=(FONT, 10))
        self.note_entry.grid(row=1, column=0, padx=(0, 6))
        self.note_entry.bind("<Return>", self._save_note_key)
        tk.Button(panel, text="Pause", command=app.save_note, bg="white", relief="flat").grid(row=1, column=1)
        tk.Label(panel, text=NOTICE, bg=PANEL, fg=INK_SOFT, font=(FONT, 8)).grid(
            row=2, column=0, columnspan=2, pady=(4, 0))
        self.interruption_window = c.create_window(px(WIDTH / 2), px(300), window=panel, state="hidden",
                                                   tags=("interruption",))

        # Session progress card
        self.card = c.create_polygon(*round_rect(px(20), px(280), px(WIDTH - 20), px(HEIGHT - 20), px(16)),
                                     smooth=True, outline="", tags=("session",))
        c.create_text(px(40), px(305), text="Session", anchor="w", fill=INK, font=(FONT, 10, "bold"),
                      tags=("session",))
        self.finished_text = c.create_text(px(WIDTH - 40), px(305), anchor="e", fill=INK_SOFT,
                                           font=(FONT, 9), tags=("session",))
        self.step_text = c.create_text(px(WIDTH / 2), px(392), fill=INK, font=(FONT, 11, "bold"), tags=("session",))
        self.next_text = c.create_text(px(WIDTH / 2), px(414), fill=INK_SOFT, font=(FONT, 9), tags=("session",))
        self.bar_bg = c.create_polygon(*round_rect(px(40), px(440), px(WIDTH - 40), px(450), px(5)),
                                       smooth=True, outline="", tags=("session",))
        self.bar = c.create_polygon(0, 0, 0, 0, smooth=True, outline="", tags=("session",))
        self.bar_text = c.create_text(px(WIDTH / 2), px(470), fill=INK_SOFT, font=(FONT, 9), tags=("session",))

    # --- free-text fields
    @staticmethod
    def _clean_var(var: tk.StringVar) -> None:
        """Keep entry text safe and bounded without swallowing a typed space."""
        value = var.get()
        cleaned = clean_typing(value)
        if value != cleaned:
            var.set(cleaned)

    def _task_typed(self) -> None:
        self._clean_var(self.task_var)
        if not self.task_placeholder:
            self.app.timer.edit_task(self.task_var.get())

    def show_task_placeholder(self) -> None:
        self.task_placeholder = True
        self.task_var.set(PLACEHOLDER)
        self.task_entry.configure(fg=INK_SOFT)

    def task_text(self) -> str:
        return "" if self.task_placeholder else clean_text(self.task_var.get())

    def trim_task_field(self) -> None:
        """Apply the final trim that `clean_typing` leaves out while the user types."""
        if not self.task_placeholder:
            self.task_var.set(self.task_text())

    def task_focus_in(self, _event=None) -> None:
        if self.task_placeholder:
            self.task_placeholder = False
            self.task_var.set("")
            self.task_entry.configure(fg=INK)

    def task_focus_out(self, _event=None) -> None:
        self.app.commit_task()
        if not self.task_var.get():
            self.show_task_placeholder()

    def _commit_task_key(self, _event):
        self.app.commit_task()
        return "break"

    def _save_note_key(self, _event):
        self.app.save_note()
        return "break"

    # --- layout
    def set_task_layout(self, work_log: bool) -> None:
        """Show or hide the opt-in task controls without changing the default view."""
        c, px = self.canvas, self.px
        target = TASK_LAYOUT_HEIGHT if work_log else 0
        delta = target - self._task_layout_offset
        if delta:
            c.move("controls", 0, px(delta))
            c.move("session", 0, px(delta))
            self._task_layout_offset = target
        c.configure(height=px(HEIGHT + target))
        c.itemconfigure("task", state="normal" if work_log else "hidden")
        if not work_log:
            self.interruption_panel_visible = False
            c.itemconfigure(self.interruption_window, state="hidden")
        self._theme_mode = None

    def show_interruption_panel(self) -> None:
        self.note_var.set("")
        self.interruption_panel_visible = True
        self.canvas.itemconfigure("controls", state="hidden")
        self.canvas.itemconfigure(self.interruption_window, state="normal")
        self.note_entry.focus_set()

    def hide_interruption_panel(self) -> None:
        self.interruption_panel_visible = False
        self.canvas.itemconfigure(self.interruption_window, state="hidden")
        self.canvas.itemconfigure("controls", state="normal")

    # --- rendering
    def _apply_theme(self, mode):
        """Redraw the sky gradient and recolor the card for a mode."""
        c, px = self.canvas, self.px
        top, horizon, accent = THEMES[mode]
        c.delete("sky")
        h, w, step = int(c.cget("height")), px(WIDTH), 2
        for y in range(0, h, step):
            color = blend(top, horizon, y / h)
            c.create_rectangle(0, y, w, y + step, fill=color, outline="", tags=("sky",))
        c.tag_lower("sky")
        self.card_color = blend(horizon, "#ffffff", 0.6)
        c.itemconfigure(self.card, fill=self.card_color)
        c.itemconfigure(self.bar_bg, fill=blend(self.card_color, INK, 0.12))
        c.itemconfigure(self.bar, fill=accent)
        self.start_button.configure(fg=accent, activeforeground=accent)
        self._theme_mode = mode

    def _draw_steps(self, state: TimerState):
        c, px = self.canvas, self.px
        c.delete("steps")
        steps, current = [LETTER_MODES[letter] for letter in state.steps], state.step_index
        y, left, right = px(352 + self._task_layout_offset), px(50), px(WIDTH - 50)
        gap = (right - left) / max(1, len(steps) - 1)
        upcoming = blend(self.card_color, INK, 0.15)
        c.create_line(left, y, right, y, fill=upcoming, width=max(1, px(2)), tags=("steps",))
        for i, mode in enumerate(steps):
            x = left + i * gap
            r = min({POMODORO: px(10), SHORT: px(5), LONG: px(8)}[mode], gap * 0.42)
            accent = THEMES[mode][2]
            if i < current or (i == current and state.finished):
                fill, outline, width = accent, accent, 1
            elif i == current:
                fill, outline, width = "white", accent, max(2, px(3))
            else:
                fill, outline, width = upcoming, upcoming, 1
            c.create_oval(x - r, y - r, x + r, y + r, fill=fill, outline=outline, width=width,
                          tags=("steps",))

    def render(self, state: TimerState) -> None:
        c, px = self.canvas, self.px
        if self._theme_mode != state.mode:
            self._apply_theme(state.mode)
        top, _, accent = THEMES[state.mode]

        for mode, (pill, text) in self.tabs.items():
            active = mode == state.mode
            c.itemconfigure(pill, fill=blend(top, "#ffffff", 0.55) if active else "")
            c.itemconfigure(text, font=(FONT, 10, "bold" if active else "normal"))

        c.itemconfigure(self.time_text, text=format_time(state.remaining))
        if state.finished:
            status = "Time's up! Press Next to continue"
        elif state.running:
            status = STATUS[state.mode]
        elif state.paused:
            status = "Paused"
        else:
            status = "Ready when you are"
        c.itemconfigure(self.status_text, text=status)
        self.start_button.configure(text="Pause" if state.running else "Start")
        self.next_button.configure(text="Next" if state.finished else "Skip")
        c.itemconfigure(self.note_text, text=f"↩ You were: {state.note}" if state.note else "")

        # Session progress
        n = len(state.steps) // 2
        c.itemconfigure(self.finished_text, text=f"Pomodoros finished: {state.finished_pomodoros}")
        if state.mode == POMODORO:
            c.itemconfigure(self.step_text, text=f"Pomodoro {state.step_index // 2 + 1} of {n}")
        else:
            c.itemconfigure(self.step_text, text=MODE_LABELS[state.mode])
        c.itemconfigure(self.next_text, text=f"Next: {MODE_LABELS[state.upcoming_mode]}")
        self._draw_steps(state)

        offset = self._task_layout_offset
        x1, x2 = px(40), px(WIDTH - 40)
        fill_to = x1 + (x2 - x1) * state.progress
        if fill_to - x1 < px(2):
            c.coords(self.bar, 0, 0, 0, 0)
        else:
            c.coords(self.bar, *round_rect(x1, px(440 + offset), fill_to, px(450 + offset), px(5)))
        c.itemconfigure(self.bar_text, text=f"{state.elapsed_minutes} of {state.duration // 60} min · "
                                            f"{int(state.progress * 100)}%")
