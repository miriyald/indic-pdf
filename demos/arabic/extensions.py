"""Small RTL transfer probes, intentionally separate from the Arabic API."""
import json
import os
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree

import fitz
import pypdfium2 as pdfium
from PIL import Image, ImageDraw, ImageFont
from pypdf import PdfReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.arabic_poc import _prepare, _shape, drawArabicWords
from reportlab.pdfgen.canvas import Canvas
from indic_visual import mismatch

NASKH = 'NotoNaskhArabic'
SAMPLES = [
    ('Urdu', 'Arab', 'ur', ['NotoNastaliqUrdu', NASKH],
     ['اردو زبان', 'پاکستان', 'کتابیں', 'خوش آمدید', 'تعلیم اور تحقیق', 'یہ ایک کتاب ہے']),
    ('Persian', 'Arab', 'fa', ['NotoSansArabic', NASKH],
     ['زبان فارسی', 'کتابخانه', 'می‌روم', 'خانه‌ها', 'پژوهش و آموزش', 'یک کتاب خوب']),
    ('Hebrew', 'Hebr', 'he', ['NotoSansHebrew', 'NotoSerifHebrew'],
     ['שלום', 'שָׁלוֹם', 'עברית', 'ספרים', 'בית הספר', 'שלום עולם']),
]


def run(root, label, script, language, fonts, lines):
    def encode(shaper, allocate, line):
        words = []
        # A lone RTL letter can switch the reader's inferred run direction.
        # Keep it with its neighbour, preserving the intervening space.
        groups = []
        for token in line.split(' '):
            if groups and (len(token) == 1 or len(groups[-1]) == 1):
                groups[-1] += ' ' + token
            else:
                groups.append(token)
        for word in groups:
            parts, width = _shape(shaper, word, script, language)
            words.append(allocate(word, parts, width))
        return ' '.join(words)

    folder = root / label
    folder.mkdir(exist_ok=True, parents=True)
    path = folder / 'words.pdf'
    (folder / 'source.txt').write_text('\n'.join(lines)+'\n', encoding='utf8')
    doc = Canvas(str(path), pagesize=(560, 560))
    doc.setTitle(label)
    paths = [Path(os.environ['INDIC_FONT_DIR']) / (f+'-Regular.ttf') for f in fonts]
    for family, ttf in zip(fonts, paths):
        font, rows = _prepare(None, label+family, ttf, lines, encode_run=encode)
        pdfmetrics.registerFont(font)
        doc.bookmarkPage(family)
        doc.addOutlineEntry(family, family)
        doc.setFillColor('#123546')
        for i, row in enumerate(rows):
            drawArabicWords(doc, font, row, 500, 480-i*80, 24)
        doc.showPage()
    doc.save()
    xml = subprocess.check_output(['pdftotext', '-bbox', str(path), '-'])
    results = {}
    with fitz.open(path) as mu, pdfium.PdfDocument(str(path)) as engine:
        for n, family in enumerate(fonts):
            page = mu[n]
            text = engine[n].get_textpage()
            bbox = ElementTree.fromstring(xml).findall('.//{*}page')[n]
            raw = dict(MuPDF=page.get_text().splitlines(), PDFium=text.get_text_range().splitlines(),
                       pypdf=PdfReader(path).pages[n].extract_text().splitlines(),
                       bbox=[w.text for w in bbox.findall('.//{*}word')])
            reference = ImageFont.truetype(str(paths[n]), 96, layout_engine=ImageFont.Layout.RAQM)
            ink = []
            for i, line in enumerate(lines):
                y = 80 + 80*i
                pix = page.get_pixmap(matrix=fitz.Matrix(4,4), colorspace=fitz.csGRAY,
                                      clip=fitz.Rect(200,y-50,550,y+30))
                ref = Image.new('L', (pix.width, pix.height), 255)
                ImageDraw.Draw(ref).text((1200,200),line,font=reference,fill=0,
                                         anchor='rs',direction='rtl',language=language)
                ink.append(mismatch(Image.frombytes('L',ref.size,pix.samples),ref))
            results[family] = dict(exact={k:v == lines for k,v in raw.items()},
                mupdf_find=sum(any(r.width > 0 and r.y0 < 80+i*80 < r.y1 for r in page.search_for(s))
                               for i,s in enumerate(lines)),
                pdfium_find=sum(text.search(s).get_next() is not None for s in lines),
                ink=ink)
    print(label,results)
    (folder/'results.json').write_text(json.dumps(results,indent=2))


if __name__ == '__main__':
    for case in SAMPLES:
        run(Path(sys.argv[1]), *case)
