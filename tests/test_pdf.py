"""The PDF report: real PDF, every language, nothing external needed."""

from __future__ import annotations

import re
import unittest

from wapc import engine, i18n, model, pdf


class PdfTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = engine.check(model.load("samples/nile-home-bot.json"))

    def test_output_is_a_pdf_with_pages(self):
        data = pdf.render_report(self.result, "en")
        self.assertTrue(data.startswith(b"%PDF-1.4"))
        self.assertTrue(data.rstrip().endswith(b"%%EOF"))
        pages = re.search(rb"/Type /Pages /Count (\d+)", data)
        self.assertIsNotNone(pages)
        self.assertGreater(int(pages.group(1)), 1)

    def test_every_language_renders(self):
        for lang in i18n.LANGS:
            data = pdf.render_report(self.result, lang)
            self.assertGreater(len(data), 20000, lang)

    def test_font_is_embedded(self):
        data = pdf.render_report(self.result, "en")
        self.assertIn(b"/FontFile2", data)
        self.assertIn(b"/ToUnicode", data)

    def test_arabic_shaping_joins_letters(self):
        # "مطلوبة" ends in a joined final form, not isolated letters
        shaped = pdf.shape("مطلوبة")
        self.assertEqual(len(shaped), 6)
        self.assertTrue(all(0xFE70 <= ord(char) <= 0xFEFF for char in shaped))
        # lam + alef becomes a single ligature
        self.assertEqual(len(pdf.shape("لا")), 1)

    def test_right_to_left_line_is_reversed(self):
        self.assertEqual(pdf.visual("مرحبا", True).split()[0][0], "\uFE8E")  # final alef first

    def test_latin_line_is_untouched(self):
        self.assertEqual(pdf.visual("Order 1042 is ready", False), "Order 1042 is ready")

    def test_empty_text_is_safe(self):
        self.assertEqual(pdf.visual("", False), "")
        self.assertEqual(pdf.shape(""), "")

    def test_widths_come_from_the_font(self):
        font = pdf.TrueType()
        self.assertGreater(font.text_width("Hello", 10), 10)
        self.assertLess(font.text_width("Hello", 10), 40)


if __name__ == "__main__":
    unittest.main()
