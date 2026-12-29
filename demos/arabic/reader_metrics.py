"""Check rendered ink and measure the actual PDF streams without modifying them."""
import json
import re
import sys
from pathlib import Path

import fitz
import pypdfium2 as pdfium
from PIL import Image
from indic_visual import mismatch


def measure(folder):
    path = folder/'words.pdf'
    with fitz.open(path) as doc, pdfium.PdfDocument(str(path)) as engine:
        fontfiles = {doc.extract_font(f[0])[0]: len(doc.extract_font(f[0])[3])
                     for page in doc for f in page.get_fonts() if f[2]=='TrueType'}
        content = b''.join(page.read_contents() for page in doc)
        result = dict(file_bytes=path.stat().st_size, decoded_fonts=fontfiles,
                      decoded_content=len(content),
                      position_step_bytes=sum(len(t) for a in re.findall(rb'\[(.*?)\] TJ', content)
                                              for t in re.findall(rb'(?<!\S)\d+ ', a)))
        for i,page in enumerate(doc):
            pix = page.get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY)
            ref = Image.frombytes('L',(pix.width,pix.height),pix.samples)
            bitmap = engine[i].render(scale=2)
            images = {'PDFium':bitmap.to_pil().convert('L'),
                      'PDF.js':Image.open(folder/f'pdfjs-{i+1}.png').convert('L')}
            rows = 14 if folder.name in ('short','phrases') else (10 if folder.name == 'Mixed' else 6)
            for name,img in images.items():
                errors = []
                for j in range(rows):
                    y = 120+112*j if rows == 14 else 160+160*j
                    top, bottom = (-68,38) if rows==14 else (-100,60)
                    box = (300,y+top,1050,y+bottom)
                    errors.append(mismatch(ref.crop(box),img.crop(box)))
                result.setdefault(name,[]).extend(errors)
    (folder/'metrics.json').write_text(json.dumps(result,indent=2))
    print(folder.name, result['decoded_content'], result['position_step_bytes'],
          [(n,sum(x <= .01 for x in result[n]),max(result[n])) for n in images])


if __name__ == '__main__':
    for folder in sys.argv[1:]:
        measure(Path(folder))
