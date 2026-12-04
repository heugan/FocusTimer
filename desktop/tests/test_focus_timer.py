"""The use cases and the logging rules of SPEC-009, without Tk.

contract/ covers the same rules as data; these tests add the parts the contract
leaves out: sound, Attention, the folder opener and saving settings.
"""

import unittest

from focustimer.application.focus_timer import FocusTimer
from focustimer.domain.session import LONG, POMODORO, SHORT
from focustimer.domain.settings import Settings

from .fakes import (FakeClock, FakeFolderOpener, FakeWallClock, MemorySettingsStore, RecordingAttention,
                    RecordingLog, SilentSound)


class FocusTimerTestCase(unittest.TestCase):
    settings = Settings(work_log=True)

    def setUp(self):
        self.clock = FakeClock()
        self.log = RecordingLog()
        self.sound = SilentSound()
        self.attention = RecordingAttention()
        self.opener = FakeFolderOpener()
        self.store = MemorySettingsStore(self.settings)
        self.timer = FocusTimer(self.store, self.log, self.sound, self.attention, self.opener,
                                clock=self.clock, wall_clock=FakeWallClock(self.clock))

    def run_out(self):
        self.clock.now += self.timer.state.remaining
        self.assertTrue(self.timer.tick())


class LoggingRuleTests(FocusTimerTestCase):
    def test_pause_resume_and_stop_log_active_minutes(self):
        t = self.timer
        t.set_task("Write report")
        t.start()
        self.assertEqual(self.log.events, [("Pomodoro", "Write report")])

        self.clock.now += 125
        t.pause()
        self.assertTrue(t.state.asking_note)
        t.save_note("Section 3")
        self.assertEqual(self.log.events[-1], ("Pause", "Section 3"))
        self.assertEqual((t.state.note, t.state.asking_note), ("Section 3", False))

        self.clock.now += 600  # paused time must not be counted
        t.resume()
        self.clock.now += 60
        t.reset()
        self.assertEqual(self.log.events[-2:], [("Resume", ""), ("Stopped", "3 min – Write report")])
        self.assertEqual(t.state.note, "")

    def test_task_switch_complete_and_opt_out(self):
        t = self.timer
        t.set_task("First task")
        t.start()
        t.set_task("Second task")
        self.assertTrue(t.complete_task())
        self.assertEqual(
            self.log.events,
            [("Pomodoro", "First task"), ("Switch", "Second task"), ("Complete", "Second task")],
        )
        self.assertEqual(t.state.task, "")

        t.apply_settings(Settings(work_log=False))
        t.edit_task("Ignored task")
        t.reset()
        t.start()
        self.assertEqual(len(self.log.events), 3)

    def test_done_and_skip_write_the_correct_single_event(self):
        t = self.timer
        t.set_task("Timer task")
        t.start()
        self.run_out()
        self.assertEqual(self.log.events, [("Pomodoro", "Timer task"), ("Done", "25 min – Timer task")])

        t.next()  # move to the short break; a finished pomodoro must not be stopped too
        self.assertEqual(len(self.log.events), 2)
        t.select_mode(POMODORO)
        t.start()
        self.clock.now += 90
        t.skip()
        self.assertEqual(self.log.events[-2:], [("Pomodoro", "Timer task"), ("Stopped", "1 min – Timer task")])

    def test_lines_are_timestamped_with_the_wall_clock(self):
        self.timer.start()
        self.clock.now += 61
        self.timer.pause()
        self.assertEqual(self.log.lines, ["2026-10-02 09:00 [Pomodoro]"])
        self.timer.cancel_note()
        self.assertEqual(self.log.lines[-1], "2026-10-02 09:01 [Pause]")

    def test_reset_with_the_panel_open_logs_the_pause_before_stopped(self):
        t = self.timer
        t.start()
        self.clock.now += 120
        t.pause()
        t.reset()
        self.assertEqual(self.log.events[1:], [("Pause", ""), ("Stopped", "2 min")])
        self.assertFalse(t.state.asking_note)

    def test_breaks_are_not_interrupted_or_logged(self):
        t = self.timer
        t.select_mode(SHORT)
        t.start()
        self.clock.now += 30
        t.pause()
        self.assertFalse(t.state.asking_note)
        t.resume()
        self.run_out()
        t.select_mode(LONG)
        self.assertEqual(self.log.lines, [])

    def test_stopped_uses_the_task_as_typed_even_if_not_committed(self):
        t = self.timer
        t.set_task("First")
        t.start()
        self.clock.now += 60
        t.edit_task("Typed but not committed")
        t.reset()
        self.assertEqual(self.log.events, [("Pomodoro", "First"), ("Stopped", "1 min – Typed but not committed")])

    def test_turning_the_feature_off_closes_the_panel_without_a_line(self):
        t = self.timer
        t.start()
        t.pause()
        t.apply_settings(Settings(work_log=False))
        self.assertFalse(t.state.asking_note)
        self.assertEqual(len(self.log.lines), 1)


