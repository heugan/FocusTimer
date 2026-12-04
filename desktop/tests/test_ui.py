"""Tk smoke tests: the views are wired to FocusTimer and render its state.

The rules themselves are tested without Tk (test_focus_timer.py and contract/).
These tests are skipped when Tk or a display is unavailable.
"""

import unittest

try:
    import tkinter as tk
except ImportError:  # Python built without Tk
    tk = None

from focustimer.application.focus_timer import FocusTimer
from focustimer.domain.settings import Settings

from .fakes import (FakeClock, FakeFolderOpener, FakeWallClock, MemorySettingsStore, RecordingAttention,
                    RecordingLog, SilentSound)

if tk is not None:
    from focustimer.ui.app import PomodoroApp

NOTICE = "Don't enter personal data – the log is stored unencrypted in Documents\\FocusTimer."


@unittest.skipIf(tk is None, "tkinter is not installed")
class AppSmokeTests(unittest.TestCase):
    settings = Settings(work_log=True)
    folder_available = True

    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f"Tk is unavailable: {error}")
        self.root.withdraw()
        self.clock = FakeClock()
        self.log = RecordingLog()
        self.store = MemorySettingsStore(self.settings)
        self.timer = FocusTimer(self.store, self.log, SilentSound(available=False), RecordingAttention(),
                                FakeFolderOpener(self.folder_available),
                                clock=self.clock, wall_clock=FakeWallClock(self.clock))
        self.app = PomodoroApp(self.root, self.timer)
        self.view = self.app.timer_view

    def tearDown(self):
        self.root.destroy()

    def enter_task(self, text):
        self.view.task_focus_in()
        self.view.task_var.set(text)
        self.app.commit_task()

    def canvas_text(self, item):
        return self.view.canvas.itemcget(item, "text")


