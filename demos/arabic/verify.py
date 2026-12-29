"""Check the word and line PoCs after running probe.py. Include tests on PYTHONPATH."""
import json
import sys
from probe import FONTS, LINES, SIZE, Path, fitz, os
from PIL import Image, ImageDraw, ImageFont
from indic_visual import mismatch


def verify_line(folder):
    data = json.loads((folder/'extraction.json').read_text())['line']
    if data['search'] != [[True]*len(LINES)] * len(FONTS):
        raise AssertionError('Line-mode MuPDF search failed')
    for reader in ('MuPDF', 'PDFium', 'pypdf'):
        if [s.splitlines() for s in data['readers'][reader]] != [LINES]*len(FONTS):
            raise AssertionError(reader + ' line mismatch')
    # Diagnostic for Poppler 25.03.0 on this file only. Never apply to
    # arbitrary RTL text: the word-based PDF uses the opposite ordering.
    for reader in ('layout-default', 'raw'):
        pages = data['readers'][reader]
        if len(pages) != len(FONTS):
            raise AssertionError(reader + ' page count')
        for page in pages:
            rows = [s for s in page.splitlines() if s]
            if rows == LINES:
                continue
            if not all(s.startswith('\u202b') and s.endswith('\u202c') for s in rows):
                raise AssertionError(reader + ' unexpected bidi controls')
            if [s[1:-1][::-1] for s in rows] != LINES:
                raise AssertionError(reader + ' contains more than a direction change')
            print(reader, 'native extraction differs, reversed payload check passed')
    check_ink(folder/'line.pdf')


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
    check_ink(folder/'logical.pdf')
    verify_line(folder)
    selective = json.loads((folder/'extraction.json').read_text())['selective']
    for reader in ('MuPDF', 'PDFium'):
        if [s.splitlines() for s in selective['readers'][reader]] != [LINES]*len(FONTS):
            raise AssertionError(reader + ' selective mismatch')
    if selective['search'] != [[True]*len(LINES)] * len(FONTS):
        raise AssertionError('Selective MuPDF search failed')
    check_ink(folder/'selective.pdf')


def check_ink(filename, lines=LINES):
    with fitz.open(filename) as doc:
        if len(doc) != len(FONTS):
            raise AssertionError('Unexpected PDF page count')
        for page, family in zip(doc, FONTS):
            path = Path(os.environ['INDIC_FONT_DIR']) / (family+'-Regular.ttf')
            font = ImageFont.truetype(str(path), SIZE*4, layout_engine=ImageFont.Layout.RAQM)
            errors = []
            for i, line in enumerate(lines):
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
