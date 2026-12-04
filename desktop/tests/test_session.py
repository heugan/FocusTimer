import unittest

from focustimer.domain.session import LONG, POMODORO, SHORT, PomodoroSession, format_time, whole_seconds
from focustimer.domain.settings import Settings

from .fakes import FakeClock


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.session = PomodoroSession(Settings(), clock=self.clock)

    def run_out(self):
        """Start the current period and let it reach zero."""
        self.session.start()
        self.clock.now += self.session.duration()
        self.assertTrue(self.session.tick())

    def test_counts_down_and_finishes_once(self):
        s = self.session
        s.start()
        self.clock.now += 60
        self.assertAlmostEqual(s.remaining, 24 * 60)
        self.assertFalse(s.tick())
        self.clock.now += 24 * 60
        self.assertTrue(s.tick())
        self.assertFalse(s.tick())
        self.assertFalse(s.running)

    def test_pause_preserves_remaining(self):
        s = self.session
        s.start()
        self.clock.now += 100
        s.pause()
        self.clock.now += 500
        self.assertAlmostEqual(s.remaining, 25 * 60 - 100)
        s.start()
        self.clock.now += 50
        self.assertAlmostEqual(s.remaining, 25 * 60 - 150)

    def test_reset(self):
        s = self.session
        s.start()
        self.clock.now += 300
        s.reset()
        self.assertFalse(s.running)
        self.assertEqual(s.remaining, 25 * 60)

    def test_cycle_order_and_step_index(self):
        s = self.session
        order, indices = [s.mode], [s.cycle_steps()[1]]
        for _ in range(8):
            self.run_out()
            self.assertEqual(s.cycle_steps()[1], indices[-1])  # finished: still on same step
            s.advance()
            order.append(s.mode)
            indices.append(s.cycle_steps()[1])
        self.assertEqual(order, [POMODORO, SHORT, POMODORO, SHORT, POMODORO, SHORT, POMODORO, LONG, POMODORO])
        self.assertEqual(indices, [0, 1, 2, 3, 4, 5, 6, 7, 0])
        self.assertEqual(s.finished_pomodoros, 4)
        self.assertEqual(s.cycle_steps()[0], [POMODORO, SHORT] * 3 + [POMODORO, LONG])

    def test_finished_period_waits_for_next(self):
        s = self.session
        self.run_out()
        self.assertTrue(s.finished)
        self.assertEqual((s.mode, s.finished_pomodoros, s.remaining), (POMODORO, 1, 0))
        s.start()  # nothing left to run
        self.assertFalse(s.running)
        s.advance()
        self.assertFalse(s.finished)
        self.assertEqual((s.mode, s.remaining), (SHORT, 5 * 60))

    def test_skipped_pomodoro_not_counted(self):
        s = self.session
        s.advance()
        self.assertEqual(s.mode, SHORT)
        self.assertEqual(s.finished_pomodoros, 0)

    def test_progress(self):
        s = self.session
        s.start()
        self.clock.now += 5 * 60
        self.assertAlmostEqual(s.progress(), 0.2)

    def test_elapsed_minutes_excludes_paused_time(self):
        s = self.session
        s.start()
        self.clock.now += 125
        s.pause()
        self.clock.now += 600
        self.assertEqual(s.elapsed_minutes(), 2)
        s.start()
        self.clock.now += 60
        self.assertEqual(s.elapsed_minutes(), 3)

    def test_started_and_upcoming_mode(self):
        s = self.session
        self.assertFalse(s.started)
        self.assertEqual(s.upcoming_mode(), SHORT)
        s.start()
        self.clock.now += 1
        self.assertTrue(s.started)
        s.reset()
        for _ in range(3):  # pomodoros 1 to 3, each followed by its short break
            self.run_out()
            s.advance()
            self.assertEqual(s.upcoming_mode(), POMODORO)
            self.run_out()
            s.advance()
        self.assertEqual((s.mode, s.finished_pomodoros), (POMODORO, 3))
        self.assertEqual(s.upcoming_mode(), LONG)  # "Next: Long Break" during the 4th pomodoro

    def test_whole_seconds_round_up_as_shown(self):
        self.assertEqual([whole_seconds(x) for x in (0, 0.5, 59.2, 60, 1499.01)], [0, 1, 60, 60, 1500])

    def test_format_time(self):
        self.assertEqual(format_time(1500), "25:00")
        self.assertEqual(format_time(59.2), "01:00")
        self.assertEqual(format_time(0), "00:00")


if __name__ == "__main__":
    unittest.main()