class TimerViewTests(AppSmokeTests):
    def test_buttons_drive_the_timer_and_the_view_renders_it(self):
        self.view.start_button.invoke()
        self.assertTrue(self.timer.state.running)
        self.assertEqual(self.view.start_button.cget("text"), "Pause")
        self.clock.now += 61
        self.app.refresh()
        self.assertEqual(self.canvas_text(self.view.time_text), "23:59")
        self.assertEqual(self.root.title(), "23:59 – Pomodoro")
        self.view.next_button.invoke()
        self.assertEqual(self.timer.state.mode, "short")
        self.assertEqual(self.canvas_text(self.view.step_text), "Short Break")
        self.assertEqual(self.canvas_text(self.view.next_text), "Next: Pomodoro")

    def test_finished_period_shows_next_and_done(self):
        self.app.toggle()
        self.clock.now += 25 * 60
        self.app.update_loop()
        self.assertEqual(self.view.next_button.cget("text"), "Next")
        self.assertEqual(self.root.title(), "Done – Pomodoro")
        self.assertEqual(self.canvas_text(self.view.status_text), "Time's up! Press Next to continue")
        self.assertEqual(self.canvas_text(self.view.finished_text), "Pomodoros finished: 1")

    def test_task_entry_commits_to_focus_timer(self):
        self.enter_task("Write report")
        self.app.toggle()
        self.view.task_var.set("Second task")
        self.view.task_focus_out()
        self.assertEqual(self.log.events, [("Pomodoro", "Write report"), ("Switch", "Second task")])
        self.app.complete_task()
        self.assertEqual(self.log.events[-1], ("Complete", "Second task"))
        self.assertTrue(self.view.task_placeholder)
        self.assertEqual(self.view.task_var.get(), "What are you working on? (optional)")
        self.assertEqual(self.timer.state.task, "")

    def test_entry_sanitises_and_limits_pasted_text(self):
        self.view.task_focus_in()
        self.view.task_var.set("Two words ")
        self.assertEqual(self.view.task_var.get(), "Two words ")
        self.view.task_var.set("Two words together")
        self.assertEqual(self.view.task_text(), "Two words together")
        self.view.task_var.set("a\n" + "b" * 500)
        self.assertEqual(self.view.task_text(), "a " + "b" * 198)
        self.assertEqual(self.timer.state.task, "a " + "b" * 198)
        self.view.note_var.set("x | y\u202ez")
        self.assertEqual(self.view.note_var.get(), "x / yz")

    def test_task_ui_is_shown_when_enabled_and_hidden_when_turned_off(self):
        c = self.view.canvas
        self.root.update_idletasks()
        self.assertEqual(c.itemcget(self.view.task_window, "state"), "normal")
        self.assertEqual(c.itemcget(self.view.complete_window, "state"), "normal")
        self.assertGreater(int(c.cget("height")), self.app.px(520))
        self.assertEqual(self.view.task_var.get(), "What are you working on? (optional)")
        self.assertEqual(self.canvas_text(self.view.notice_text), NOTICE)

        self.app.settings_view.work_log_var.set(False)
        self.app.apply_settings()
        self.root.update_idletasks()
        self.assertEqual(c.itemcget(self.view.task_window, "state"), "hidden")
        self.assertEqual(c.itemcget(self.view.complete_window, "state"), "hidden")
        self.assertEqual(int(c.cget("height")), self.app.px(520))

    def test_interruption_panel_saves_or_cancels_the_note(self):
        c = self.view.canvas
        self.enter_task("Task")
        self.app.toggle()
        self.clock.now += 10
        self.app.toggle()
        self.root.update_idletasks()
        self.assertTrue(self.view.interruption_panel_visible)
        self.assertEqual(c.itemcget(self.view.interruption_window, "state"), "normal")
        self.assertEqual(c.itemcget("controls", "state"), "hidden")
        labels = [widget.cget("text") for widget in self.view.interruption_panel.winfo_children()
                  if isinstance(widget, tk.Label)]
        self.assertIn("Where were you? (optional)", labels)
        self.assertIn(NOTICE, labels)

        self.view.note_var.set("Section 3")
        self.app.save_note()
        self.assertFalse(self.view.interruption_panel_visible)
        self.assertEqual(c.itemcget("controls", "state"), "normal")
        self.assertEqual(self.canvas_text(self.view.note_text), "↩ You were: Section 3")

        self.app.toggle()  # resume
        self.app.toggle()  # pause again
        self.view.note_var.set("Not saved")
        self.app.cancel_note()  # Esc
        self.assertEqual(self.log.events[-1], ("Pause", ""))
        self.assertEqual(c.itemcget(self.view.interruption_window, "state"), "hidden")
        self.assertEqual(self.canvas_text(self.view.note_text), "")

    def test_reset_closes_the_panel_and_clears_the_note(self):
        self.app.toggle()
        self.clock.now += 60
        self.app.toggle()
        self.app.reset()
        self.assertFalse(self.view.interruption_panel_visible)
        self.assertEqual(self.log.events[-2:], [("Pause", ""), ("Stopped", "1 min")])


class SettingsViewTests(AppSmokeTests):
    def test_changes_apply_at_once_and_are_saved_on_back(self):
        self.app.show_settings()
        self.app.settings_view.vars["pomodoro_min"].set(30)
        self.app.apply_settings()
        self.assertEqual(self.timer.state.remaining, 30 * 60)
        self.app.show_timer()
        self.assertEqual(self.store.saved[-1].pomodoro_min, 30)
        self.app.restore_defaults()
        self.assertEqual(self.timer.settings, Settings())

    def test_open_log_folder_button_is_shown(self):
        buttons = [w.cget("text") for w in self.app.settings_view.frame.winfo_children()[1].winfo_children()
                   if isinstance(w, tk.Button)]
        self.assertIn("Open log folder", buttons)


class NoFolderOpenerTests(AppSmokeTests):
    folder_available = False

    def test_open_log_folder_button_is_hidden(self):
        buttons = [w.cget("text") for w in self.app.settings_view.frame.winfo_children()[1].winfo_children()
                   if isinstance(w, tk.Button)]
        self.assertNotIn("Open log folder", buttons)


class FeatureOffTests(AppSmokeTests):
    settings = Settings()

    def test_task_ui_is_hidden_by_default(self):
        c = self.view.canvas
        self.root.update_idletasks()
        self.assertEqual(c.itemcget(self.view.task_window, "state"), "hidden")
        self.assertEqual(int(c.cget("height")), self.app.px(520))
        self.app.toggle()
        self.app.toggle()
        self.assertFalse(self.view.interruption_panel_visible)
        self.assertEqual(self.log.lines, [])


if __name__ == "__main__":
    unittest.main()