class TimerTests(FocusTimerTestCase):
    settings = Settings()

    def test_finish_plays_the_alert_and_brings_the_window_to_front(self):
        t = self.timer
        t.start()
        self.run_out()
        self.assertFalse(t.tick())  # only once
        self.assertEqual(self.sound.played, [("chime", 5, 50)])
        self.assertEqual((self.attention.raised, self.attention.bells), (1, 0))
        self.assertTrue(t.sound_playing)
        self.clock.now += 5
        self.assertFalse(t.sound_playing)

    def test_bell_when_the_sound_cannot_play(self):
        self.sound.available = False
        self.timer.start()
        self.run_out()
        self.assertEqual((self.attention.raised, self.attention.bells), (1, 1))

    def test_next_and_start_stop_a_playing_alert(self):
        t = self.timer
        t.start()
        self.run_out()
        t.next()
        self.assertEqual((self.sound.stopped, t.sound_playing, t.state.running), (1, False, True))
        self.assertEqual(t.state.mode, SHORT)

    def test_stop_sound_does_nothing_when_nothing_plays(self):
        self.timer.stop_sound()
        self.assertEqual(self.sound.stopped, 0)

    def test_new_duration_is_shown_at_once_only_before_the_period_starts(self):
        t = self.timer
        self.assertTrue(t.apply_settings(Settings(pomodoro_min=30)))
        self.assertEqual(t.state.remaining, 30 * 60)
        self.assertFalse(t.apply_settings(Settings(pomodoro_min=30)))
        t.start()
        self.clock.now += 10
        t.pause()
        t.apply_settings(Settings(pomodoro_min=40))
        self.assertEqual(t.state.remaining, 30 * 60 - 10)

    def test_settings_are_a_copy_and_saved_through_the_store(self):
        self.timer.settings.pomodoro_min = 99
        self.assertEqual(self.timer.settings.pomodoro_min, 25)
        self.timer.save_settings()
        self.assertEqual(self.store.saved, [Settings()])

    def test_log_folder_capability(self):
        self.assertTrue(self.timer.can_open_log_folder)
        self.timer.open_log_folder()
        self.assertEqual(self.opener.opened, 1)
        self.opener.available = False
        self.assertFalse(self.timer.can_open_log_folder)
        self.timer.open_log_folder()
        self.assertEqual(self.opener.opened, 1)

    def test_state_fields(self):
        t = self.timer
        t.start()
        self.clock.now += 5 * 60 + 0.5
        state = t.state
        self.assertEqual((state.remaining, state.elapsed_seconds, state.elapsed_minutes), (20 * 60, 300, 5))
        self.assertEqual((state.progress_percent, state.steps, state.step_index), (20, "PSPSPSPL", 0))
        self.assertEqual((state.upcoming_mode, state.paused), (SHORT, False))
        self.assertAlmostEqual(state.progress, (300.5) / 1500)


if __name__ == "__main__":
    unittest.main()
