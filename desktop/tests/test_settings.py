import unittest

from focustimer.domain.session import LONG, POMODORO, SHORT
from focustimer.domain.settings import SOUND_LABELS, SOUND_NAMES, Settings


class SettingsTests(unittest.TestCase):
    """The per-field fallback is also covered by contract/tables/settings.json."""

    def test_from_dict_keeps_valid_values_and_replaces_invalid_ones(self):
        loaded = Settings.from_dict({"pomodoro_min": 50, "long_break_min": "x", "sound": "alarm", "unknown": 1})
        self.assertEqual(loaded, Settings(pomodoro_min=50, sound="alarm"))

    def test_from_dict_of_something_else_than_an_object_gives_defaults(self):
        for data in ([1, 2], "text", 3, None):
            with self.subTest(data=data):
                self.assertEqual(Settings.from_dict(data), Settings())

    def test_to_dict_round_trips(self):
        settings = Settings(pomodoro_min=40, sound="digital", work_log=True)
        self.assertEqual(Settings.from_dict(settings.to_dict()), settings)

    def test_minutes_for_each_mode(self):
        settings = Settings(pomodoro_min=30, short_break_min=4, long_break_min=20)
        self.assertEqual([settings.minutes_for(m) for m in (POMODORO, SHORT, LONG)], [30, 4, 20])

    def test_sound_catalogue(self):
        self.assertEqual(SOUND_NAMES, ("chime", "alarm", "digital"))
        self.assertEqual(SOUND_LABELS["digital"], "Digital beep")
        self.assertIn(Settings().sound, SOUND_NAMES)


if __name__ == "__main__":
    unittest.main()
