"""Check the logical-order PoC after running probe.py. Include tests on PYTHONPATH."""
import json
import sys
from probe import FONTS, LINES, SIZE, Path, fitz, os
from PIL import Image, ImageDraw, ImageFont
from indic_visual import mismatch


def verify(folder):
    data = json.loads((folder/'extraction.json').read_text())['logical']
    expected = '\n'.join(LINES) + '\n'
    if data['readers']['MuPDF'] != [expected] * len(FONTS):
        raise AssertionError('MuPDF exact extraction failed')
    if data['search'] != [[True]*len(LINES)] * len(FONTS):
        raise AssertionError('MuPDF search failed')
    pages = data['readers']['layout-default']
    wrapped = ['\u202b' + s + '\u202c' for s in LINES]
    if len(pages) != len(FONTS) or any(
            [s for s in page.split('\n') if s] not in (wrapped, LINES) for page in pages):
        raise AssertionError('Default Poppler content changed beyond known wrappers')
    with fitz.open(folder/'logical.pdf') as doc:
        for page, family in zip(doc, FONTS):
            path = Path(os.environ['INDIC_FONT_DIR']) / (family+'-Regular.ttf')
            font = ImageFont.truetype(str(path), SIZE*4, layout_engine=ImageFont.Layout.RAQM)
            errors = []
            for i, line in enumerate(LINES):
                y = 60 + 56*i
                clip = fitz.Rect(0, y-34, 560, y+19)
                pix = page.get_pixmap(matrix=fitz.Matrix(4,4), colorspace=fitz.csGRAY, clip=clip)
                actual = Image.frombytes('L', (pix.width, pix.height), pix.samples)
                ref = Image.new('L', actual.size, 255)
                ImageDraw.Draw(ref).text((502*4, 34*4), line, anchor='rs', fill=0,
                                         font=font, direction='rtl', language='ar')
                errors.append(mismatch(actual, ref))
            print(family, 'maximum unmatched ink fraction', max(errors))
            if max(errors) > .01:
                raise AssertionError(errors)


if __name__ == '__main__':
    verify(Path(sys.argv[1]))
