import unittest
from unittest.mock import Mock
from app import english_captions, EnglishUnavailable


def track(code, generated=False):
    item = Mock(language_code=code, is_generated=generated, translation_languages=[])
    item.fetch.return_value = [Mock(text="Hello")]
    return item


class EnglishTests(unittest.TestCase):
    def test_preference(self):
        manual = track("en-GB")
        auto = track("en", True)
        other = track("de")
        self.assertIs(english_captions([other, auto, manual]), manual.fetch.return_value)
        self.assertIs(english_captions([other, auto]), auto.fetch.return_value)

    def test_translate(self):
        other = track("es", True)
        other.translation_languages = [Mock(language_code="en")]
        translated = track("en")
        other.translate.return_value = translated
        self.assertIs(english_captions([other]), translated.fetch.return_value)
        other.translate.assert_called_once_with("en")
        other.fetch.assert_not_called()

    def test_unavailable(self):
        with self.assertRaises(EnglishUnavailable):
            english_captions([track("fr")])


if __name__ == "__main__":
    unittest.main()
