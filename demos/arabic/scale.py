"""Measure generated mappings and embedded ToUnicode size across distinct lines."""
from itertools import product
from io import BytesIO
from pathlib import Path
import os
import re
from pypdf import PdfReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.arabic_poc import prepareArabicClusters, drawArabicClusters
from reportlab.pdfgen.canvas import Canvas
from probe import LINES, FONTS


def measure(family, lines):
    path = Path(os.environ['INDIC_FONT_DIR']) / (family+'-Regular.ttf')
    name = 'Scale%s%d' % (family, len(lines))
    font, rows = prepareArabicClusters(name, path, lines)
    pdfmetrics.registerFont(font)
    stream = BytesIO()
    pdf = Canvas(stream)
    for i, cells in enumerate(rows):
        if i and i % 40 == 0:
            pdf.showPage()
        drawArabicClusters(pdf, font, cells, 540, 800 - (i % 40)*19, 10)
    pdf.save()
    cmaps = {}
    for page in PdfReader(stream).pages:
        for ref in page['/Resources']['/Font'].values():
            subset = ref.get_object()
            if '/ToUnicode' in subset and ref.idnum not in cmaps:
                cmaps[ref.idnum] = subset['/ToUnicode'].get_data()
    entries = sum(int(n) for data in cmaps.values()
                  for n in re.findall(rb'(\d+) beginbfchar', data))
    return dict(aliases=len(font.logical), compounds=font.generatedCompounds,
                empty=font.generatedOutlines-font.generatedCompounds,
                embedded_entries=entries, subsets=len(cmaps))


if __name__ == '__main__':
    combinations = [' '.join(items) for items in product(LINES, repeat=3)]
    assert len(set(combinations)) == len(combinations)
    for family in FONTS:
        small = measure(family, LINES)
        large = measure(family, combinations)
        print(family, len(LINES), small, len(combinations), large, flush=True)
        if not small['embedded_entries'] or small != large:
            raise AssertionError('Unexpected mapping growth')
