import tempfile
import unittest
from pathlib import Path

from focustimer.domain.settings import Settings


class SettingsTests(unittest.TestCase):
    def test_roundtrip_and_corrupt_fallback(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "sub" / "settings.json"
            self.assertEqual(Settings.load(path), Settings())  # missing
            Settings(pomodoro_min=50, short_break_min=10).save(path)
            self.assertEqual(Settings.load(path).pomodoro_min, 50)
            path.write_text("{not json", encoding="utf-8")
            self.assertEqual(Settings.load(path), Settings())
            path.write_text('{"pomodoro_min": -3, "long_break_min": "x"}', encoding="utf-8")
            self.assertEqual(Settings.load(path), Settings())
            Settings(sound="alarm", sound_seconds=10, volume=80).save(path)
            loaded = Settings.load(path)
            self.assertEqual((loaded.sound, loaded.sound_seconds, loaded.volume), ("alarm", 10, 80))
            path.write_text('{"pomodoro_min": 30}', encoding="utf-8")  # older file without new keys
            self.assertEqual(Settings.load(path), Settings(pomodoro_min=30))
            path.write_text('{"sound": "trumpet", "sound_seconds": true}', encoding="utf-8")
            self.assertEqual(Settings.load(path), Settings())

    def test_work_log_is_off_by_default_and_loads_from_old_settings(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "settings.json"
            path.write_text('{"pomodoro_min": 30}', encoding="utf-8")
            self.assertFalse(Settings.load(path).work_log)
            Settings(work_log=True).save(path)
            self.assertTrue(Settings.load(path).work_log)
            path.write_text('{"work_log": 1}', encoding="utf-8")
            self.assertFalse(Settings.load(path).work_log)


if __name__ == "__main__":
    unittest.main()
