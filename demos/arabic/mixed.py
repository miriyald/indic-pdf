"""RTL paragraph direction, explicit bidi levels and one font per short line."""
import ctypes as ct
from ctypes.util import find_library
from pathlib import Path
import os
import sys
from reportlab.pdfbase.arabic_poc import _prepare, drawArabicWords
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen.canvas import Canvas
import uharfbuzz as hb

LINES = ['مرحبا PDF', 'رقم 1234', 'سعر ١٢٣٫٤٥', 'الإصدار (PDF 2.0)',
         'كتاب ReportLab 2026 جديد', 'تجربة A-17 في 2026',
         'שלום PDF', 'גרסה (PDF 2.0)', 'מספר 1234', 'كتاب שלום PDF']


def layout(line):
    # Ask FriBidi for levels and positions only. HarfBuzz handles shaping
    # and mirroring from logical substrings, not presentation forms.
    lib = ct.CDLL(find_library('fribidi'))
    n = len(line)
    chars = (ct.c_uint32*n)(*map(ord, line))
    order = (ct.c_int*n)()
    levels = (ct.c_uint8*n)()
    lib.fribidi_get_bidi_type.restype = ct.c_uint32
    base = ct.c_uint32(lib.fribidi_get_bidi_type(ord('א')))
    if not lib.fribidi_log2vis(chars, n, ct.byref(base), None, order, None, levels):
        raise ValueError('FriBidi failed')
    return order, levels


def separators(line):
    _, levels = layout(line)
    return [i for i, ch in enumerate(line) if ch == ' ' and levels[i] == 1]


def runs(line):
    order, levels = layout(line)
    n = len(line)
    boundaries = [0]
    for i in range(1, n):
        if levels[i] != levels[i-1] or (line[i] != ' ' and line[i-1] == ' '):
            boundaries.append(i)
    boundaries.append(n)
    segments = [(min(order[i:j]), levels[i], line[i:j])
                for i,j in zip(boundaries, boundaries[1:])]
    return sorted(segments)


def compound(shaper, allocate, line):
    parts = []
    for _, level, source in runs(line):
        buf = hb.Buffer()
        buf.add_str(source)
        buf.direction = 'rtl' if level % 2 else 'ltr'
        buf.guess_segment_properties()
        hb.shape(shaper, buf)
        for glyph, pos in zip(buf.glyph_infos, buf.glyph_positions):
            if not glyph.codepoint:
                raise ValueError('Missing glyph for '+source)
            parts.append((glyph.codepoint,pos.x_offset,pos.y_offset,pos.x_advance))
    width = sum(g[3] for g in parts)
    if width >= 30000:
        raise ValueError('Line too wide')
    return allocate(line, parts, width)


def encode(shaper, allocate, line):
    # Preserve embedded LTR phrases as units. Including a level-one space
    # in the preceding mapping avoids spurious MuPDF line breaks.
    groups = []
    start = 0
    for i in separators(line):
        groups.append(line[start:i+1])
        start = i + 1
    if start < len(line):
        groups.append(line[start:])
    return ''.join(compound(shaper, allocate, part) for part in groups)


if __name__ == '__main__':
    root = Path(sys.argv[1])/'Mixed'
    root.mkdir(parents=True, exist_ok=True)
    path = os.getenv('MIXED_TTF','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
    font, codes = _prepare(None,'MixedRTL',path,LINES,encode_run=encode)
    pdfmetrics.registerFont(font)
    doc = Canvas(str(root/'words.pdf'),pagesize=(560,860))
    doc.setTitle('Mixed RTL lines')
    for i,code in enumerate(codes):
        drawArabicWords(doc,font,code,500,780-i*80,24)
    doc.save()
    (root/'source.txt').write_text('\n'.join(LINES)+'\n',encoding='utf8')

    import json
    import fitz
    import pypdfium2 as pdfium
    from pypdf import PdfReader
    from PIL import Image, ImageDraw, ImageFont
    from indic_visual import mismatch

    pdf = root/'words.pdf'
    reference = ImageFont.truetype(path,96,layout_engine=ImageFont.Layout.RAQM)
    with fitz.open(pdf) as mu, pdfium.PdfDocument(str(pdf)) as engine:
        page = mu[0]
        text = engine[0].get_textpage()
        rendered = []
        for i,line in enumerate(LINES):
            y = 80+i*80
            pix = page.get_pixmap(matrix=fitz.Matrix(4,4),colorspace=fitz.csGRAY,
                                  clip=fitz.Rect(100,y-50,550,y+30))
            ref = Image.new('L',(pix.width,pix.height),255)
            ImageDraw.Draw(ref).text((1600,200),line,font=reference,anchor='rs',
                                     direction='rtl',fill=0)
            rendered.append(mismatch(Image.frombytes('L',ref.size,pix.samples),ref))
        result = dict(ink=rendered, MuPDF=page.get_text().splitlines(),
                      PDFium=text.get_text_range().splitlines(),
                      pypdf=PdfReader(pdf).pages[0].extract_text().splitlines(),
                      mupdf_find=[bool(page.search_for(s)) for s in LINES],
                      pdfium_find=[text.search(s).get_next() is not None for s in LINES])
    (root/'mixed.json').write_text(json.dumps(result,indent=2))
    print('Mixed exact pages', [k for k in result if result[k] == LINES],
          'ink',max(rendered), 'search',sum(result['mupdf_find']),sum(result['pdfium_find']))

    # Test ordering independently of punctuation, then report exact failures.
    for reader in ('MuPDF', 'pypdf', 'PDFium'):
        lines = result[reader]
        if [s.partition(' ')[0] for s in lines] != [s.partition(' ')[0] for s in LINES]:
            raise AssertionError((reader, 'Unexpected row order or missing text', lines))
        failures = [i for i, pair in enumerate(zip(lines, LINES), 1) if pair[0] != pair[1]]
        if failures:
            print(reader, 'non-exact rows', failures)
            if reader != 'PDFium' or any(
                    lines[i-1] != LINES[i-1].replace('(', ')') for i in failures):
                raise AssertionError((reader, failures))
    if '--strict' in sys.argv and (result['PDFium'] != LINES or
                                   not all(result['pdfium_find'] + result['mupdf_find'])):
        raise SystemExit('Mixed extraction or search failed')
