"""Run directly to generate a PDF, its Unicode source and a validation report."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen.canvas import Canvas
from brahmic_samples import samples, SAMPLES

WIDTH, HEIGHT = 720, 796
SIZE = 19


def build(output):
    pdf = Canvas(str(output), pagesize=(WIDTH, HEIGHT))
    pdf.setTitle('Brahmic scripts | Unicode round trips')
    pages, checks = [], []
    for i, (profile, label, family, lines) in enumerate(samples()):
        if i % 4 == 0:
            if i:
                pdf.showPage()
            title = 'Brahmic scripts / %02d' % (1+i//4)
            pages.append([title])
            pdf.setFillColor('#133348')
            pdf.rect(0, HEIGHT-88, WIDTH, 88, fill=1, stroke=0)
            pdf.setFillColor('#ffffff')
            pdf.setFont('Helvetica-Bold', 23)
            pdf.drawString(42, HEIGHT-54, title)
        path = Path(os.environ['INDIC_FONT_DIR']) / (family+'-Regular.ttf')
        font, codes = profile.prepare('Brahmic'+label+family, path, lines)
        pdfmetrics.registerFont(font)
        top = 122 + 168*(i % 4)
        caption = label + ' / ' + family
        pdf.setFont('Helvetica-Bold', 13)
        pdf.setFillColor('#007264')
        pdf.drawString(42, HEIGHT-top, caption)
        pages[-1].append(caption)
        pdf.setFillColor('#112b3a')
        pdf.setFont(font.fontName, SIZE)
        for j, code in enumerate(codes):
            y = top+48+j*52
            if font.stringWidth(code, SIZE) > WIDTH-84:
                raise ValueError('Line too wide for '+label)
            pdf.drawString(42, HEIGHT-y, code)
            pages[-1].append(lines[j])
            checks.append((i//4, y, path, profile.language, lines[j]))
        pdf.setStrokeColor('#c8d8db')
        pdf.line(42, HEIGHT-top-139, WIDTH-42, HEIGHT-top-139)
    pdf.save()
    return ['\n'.join(page)+'\n' for page in pages], checks


def verify(output, visual=False):
    import fitz
    pages, checks = build(output)
    output.with_suffix('.txt').write_text('\f'.join(pages), encoding='utf8')
    with fitz.open(output) as doc:
        for reader, actual in [('MuPDF', [page.get_text() for page in doc]),
                                ('Poppler', subprocess.check_output(
                                    ['pdftotext', '-raw', str(output), '-']
                                ).decode().removesuffix('\f').split('\f'))]:
            if actual != pages:
                raise AssertionError((reader, len(actual), [(a,b) for a,b in zip(
                    ''.join(actual).splitlines(), ''.join(pages).splitlines()) if a!=b][:3]))
        # Default Poppler layout analysis inserts blank lines between regions.
        layout = subprocess.check_output(['pdftotext', str(output), '-']).decode()
        for n, page in enumerate(layout.removesuffix('\f').split('\f')):
            if [s for s in page.split('\n') if s] != pages[n].split('\n')[:-1]:
                raise AssertionError(('Poppler layout', n+1))
        if layout.count('\f') != len(pages):
            raise AssertionError('Unexpected page count')
        if visual:
            from PIL import Image, ImageDraw, ImageFont
            from indic_visual import mismatch
            for n, y, path, lang, source in checks:
                clip = fitz.Rect(0, y-30, WIDTH, y+20)
                pix = doc[n].get_pixmap(matrix=fitz.Matrix(4,4), colorspace=fitz.csGRAY,
                                        clip=clip)
                image = Image.frombytes('L', (pix.width, pix.height), pix.samples)
                ref = Image.new('L', image.size, 255)
                font = ImageFont.truetype(str(path), SIZE*4, layout_engine=ImageFont.Layout.RAQM)
                ImageDraw.Draw(ref).text((168,120), source, language=lang, font=font,
                                         anchor='ls', fill=0)
                err = mismatch(image, ref)
                if err > .01:
                    raise AssertionError((lang, path.name, source, err))
    return len(checks)


class BrahmicTest(unittest.TestCase):
    def test_supplementary_mapping(self):
        from reportlab.pdfbase.ttfonts import makeToUnicodeCMap
        cmap = makeToUnicodeCMap("Test", [0x0c15, 0x11013])
        self.assertIn("<00> <0C15>", cmap)
        self.assertIn("<01> <D804DC13>", cmap)

    def test_profiles(self):
        self.assertEqual(len({p.script for p, *_ in SAMPLES}), 18)
        for profile, label, _, lines in samples():
            for line in lines:
                self.assertTrue(all(profile.accepts(c) for c in line if c != ' '), label)

    @unittest.skipUnless(os.getenv('BRAHMIC_FULL') and shutil.which('pdftotext'),
                         'Set BRAHMIC_FULL=1 and INDIC_FONT_DIR with the full font set')
    def test_all_fonts(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(verify(Path(tmp)/'sample.pdf'), 72)


if __name__ == '__main__':
    import sys
    print(verify(Path(sys.argv[1]), visual=True), 'lines verified')
