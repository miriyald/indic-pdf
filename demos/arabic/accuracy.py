"""Generate two fixtures and test native Arabic text extraction and search."""
import json
import os
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree

import fitz
import pypdfium2 as pdfium
from PIL import ImageFont
from probe import FONTS, LINES, SIZE, analyze
from verify import check_ink

PHRASES = [
    'اللغة العربية لغة جميلة',
    'صباح الخير يا صديقي',
    'قرأ الطالب كتاب العلوم في المكتبة',
    'السَّلَامُ عَلَيْكُمْ وَرَحْمَةُ اللهِ',
    'تحافظ الكتابة على ذاكرة الشعوب',
    'تشرق الشمس من الشرق',
    'مكتبة المدرسة مليئة بالكتب',
    'تعلم القراءة والكتابة باللغة العربية',
    'كتب الكاتب كتابا عن الكتابة',
    'نور على نور',
    'لا لا نعم لا',
    'شَّ شَّ',
    'ب\u200cت ب\u200dت',
    'الماء أساس الحياة',
]


def check_search(path, lines):
    counts = dict(phrases=0, words=0, pdfium_highlight_misses=[])
    with fitz.open(path) as mu, pdfium.PdfDocument(str(path)) as pdf:
        for n, family in enumerate(FONTS):
            font = ImageFont.truetype(
                str(Path(os.environ['INDIC_FONT_DIR']) / (family+'-Regular.ttf')),
                SIZE*4, layout_engine=ImageFont.Layout.RAQM)
            page = mu[n]
            text = pdf[n].get_textpage()
            offset = 0
            for i, line in enumerate(lines):
                y = 60 + i*56
                hits = page.search_for(line)
                if not any(r.width > 0 and r.y0 < y < r.y1 for r in hits):
                    raise AssertionError(('MuPDF phrase', family, line))
                if text.search(line, index=offset).get_next() != (offset, len(line)):
                    raise AssertionError(('PDFium phrase', family, line))
                counts['phrases'] += 1
                right = 502
                for word in line.split(' '):
                    left = right - font.getlength(word, direction='rtl', language='ar')/4
                    rects = page.search_for(word)
                    if not any(abs(r.x0-left) < 1 and abs(r.x1-right) < 1
                               and r.width > 0 and r.y0 < y < r.y1 for r in rects):
                        raise AssertionError(('MuPDF highlight', family, word, left, right, rects))
                    search = text.search(word, index=offset)
                    hit = search.get_next()
                    if hit != (offset, len(word)):
                        raise AssertionError(('PDFium word', family, word, offset, hit))
                    boxes = [text.get_rect(j) for j in range(text.count_rects(*hit))]
                    if not any(left-1 <= (x0+x1)/2 <= right+1 and x1 > x0 and abs((bottom+top)/2 - (852-y)) < 28
                               for x0, bottom, x1, top in boxes):
                        counts['pdfium_highlight_misses'].append([family, line, word])
                    counts['words'] += 1
                    right = left - font.getlength(' ')/4
                    offset += len(word)+1
                offset += 1  # PDFium uses CRLF after each line.
    return counts


def run(folder, lines):
    folder.mkdir(parents=True, exist_ok=True)
    data = analyze(folder, 'words', lines)
    path = folder/'words.pdf'
    (folder/'source.txt').write_text('\n'.join(lines)+'\n', encoding='utf8')
    xml = subprocess.check_output(['pdftotext', '-bbox', str(path), '-'])
    pages = ElementTree.fromstring(xml).findall('.//{*}page')
    data['readers']['Poppler-bbox'] = [
        '\n'.join(word.text for word in p.findall('.//{*}word')) for p in pages]
    (folder/'extractions.json').write_text(json.dumps(data, indent=2), encoding='utf8')
    scores = {}
    for reader, pages in data['readers'].items():
        scores[reader] = sum(a == b for page in pages for a, b in zip(page.splitlines(), lines))
        if reader not in ('layout-default', 'raw'):
            if [s.splitlines() for s in pages] != [lines]*len(FONTS):
                raise AssertionError(reader)
    results = dict(exact_lines=scores, search=check_search(path, lines))
    check_ink(path, lines)
    (folder/'checks.json').write_text(json.dumps(results, indent=2))
    print(results)
    return (not results['search']['pdfium_highlight_misses']
            and all(value == len(lines)*len(FONTS) for value in scores.values()))


if __name__ == '__main__':
    root = Path(sys.argv[1])
    passed = [run(root/'short', LINES), run(root/'phrases', PHRASES)]
    if not all(passed):
        print('Incomplete: see checks.json for native reader failures')
        if '--strict' in sys.argv[2:]:
            sys.exit(1)
