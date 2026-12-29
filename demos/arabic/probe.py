"""Run with the source tree on PYTHONPATH and two TTF files in INDIC_FONT_DIR."""
from hashlib import sha256
import json
import os
import subprocess
from pathlib import Path
import fitz
import pypdfium2 as pdfium
from pypdf import PdfReader
from reportlab.pdfbase import pdfmetrics, ttfonts
from reportlab.pdfbase.arabic_poc import (prepareArabic, drawArabicRight,
                                              prepareArabicLines, drawArabicLine,
                                              prepareArabicClusters, drawArabicClusters,
                                              prepareArabicWords, drawArabicWords)
from reportlab.pdfgen.canvas import Canvas

LINES = ['سلام', 'لا', 'لَا', 'العَرَبِيَّة', 'السَّلَامُ عَلَيْكُمْ',
         'اللغة العربية', 'مُحَمَّد', 'أهلاً وسهلاً', 'مكتبة الكتب',
         'الســلام', 'ب\u200cت', 'ب\u200dت', 'شَّ', 'شَّ']
FONTS = ['NotoSansArabic', 'NotoNaskhArabic']
SIZE = 22


def build(output, mode, lines=LINES):
    doc = Canvas(str(output), pagesize=(560, 852))
    doc.setTitle('Arabic / '+mode)
    for family in FONTS:
        name = mode + family + sha256('\n'.join(lines).encode()).hexdigest()[:12]
        path = Path(os.environ['INDIC_FONT_DIR']) / (family + '-Regular.ttf')
        if mode == 'stock':
            font = ttfonts.TTFont(name, str(path))
            pdfmetrics.registerFont(font)
            rows = [ttfonts.shapeStr(line, name, SIZE, force=True) for line in lines]
        else:
            prepare = {'words': prepareArabicWords, 'line': prepareArabicLines, 'selective': prepareArabicClusters}.get(mode, prepareArabic)
            font, rows = prepare(name, path, lines)
            pdfmetrics.registerFont(font)
        doc.bookmarkPage(name)
        doc.addOutlineEntry(family, name)
        doc.setStrokeColor('#d6e3e4')
        doc.setFillColor('#123546')
        doc.setFont(name, SIZE)
        for i, row in enumerate(rows):
            y = 792 - 56*i
            doc.line(48, y-21, 512, y-21)
            if mode == 'words':
                drawArabicWords(doc, font, row, 502, y, SIZE)
            elif mode == 'selective':
                drawArabicClusters(doc, font, row, 502, y, SIZE)
            elif mode == 'line':
                drawArabicLine(doc, font, row, 502, y, SIZE)
            elif mode in ('logical', 'actualtext'):
                if mode == 'actualtext':
                    actual = lines[i].encode('utf-16-be').hex()
                    doc.addLiteral('/Span << /ActualText <FEFF%s> >> BDC' % actual)
                drawArabicRight(doc, font, row, 502, y, SIZE)
                if mode == 'actualtext':
                    doc.addLiteral('EMC')
            elif mode == 'visual':
                doc.drawRightString(502, y, row[::-1])
            else:
                doc.drawString(502-font.stringWidth(row, SIZE), y, row)
        doc.showPage()
    doc.save()


def analyze(folder, mode, lines=LINES):
    path = folder / (mode+'.pdf')
    build(path, mode, lines)
    with fitz.open(path) as doc:
        readers = {'MuPDF': [page.get_text() for page in doc]}
        hits = [[bool(page.search_for(s)) for s in lines] for page in doc]
    readers['pypdf'] = [page.extract_text() for page in PdfReader(path).pages]
    with pdfium.PdfDocument(str(path)) as doc:
        readers['PDFium'] = [page.get_textpage().get_text_range() for page in doc]
    for option in ['layout-default', 'raw']:
        cmd = ['pdftotext'] + (['-raw'] if option == 'raw' else [])
        readers[option] = subprocess.check_output(cmd+[str(path), '-']).decode().removesuffix('\f').split('\f')
    print(mode, 'MuPDF full-line search', [sum(page) for page in hits])
    for reader, pages in readers.items():
        for family, page in zip(FONTS, pages):
            rows = [s for s in page.splitlines() if s]
            exact = sum(a == b for a,b in zip(rows, lines)) if len(rows) == len(lines) else None
            wrapped = rows == ['\u202b' + s + '\u202c' for s in lines]
            print(mode, reader, family, 'lines', len(rows), 'exact', exact, 'wrapped', wrapped)
    return dict(readers=readers, search=hits)


if __name__ == '__main__':
    import sys
    folder = Path(sys.argv[1])
    folder.mkdir(exist_ok=True, parents=True)
    data = {mode: analyze(folder, mode) for mode in ['stock', 'visual', 'actualtext', 'logical', 'line', 'selective']}
    (folder/'source.txt').write_text('\n'.join(LINES)+'\n', encoding='utf8')
    (folder/'extraction.json').write_text(json.dumps(data, indent=2), encoding='utf8')
