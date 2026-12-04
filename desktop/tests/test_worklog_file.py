import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from focustimer.domain.worklog import format_line
from focustimer.infrastructure.worklog_file import WorkLogFile


class WorkLogFileTests(unittest.TestCase):
    def test_uses_event_month_and_one_safe_line(self):
        when = datetime(2026, 2, 28, 23, 59)
        with tempfile.TemporaryDirectory() as d:
            log = WorkLogFile(Path(d))
            self.assertTrue(log.write(when, format_line(when, "Pomodoro", "Review\nnotes | now")))
            self.assertEqual(
                (Path(d) / "worklog-2026-02.txt").read_text(encoding="utf-8"),
                "2026-02-28 23:59 [Pomodoro] Review notes / now\n",
            )

    def test_write_error_is_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            blocked = Path(d) / "not-a-folder"
            blocked.write_text("file", encoding="utf-8")
            when = datetime(2026, 2, 1)
            self.assertFalse(WorkLogFile(blocked).write(when, format_line(when, "Pause", "note")))

    def test_appends_events_to_the_month_of_each_timestamp(self):
        with tempfile.TemporaryDirectory() as d:
            log = WorkLogFile(Path(d))
            first, second = datetime(2026, 1, 31, 23, 59), datetime(2026, 2, 1, 0, 1)
            log.write(first, format_line(first, "Pause", "=not a spreadsheet formula"))
            log.write(second, format_line(second, "Resume"))
            log.write(second, format_line(second, "Pause"))
            self.assertEqual(
                (Path(d) / "worklog-2026-01.txt").read_text(encoding="utf-8"),
                "2026-01-31 23:59 [Pause] =not a spreadsheet formula\n",
            )
            self.assertEqual(
                (Path(d) / "worklog-2026-02.txt").read_bytes(),
                b"2026-02-01 00:01 [Resume]\n2026-02-01 00:01 [Pause]\n",
            )


if __name__ == "__main__":
    unittest.main()
