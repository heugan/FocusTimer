import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from focustimer.infrastructure.worklog_file import WorkLog


class WorkLogTests(unittest.TestCase):
    def test_uses_event_month_and_one_safe_line(self):
        when = datetime(2026, 2, 28, 23, 59)
        with tempfile.TemporaryDirectory() as d:
            log = WorkLog(Path(d), clock=lambda: when)
            self.assertTrue(log.write("Pomodoro", "Review\nnotes | now"))
            self.assertEqual(
                (Path(d) / "worklog-2026-02.txt").read_text(encoding="utf-8"),
                "2026-02-28 23:59 [Pomodoro] Review notes / now\n",
            )

    def test_formats_events_with_and_without_text(self):
        when = datetime(2026, 3, 1, 8, 5)
        self.assertEqual(WorkLog.format_line("Resume", when=when), "2026-03-01 08:05 [Resume]")
        self.assertEqual(
            WorkLog.format_line("Done", "25 min – Task", when),
            "2026-03-01 08:05 [Done] 25 min – Task",
        )

    def test_write_error_is_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            blocked = Path(d) / "not-a-folder"
            blocked.write_text("file", encoding="utf-8")
            self.assertFalse(WorkLog(blocked).write("Pause", "note"))

    def test_appends_events_to_the_month_of_each_timestamp(self):
        with tempfile.TemporaryDirectory() as d:
            log = WorkLog(Path(d), clock=lambda: datetime(2026, 1, 31, 23, 59))
            log.write("Pause", "=not a spreadsheet formula")
            log.clock = lambda: datetime(2026, 2, 1, 0, 1)
            log.write("Resume")
            self.assertEqual(
                (Path(d) / "worklog-2026-01.txt").read_text(encoding="utf-8"),
                "2026-01-31 23:59 [Pause] =not a spreadsheet formula\n",
            )
            self.assertEqual(
                (Path(d) / "worklog-2026-02.txt").read_text(encoding="utf-8"),
                "2026-02-01 00:01 [Resume]\n",
            )


if __name__ == "__main__":
    unittest.main()
