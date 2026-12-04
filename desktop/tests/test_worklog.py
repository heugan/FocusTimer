import unittest
from datetime import datetime

from focustimer.domain.worklog import format_line, minutes_text


class WorkLogFormatTests(unittest.TestCase):
    def test_formats_events_with_and_without_text(self):
        when = datetime(2026, 3, 1, 8, 5)
        self.assertEqual(format_line(when, "Resume"), "2026-03-01 08:05 [Resume]")
        self.assertEqual(format_line(when, "Done", "25 min – Task"), "2026-03-01 08:05 [Done] 25 min – Task")

    def test_text_is_cleaned_to_one_safe_line(self):
        when = datetime(2026, 2, 28, 23, 59)
        self.assertEqual(format_line(when, "Pomodoro", "Review\nnotes | now"),
                         "2026-02-28 23:59 [Pomodoro] Review notes / now")
        self.assertEqual(format_line(when, "Pause", "   "), "2026-02-28 23:59 [Pause]")

    def test_minutes_text_with_and_without_task(self):
        self.assertEqual(minutes_text(25, "Task"), "25 min – Task")
        self.assertEqual(minutes_text(0, ""), "0 min")


if __name__ == "__main__":
    unittest.main()
