import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "calc-touchstone-import" / "pythonpath"))

from string import Formatter

from touchstone_i18n import MESSAGES, translate
from touchstone_parser import TouchstoneParseError, parse_touchstone_text


def placeholders(text):
    return sorted(field for _, field, _, _ in Formatter().parse(text) if field)


class TranslationTests(unittest.TestCase):
    def test_every_language_has_the_same_keys_and_placeholders(self):
        english = MESSAGES["en"]
        for language, texts in MESSAGES.items():
            self.assertEqual(texts.keys(), english.keys(), language)
            for key, text in texts.items():
                self.assertEqual(placeholders(text), placeholders(english[key]), (language, key))

    def test_locale_selects_language_and_falls_back_to_english(self):
        self.assertEqual(translate("tr-TR", "cancel"), "İptal")
        self.assertEqual(translate("de", "cancel"), "Cancel")

    def test_parse_error_can_be_translated(self):
        with self.assertRaises(TouchstoneParseError) as caught:
            parse_touchstone_text("1000 -1\n2000 nope\n")
        error = caught.exception
        self.assertEqual(
            translate("tr", error.key, **error.values),
            "2. satırda sayısal olmayan bir değer var.",
        )


class ParserTests(unittest.TestCase):
    def test_parse_sample_comments_and_data(self):
        text = """!Instrument
# Hz S dB R 50
500000000 -0.10939854 -172.09897
"""
        parsed = parse_touchstone_text(text)
        self.assertEqual(parsed["comments"], ["!Instrument", "# Hz S dB R 50"])
        self.assertEqual(parsed["header"], "Hz S dB R 50")
        self.assertEqual(parsed["columns"], 3)
        self.assertEqual(parsed["rows"], [[500000000.0, -0.10939854, -172.09897]])

    def test_custom_delimiter(self):
        parsed = parse_touchstone_text("1000,2,30\n2000,3,40\n", delimiter=",")
        self.assertEqual(parsed["rows"], [[1000.0, 2.0, 30.0], [2000.0, 3.0, 40.0]])

    def test_invalid_row(self):
        with self.assertRaises(TouchstoneParseError):
            parse_touchstone_text("1000 -1\n2000 nope\n")


if __name__ == "__main__":
    unittest.main()
