import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from focustimer.infrastructure import paths
from focustimer.infrastructure.folder import ExplorerFolderOpener


class PathTests(unittest.TestCase):
    def test_settings_live_in_appdata_pomodoro(self):
        with mock.patch.dict(os.environ, {"APPDATA": str(Path("C:/Users/x/AppData/Roaming"))}):
            self.assertEqual(paths.settings_path(), Path("C:/Users/x/AppData/Roaming") / "Pomodoro" / "settings.json")

    def test_settings_fall_back_to_the_home_folder_without_appdata(self):
        with mock.patch.dict(os.environ, {"APPDATA": ""}):
            self.assertEqual(paths.settings_path(), Path.home() / "Pomodoro" / "settings.json")

    def test_work_log_lives_in_documents_focustimer(self):
        self.assertEqual(paths.work_log_folder(), paths.documents_path() / "FocusTimer")

    def test_sounds_are_cached_in_temp_pomodoro(self):
        self.assertEqual(paths.sound_cache_folder(), Path(tempfile.gettempdir()) / "Pomodoro")


class ExplorerFolderOpenerTests(unittest.TestCase):
    def test_creates_the_folder_and_opens_it_when_available(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d) / "FocusTimer"
            opener = ExplorerFolderOpener(folder)
            with mock.patch.object(os, "startfile", create=True) as startfile:
                opener.available = True
                opener.open()
            self.assertTrue(folder.is_dir())
            startfile.assert_called_once_with(folder)

    def test_reports_whether_it_can_open_a_folder(self):
        self.assertEqual(ExplorerFolderOpener(Path(".")).available, hasattr(os, "startfile"))

    def test_error_is_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            blocked = Path(d) / "not-a-folder"
            blocked.write_text("file", encoding="utf-8")
            ExplorerFolderOpener(blocked / "FocusTimer").open()


if __name__ == "__main__":
    unittest.main()
