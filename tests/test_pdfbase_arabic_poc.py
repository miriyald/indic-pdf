"""Tests for the short Arabic line experiment."""
import os
from pathlib import Path
import unittest

from reportlab.pdfbase.arabic_poc import _validate, prepareArabicLines
from reportlab.pdfbase.ttfonts import makeToUnicodeCMap


class ArabicTest(unittest.TestCase):
    def test_cmap_sequences(self):
        # Combining orders are intentionally distinct. No BOM in ToUnicode.
        cmap = makeToUnicodeCMap('Test', [0x644, 'لا', 'شَّ', 'شَّ'])
        self.assertIn('<00> <0644>', cmap)
        self.assertIn('<01> <06440627>', cmap)
        self.assertIn('<02> <0634064E0651>', cmap)
        self.assertIn('<03> <06340651064E>', cmap)

    def test_unsupported_runs(self):
        for word in ['', 'سلام1', 'سلام١', 'سلامa', 'سلام؟', '\u200d']:
            with self.subTest(word=word), self.assertRaises(ValueError):
                _validate(word)

    @unittest.skipUnless(os.getenv('ARABIC_TTF'), 'Set ARABIC_TTF to a static Arabic font')
    def test_repeated_lines(self):
        lines = ['سلام', 'سلام', 'شَّ', 'شَّ', 'لا', 'لَا', 'اللغة العربية']
        font, codes = prepareArabicLines('LineTest', Path(os.environ['ARABIC_TTF']), lines)
        self.assertEqual(codes[0], codes[1])
        self.assertNotEqual(codes[2], codes[3])
        self.assertEqual([font.logical[ord(c)] for c in codes], lines)

    @unittest.skipUnless(os.getenv('ARABIC_TTF'), 'Set ARABIC_TTF to a static Arabic font')
    def test_selective_reuse(self):
        from itertools import product
        from reportlab.pdfbase.arabic_poc import prepareArabicClusters
        path = os.environ['ARABIC_TTF']
        single, _ = prepareArabicClusters('Single', path, ['س'])
        self.assertEqual(single.generatedOutlines, 0)
        self.assertEqual(single.logical, {})
        words = ['سلام', 'لا', 'شَّ', 'شَّ', 'السَّلَامُ', 'عَلَيْكُمْ']
        small, _ = prepareArabicClusters('Words', path, words)
        lines = [' '.join(group) for group in product(words, repeat=4)]
        large, rows = prepareArabicClusters('Phrases', path, lines)
        self.assertEqual(len(small.logical), len(large.logical))
        self.assertEqual(small.generatedOutlines, large.generatedOutlines)
        self.assertLessEqual(large.generatedOutlines - large.generatedCompounds, 1)
        for row, line in zip(rows, lines):
            decoded = ''.join(chr(large.logical.get(ord(c), ord(c))) for c, _, _ in row)
            self.assertEqual(decoded, line)
