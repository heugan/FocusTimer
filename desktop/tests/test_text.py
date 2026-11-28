import unittest

from focustimer.domain.text import clean_text, clean_typing


class CleanTextTests(unittest.TestCase):
    def test_sanitises_free_text(self):
        cases = [
            ("a\nb", "a b"),
            ("a\r\nb", "a b"),
            ("a\tb", "a b"),
            ("a\x00b", "ab"),
            ("abc\u202edef", "abcdef"),
            ("a\u200bb", "ab"),
            ("a\u2066b", "ab"),
            ("a\ue000b", "ab"),
            ("x | y", "x / y"),
            ("  many   spaces  ", "many spaces"),
            ("Granska åäö ✅", "Granska åäö ✅"),
            ("e\u0301", "é"),
            ("", ""),
            ("   ", ""),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                self.assertEqual(clean_text(source), expected)

    def test_limits_text_without_a_trailing_space(self):
        self.assertEqual(clean_text("a" * 500), "a" * 200)
        self.assertEqual(clean_text("a" * 199 + " word"), "a" * 199)
        self.assertEqual(clean_text("abcdef", limit=5), "abcde")


    def test_clean_typing_keeps_one_pending_space(self):
        self.assertEqual(clean_typing("Two words "), "Two words ")
        self.assertEqual(clean_typing("Two  "), "Two ")
        self.assertEqual(clean_typing("   "), "")
        self.assertEqual(clean_typing("a" * 200 + " "), "a" * 200)


if __name__ == "__main__":
    unittest.main()
