"""Verify search offsets and byte-identical renders for both PDF.js runs."""
import json
import sys
from pathlib import Path

from reportlab.pdfgen.canvas import Canvas


def control(root):
    folder = root/'Control'
    folder.mkdir(exist_ok=True, parents=True)
    c = Canvas(str(folder/'words.pdf'))
    c.drawString(60,740,'Plain text')
    c.addLiteral('/Span << /ActualText <FEFF0633064406270645> >> BDC')
    c.drawString(60,700,'Different text')
    c.addLiteral('EMC')
    c.save()
    (folder/'source.txt').write_text('Plain text\nDifferent text\n',encoding='utf8')


def compare(root):
    total = 0
    for folder in ('short','phrases','Persian','Hebrew','Urdu','Mixed','Control'):
        path = root/folder
        expected = (path/'source.txt').read_text(encoding='utf8').splitlines()
        stock, patched = [json.loads((path/(k+'.json')).read_text())
                          for k in ('pdfjs','patched')]
        if folder == 'Control' and stock != patched:
            raise AssertionError('Changed control PDF')
        count = 1 if folder in ('Mixed','Control') else 2
        if len(patched['pages']) != count or len(patched['find']) != len(expected):
            raise AssertionError(folder)
        for i,page in enumerate(patched['pages'], 1):
            if page['lines'] != expected:
                raise AssertionError((folder,i,page))
            if (path/f'pdfjs-{i}.png').read_bytes() != (path/f'patched-{i}.png').read_bytes():
                raise AssertionError(('Changed rendering', folder,i))
        for query,hit in zip(expected,patched['find']):
            if hit['query'] != query or hit['located'] != [True]*count:
                raise AssertionError((folder,hit))
        if folder != 'Control':
            total += len(expected)*count
    print(total,'exact lines and search locations. Renders and controls unchanged.')


if __name__ == '__main__':
    (control if '--control' in sys.argv else compare)(Path(sys.argv[1]))
