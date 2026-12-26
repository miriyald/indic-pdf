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
