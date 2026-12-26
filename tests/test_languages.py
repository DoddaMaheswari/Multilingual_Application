import unittest
from unittest.mock import patch

import app


class UnusualLanguageTests(unittest.TestCase):
    def test_cantonese_name_outside_dropdown(self):
        self.assertNotIn('yue', app.LANGUAGES)
        self.assertEqual(app.source_language_name('yue'), 'Cantonese')

    @patch('app.translate_with_mymemory', return_value='translated')
    @patch('app.GoogleTranslator', side_effect=ValueError('Unsupported source'))
    def test_unusual_source_uses_fallback(self, _google, fallback):
        self.assertEqual(app.translate_text('original', 'en', 'yue'), 'translated')
        fallback.assert_called_once_with('original', 'yue', 'en')

    def test_unknown_code_is_identified(self):
        self.assertEqual(app.source_language_name('xyz'), 'Unknown language (xyz)')


if __name__ == '__main__':
    unittest.main()
