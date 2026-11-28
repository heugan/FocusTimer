"""The Tk app: turns user events into `FocusTimer` calls and renders its state.

The rules live in `FocusTimer` and the domain. This module only decides which view is
shown, which use case a button or key means, and when to render.
"""

from __future__ import annotations

import tkinter as tk

from ..application.focus_timer import FocusTimer
from ..domain.session import format_time
from ..domain.settings import Settings
from .settings_view import SettingsView
from .theme import MODE_LABELS, PANEL
from .timer_view import TimerView


class WindowAttention:
    """`Attention` for a Tk window: beep, and bring the window to the front."""

    def __init__(self, root: tk.Tk):
        self.root = root

    def bell(self) -> None:
        self.root.bell()

    def bring_to_front(self) -> None:
        root = self.root
        root.deiconify()
        root.lift()
        root.attributes("-topmost", True)
        root.after(1500, lambda: root.attributes("-topmost", False))
        root.focus_force()


class PomodoroApp:
    def __init__(self, root: tk.Tk, timer: FocusTimer):
        self.root = root
        self.timer = timer
        self.k = root.winfo_fpixels("1i") / 96  # DPI scale for canvas coordinates
        self.view = "timer"

        root.title("Pomodoro")
        root.resizable(False, False)
        root.configure(bg=PANEL)
        root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.timer_view = TimerView(self)
        self.settings_view = SettingsView(self, timer.settings, timer.can_open_log_folder)
        self.timer_view.set_task_layout(timer.settings.work_log)
        self.timer_view.canvas.pack()

        # Focused buttons/inputs handle their own keys; avoid double-triggering
        def shortcut(view, action):
            def handler(e):
                if self.view == view and not isinstance(e.widget, (tk.Button, tk.Spinbox, tk.Scale, tk.Entry)):
                    action()
            return handler
        root.bind("<space>", shortcut("timer", self.toggle))
        root.bind("<KeyPress-r>", shortcut("timer", self.reset))
        root.bind("<KeyPress-n>", shortcut("timer", self.next_step))
        root.bind("<Escape>", lambda e: self.cancel_note() if self.timer_view.interruption_panel_visible else (
            self.show_timer() if self.view == "settings" else None))
        root.bind("<Return>", lambda e: self.apply_settings())

        self.refresh()
        self.update_loop()
        # Generate the alert sound up front so it plays without delay when a period ends
        root.after(300, timer.prepare_sound)

    def px(self, v: float) -> int:
        return int(v * self.k)

    # --- timer actions
    def toggle(self):
        state = self.timer.state
        if state.running:
            self.timer.pause()
            if self.timer.state.asking_note:  # an Interruption: ask "Where were you?"
                self.timer_view.show_interruption_panel()
        elif state.paused:
            self.timer.resume()
            self.timer_view.trim_task_field()
        else:
            self.timer.start()
        self._after_action()

    def reset(self):
        self.timer.reset()
        self._after_action()

    def next_step(self):
        if self.timer.state.finished:
            self.timer.next()
        else:
            self.timer.skip()
        self._after_action()

    def select_mode(self, mode):
        self.timer.select_mode(mode)
        self._after_action()

    # --- Task and Interruption
    def commit_task(self):
        self.timer_view.trim_task_field()
        self.timer.set_task(self.timer_view.task_text())

    def complete_task(self):
        if self.timer.complete_task():
            self.timer_view.task_var.set("")
            self.timer_view.show_task_placeholder()

    def save_note(self):
        self.timer.save_note(self.timer_view.note_var.get())
        self._after_action()

    def cancel_note(self):
        self.timer.cancel_note()
        self._after_action()

    def _after_action(self):
        if self.timer_view.interruption_panel_visible and not self.timer.state.asking_note:
            self.timer_view.hide_interruption_panel()  # the Note was saved or cancelled
        self.settings_view.render_sound(self.timer.sound_playing)
        self.refresh()

    # --- views
    def show_settings(self):
        self.timer_view.canvas.pack_forget()
        self.settings_view.frame.pack()
        self.view = "settings"

    def show_timer(self):
        self.apply_settings()
        self.timer.save_settings()
        self.settings_view.frame.pack_forget()
        self.timer_view.canvas.pack()
        self.view = "timer"
        self.refresh()

    def open_log_folder(self) -> None:
        self.timer.open_log_folder()

    # --- settings
    def apply_settings(self):
        new = self.settings_view.read()
        if new is None or not self.timer.apply_settings(new):
            return
        self.timer_view.set_task_layout(new.work_log)
        self.refresh()

    def restore_defaults(self):
        self.settings_view.show(Settings())
        self.apply_settings()

    def on_close(self):
        self.timer.stop_sound()
        self.timer.cancel_note()
        self.apply_settings()
        self.timer.save_settings()
        self.root.destroy()

    # --- sound
    def play_sound(self) -> bool:
        played = self.timer.play_sound()
        self.settings_view.render_sound(self.timer.sound_playing)
        return played

    def test_sound(self):
        if self.timer.sound_playing:
            self.timer.stop_sound()
        else:
            self.apply_settings()
            if not self.timer.play_sound():
                self.root.bell()
        self.settings_view.render_sound(self.timer.sound_playing)

    def on_sound_changed(self):
        self.apply_settings()
        self.play_sound()  # preview the newly selected sound

    # --- loop & rendering
    def update_loop(self):
        self.timer.tick()  # alerts through Attention when a period ends
        self.settings_view.render_sound(self.timer.sound_playing)
        self.refresh()
        self.root.after(200, self.update_loop)

    def refresh(self):
        state = self.timer.state
        label = MODE_LABELS[state.mode]
        self.root.title(f"Done – {label}" if state.finished else f"{format_time(state.remaining)} – {label}")
        if self.view != "timer":
            return
        self.timer_view.render(state)
