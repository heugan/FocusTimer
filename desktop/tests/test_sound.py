import io
import unittest
import wave
from array import array

from focustimer.domain.settings import SOUND_NAMES, Settings
from focustimer.infrastructure.sound import SAMPLE_RATE, make_wav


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


if __name__ == "__main__":
    unittest.main()
