import tempfile
import unittest
from pathlib import Path

from focustimer.domain.settings import Settings
from focustimer.infrastructure.settings_file import JsonSettingsStore


class JsonSettingsStoreTests(unittest.TestCase):
    def test_roundtrip_and_corrupt_fallback(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "sub" / "settings.json"
            store = JsonSettingsStore(path)
            self.assertEqual(store.load(), Settings())  # missing
            store.save(Settings(pomodoro_min=50, short_break_min=10))
            self.assertEqual(store.load().pomodoro_min, 50)
            path.write_text("{not json", encoding="utf-8")
            self.assertEqual(store.load(), Settings())
            path.write_text('{"pomodoro_min": -3, "long_break_min": "x"}', encoding="utf-8")
            self.assertEqual(store.load(), Settings())
            store.save(Settings(sound="alarm", sound_seconds=10, volume=80))
            loaded = store.load()
            self.assertEqual((loaded.sound, loaded.sound_seconds, loaded.volume), ("alarm", 10, 80))
            path.write_text('{"pomodoro_min": 30}', encoding="utf-8")  # older file without new keys
            self.assertEqual(store.load(), Settings(pomodoro_min=30))
            path.write_text('{"sound": "trumpet", "sound_seconds": true}', encoding="utf-8")
            self.assertEqual(store.load(), Settings())

    def test_work_log_is_off_by_default_and_loads_from_old_settings(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "settings.json"
            store = JsonSettingsStore(path)
            path.write_text('{"pomodoro_min": 30}', encoding="utf-8")
            self.assertFalse(store.load().work_log)
            store.save(Settings(work_log=True))
            self.assertTrue(store.load().work_log)
            path.write_text('{"work_log": 1}', encoding="utf-8")
            self.assertFalse(store.load().work_log)

    def test_file_that_is_not_an_object_or_not_utf8_gives_defaults(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "settings.json"
            store = JsonSettingsStore(path)
            path.write_text("[1, 2]", encoding="utf-8")
            self.assertEqual(store.load(), Settings())
            path.write_bytes(b"\xff\xfe{")
            self.assertEqual(store.load(), Settings())

    def test_save_error_is_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            blocked = Path(d) / "not-a-folder"
            blocked.write_text("file", encoding="utf-8")
            JsonSettingsStore(blocked / "settings.json").save(Settings())

    def test_saved_file_is_indented_json_with_every_field(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "settings.json"
            JsonSettingsStore(path).save(Settings())
            self.assertEqual(path.read_text(encoding="utf-8").splitlines()[:2], ["{", '  "pomodoro_min": 25,'])


if __name__ == "__main__":
    unittest.main()
