"""Set INDIC_FONT_DIR to a directory containing NotoSans<Script>-Regular.ttf."""
import os
from io import BytesIO
from pathlib import Path
import unittest

from reportlab.pdfbase import indic, pdfmetrics
from reportlab.pdfgen.canvas import Canvas

SAMPLES = [
    (indic.HINDI, 'Devanagari', 'हिन्दी भाषा क्षितिज श्री भारत'),
    (indic.BENGALI, 'Bengali', 'বাংলা ভাষা পৃথিবী শিক্ষা'),
    (indic.PUNJABI, 'Gurmukhi', 'ਪੰਜਾਬੀ ਭਾਸ਼ਾ ਸਿੱਖਿਆ'),
    (indic.GUJARATI, 'Gujarati', 'ગુજરાતી ભાષા શિક્ષણ'),
    (indic.ODIA, 'Oriya', 'ଓଡ଼ିଆ ଭାଷା ଶିକ୍ଷା'),
    (indic.TAMIL, 'Tamil', 'தமிழ் மொழி உலகம் கல்வி'),
    (indic.KANNADA, 'Kannada', 'ಕನ್ನಡ ಭಾಷೆ ಶಿಕ್ಷಣ ಶ್ರೀ'),
    (indic.MALAYALAM, 'Malayalam', 'മലയാളം ഭാഷ വിദ്യാഭ്യാസം'),
    (indic.TELUGU, 'Telugu', 'తెలుగు భాష విద్య శ్రీ క్షేత్రం'),
]


class IndicTest(unittest.TestCase):
    def test_repertoire(self):
        for profile, script, sample in SAMPLES:
            self.assertTrue(all(profile.accepts(c) for c in sample if c != ' '))
            self.assertFalse(profile.accepts('X'))

    @unittest.skipUnless(os.getenv('INDIC_FONT_DIR'), 'Set INDIC_FONT_DIR')
    def test_multiscript_pdf(self):
        import fitz
        buf = BytesIO()
        pdf = Canvas(buf)
        for i, (profile, script, sample) in enumerate(SAMPLES):
            path = Path(os.environ['INDIC_FONT_DIR']) / ('NotoSans%s-Regular.ttf' % script)
            font, rows = profile.prepare('Test' + script, path, [sample])
            pdfmetrics.registerFont(font)
            pdf.setFont(font.fontName, 18)
            pdf.drawString(40, 780 - i * 65, rows[0])
        pdf.save()
        with fitz.open(stream=buf.getvalue(), filetype='pdf') as doc:
            self.assertEqual(doc[0].get_text(), ''.join(s + '\n' for _, _, s in SAMPLES))

    @unittest.skipUnless(os.getenv('INDIC_FONT_DIR'), 'Set INDIC_FONT_DIR')
    def test_extreme_clusters(self):
        import fitz
        import shutil
        import subprocess
        from tempfile import TemporaryDirectory
        from indic_stress import build, corpus

        for _, label, _, rows in corpus():
            self.assertEqual(len(set(' '.join(rows).split())), 108, label)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'clusters.pdf'
            expected = build(path)
            self.assertIn('క్గా క్గ్ఘా క్చ్తి', expected[0])
            self.assertEqual(len(expected), 10)
            with fitz.open(path) as doc:
                self.assertEqual([p.get_text() for p in doc], expected)
            if shutil.which('pdftotext'):
                raw = subprocess.check_output(['pdftotext', '-raw', str(path), '-'])
                self.assertEqual(raw.decode(), '\f'.join(expected) + '\f')
                layout = subprocess.check_output(['pdftotext', str(path), '-']).decode()
                pages = layout.removesuffix('\f').split('\f')
                self.assertEqual([[s for s in p.split('\n') if s] for p in pages],
                                 [p.split('\n')[:-1] for p in expected])
