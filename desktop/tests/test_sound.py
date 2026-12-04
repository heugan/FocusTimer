import io
import tempfile
import unittest
import wave
from array import array
from pathlib import Path

from focustimer.domain.settings import SOUND_NAMES, Settings
from focustimer.infrastructure import sound
from focustimer.infrastructure.sound import SAMPLE_RATE, SYNTHS, WinsoundOutput, make_wav


class SoundTests(unittest.TestCase):
    def test_every_sound_has_requested_length_and_is_audible(self):
        for name in SOUND_NAMES:
            with self.subTest(name):
                with wave.open(io.BytesIO(make_wav(name, 3))) as w:
                    self.assertEqual(w.getnframes(), 3 * SAMPLE_RATE)
                    self.assertEqual((w.getnchannels(), w.getsampwidth()), (1, 2))
                    frames = w.readframes(w.getnframes())
                self.assertGreater(max(frames[1::2]), 20)  # not silent

    def test_volume_scales_amplitude(self):
        def peak(volume):
            with wave.open(io.BytesIO(make_wav("digital", 1, volume))) as w:
                data = array("h", w.readframes(w.getnframes()))
            return max(abs(x) for x in data)
        self.assertAlmostEqual(peak(50) / peak(100), 0.5, delta=0.01)
        self.assertEqual(Settings().volume, 50)

    def test_every_sound_name_in_the_catalogue_has_a_synth(self):
        self.assertEqual(tuple(SYNTHS), SOUND_NAMES)


class WinsoundOutputTests(unittest.TestCase):
    def test_prepare_writes_each_wav_once_into_its_folder(self):
        with tempfile.TemporaryDirectory() as d:
            output = WinsoundOutput(Path(d))
            path = output.prepare("chime", 1, 50)
            self.assertEqual(path, Path(d) / "chime_1s_50.wav")
            self.assertTrue(path.is_file())
            path.unlink()
            self.assertEqual(output.prepare("chime", 1, 50), path)  # cached, not written again
            self.assertFalse(path.exists())

    def test_reports_whether_it_can_play(self):
        self.assertEqual(WinsoundOutput().available, sound.winsound is not None)


if __name__ == "__main__":
    unittest.main()
