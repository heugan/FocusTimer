"""Tk smoke tests. They are skipped when Tk or a display is unavailable."""

import unittest

try:
    import tkinter as tk
except ImportError:  # Python built without Tk
    tk = None

from focustimer.domain.session import POMODORO, PomodoroSession
from focustimer.domain.settings import Settings

from .fakes import FakeClock, FakeFolderOpener, MemorySettingsStore, RecordingLog, SilentSound

if tk is not None:
    from focustimer.ui.app import PomodoroApp


@unittest.skipIf(tk is None, "tkinter is not installed")
class WorkLogAppTests(unittest.TestCase):
    """Exercise the event wiring without creating persistent settings or logs."""

    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f"Tk is unavailable: {error}")
        self.root.withdraw()
        self.log = RecordingLog()
        self.app = PomodoroApp(self.root, MemorySettingsStore(), self.log, SilentSound(available=False),
                               FakeFolderOpener())
        self.clock = FakeClock()
        self.app.settings = Settings(work_log=True)
        self.app.session = PomodoroSession(self.app.settings, clock=self.clock)
        self.app._set_task_layout()

    def tearDown(self):
        self.root.destroy()

    def enter_task(self, text):
        self.app.task_focus_in()
        self.app.task_var.set(text)
        self.app.commit_task()

    def test_pause_resume_and_stop_log_active_minutes(self):
        self.enter_task("Write report")
        self.app.toggle()
        self.assertEqual(self.log.events, [("Pomodoro", "Write report")])

        self.clock.now += 125
        self.app.toggle()
        self.assertTrue(self.app.interruption_panel_visible)
        self.app.note_var.set("Section 3")
        self.app.save_note()
        self.assertEqual(self.log.events[-1], ("Pause", "Section 3"))
        self.assertIn("Section 3", self.app.canvas.itemcget(self.app.note_text, "text"))

        self.clock.now += 600  # paused time must not be counted
        self.app.toggle()
        self.clock.now += 60
        self.app.reset()
        self.assertEqual(self.log.events[-2:], [("Resume", ""), ("Stopped", "3 min – Write report")])
        self.assertEqual(self.app.canvas.itemcget(self.app.note_text, "text"), "")

    def test_task_switch_complete_and_opt_out(self):
        self.enter_task("First task")
        self.app.toggle()
        self.app.task_var.set("Second task")
        self.app.commit_task()
        self.app.complete_task()
        self.assertEqual(
            self.log.events,
            [("Pomodoro", "First task"), ("Switch", "Second task"), ("Complete", "Second task")],
        )
        self.assertEqual(self.app._task_text(), "")

        self.app.settings.work_log = False
        self.app.task_focus_in()
        self.app.task_var.set("Ignored task")
        self.app.session.reset()
        self.app.toggle()
        self.assertEqual(len(self.log.events), 3)

    def test_done_and_skip_write_the_correct_single_event(self):
        self.enter_task("Timer task")
        self.app.alert = lambda: None  # the alert itself is not part of log behaviour
        self.app.toggle()
        self.clock.now += self.app.session.duration()
        self.app.update_loop()
        self.assertEqual(self.log.events, [("Pomodoro", "Timer task"), ("Done", "25 min – Timer task")])

        self.app.next_step()  # move to the short break; a completed pomodoro must not be stopped too
        self.assertEqual(len(self.log.events), 2)
        self.app.select_mode(POMODORO)
        self.app.toggle()
        self.clock.now += 90
        self.app.next_step()
        self.assertEqual(self.log.events[-2:], [("Pomodoro", "Timer task"), ("Stopped", "1 min – Timer task")])

    def test_entry_sanitises_and_limits_pasted_text(self):
        self.app.task_focus_in()
        self.app.task_var.set("Two words ")
        self.assertEqual(self.app.task_var.get(), "Two words ")
        self.app.task_var.set("Two words together")
        self.assertEqual(self.app._task_text(), "Two words together")
        self.app.task_var.set("a\n" + "b" * 500)
        self.assertEqual(self.app._task_text(), "a " + "b" * 198)
        self.app.note_var.set("x | y\u202ez")
        self.assertEqual(self.app.note_var.get(), "x / yz")

    def test_task_ui_is_hidden_by_default_and_shown_when_enabled(self):
        self.app.settings.work_log = False
        self.app._set_task_layout()
        self.root.update_idletasks()
        self.assertEqual(self.app.canvas.itemcget(self.app.task_window, "state"), "hidden")
        self.assertEqual(self.app.canvas.itemcget(self.app.complete_window, "state"), "hidden")
        self.assertEqual(int(self.app.canvas.cget("height")), self.app.px(520))

        self.app.settings.work_log = True
        self.app._set_task_layout()
        self.root.update_idletasks()
        self.assertEqual(self.app.canvas.itemcget(self.app.task_window, "state"), "normal")
        self.assertEqual(self.app.canvas.itemcget(self.app.complete_window, "state"), "normal")
        self.assertGreater(int(self.app.canvas.cget("height")), self.app.px(520))
        self.assertEqual(self.app.task_var.get(), "What are you working on? (optional)")
        self.assertEqual(
            self.app.canvas.itemcget(self.app.notice_text, "text"),
            "Don't enter personal data – the log is stored unencrypted in Documents\\FocusTimer.",
        )

    def test_interruption_panel_shows_its_label_notice_and_state_changes(self):
        self.enter_task("Task")
        self.app.toggle()
        self.clock.now += 10
        self.app.toggle()
        self.root.update_idletasks()
        self.assertTrue(self.app.interruption_panel_visible)
        self.assertEqual(self.app.canvas.itemcget(self.app.interruption_window, "state"), "normal")
        self.assertEqual(self.app.canvas.itemcget("controls", "state"), "hidden")
        labels = [widget.cget("text") for widget in self.app.interruption_panel.winfo_children()
                  if isinstance(widget, tk.Label)]
        self.assertIn("Where were you? (optional)", labels)
        self.assertIn("Don't enter personal data – the log is stored unencrypted in Documents\\FocusTimer.", labels)

        self.app.cancel_interruption_panel()
        self.assertFalse(self.app.interruption_panel_visible)
        self.assertEqual(self.app.canvas.itemcget(self.app.interruption_window, "state"), "hidden")
        self.assertEqual(self.app.canvas.itemcget("controls", "state"), "normal")


if __name__ == "__main__":
    unittest.main()
