"""Set TELUGU_TTF to NotoSansTelugu-Regular.ttf to run integration tests."""
import os
import unittest
from io import BytesIO
from reportlab.pdfbase.telugu import prepareTelugu
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen.canvas import Canvas

FONT = os.getenv('TELUGU_TTF')
LINES = ['క్మ క్మా క్మి క్మీ క్ము క్మూ క్మె క్మే క్మై క్మొ క్మో క్మౌ క్మం క్మః',
         'క్\u200dమ క్\u200cమ కై కె\u0c56', 'తెలుగు శ్రీ క్షి భారతదేశం', 'తెలుగు\u2060భాష']


@unittest.skipUnless(FONT, 'Set TELUGU_TTF and install uharfbuzz and fontTools')
class TeluguTest(unittest.TestCase):
    def test_roundtrip(self):
        import fitz
        font, rows = prepareTelugu('TeluguTest', FONT, LINES)
        pdfmetrics.registerFont(font)
        output = BytesIO()
        canvas = Canvas(output, pagesize=(820, 285))
        canvas.setFont(font.fontName, 20)
        for i, row in enumerate(rows):
            canvas.drawString(30, 230-i*60, row)
        canvas.save()
        with fitz.open(stream=output.getvalue(), filetype='pdf') as pdf:
            self.assertEqual(pdf[0].get_text(), '\n'.join(LINES)+'\n')

    def test_reject_mixed_text(self):
        with self.assertRaises(ValueError):
            prepareTelugu('Mixed', FONT, ['తెలుగు abc'])

    def test_continents(self):
        import fitz
        from pathlib import Path
        from shutil import which
        from subprocess import check_output
        from tempfile import TemporaryDirectory
        from telugu_continents import build

        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'world.pdf'
            expected = build(path, FONT)
            self.assertEqual(len(set(expected)), 210)
            with fitz.open(path) as doc:
                self.assertEqual(len(doc), 210)
                subsets = {f[0] for page in doc for f in page.get_fonts()
                           if f[2] == 'TrueType'}
                self.assertGreater(len(subsets), 1)
                for i, page in enumerate(doc):
                    with self.subTest(page=i+1, reader='MuPDF'):
                        self.assertEqual(page.get_text(), expected[i] + '\n')
            if which('pdftotext'):
                text = check_output(['pdftotext', '-raw', str(path), '-']).decode()
                self.assertEqual(text.split('\f'), [s+'\n' for s in expected] + [''])
