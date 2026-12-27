"""Compare PDF ink to direct libraqm output, allowing for rasterizer hinting."""
from io import BytesIO
import os
from pathlib import Path
import fitz
from PIL import Image, ImageFont, ImageDraw, ImageChops, ImageFilter
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen.canvas import Canvas
from indic_stress import corpus


def mismatch(a, b):
    a, b = [img.point(lambda x: 255 if x < 150 else 0) for img in (a, b)]
    def outside(x, y):
        return ImageChops.subtract(x, y.filter(ImageFilter.MaxFilter(7))).histogram()[255]
    return (outside(a, b) + outside(b, a)) / max(1, a.histogram()[255] + b.histogram()[255])


def check():
    for profile, label, script, rows in corpus():
        path = Path(os.environ['INDIC_FONT_DIR']) / ('NotoSans%s-Regular.ttf' % script)
        source = ' '.join(rows).split()
        font, codes = profile.prepare('Ink' + script, path, source)
        pdfmetrics.registerFont(font)
        ref = ImageFont.truetype(str(path), 96, layout_engine=ImageFont.Layout.RAQM)
        stream = BytesIO()
        pdf = Canvas(stream, pagesize=(144, 76))
        for row in codes:
            pdf.setFont(font.fontName, 24)
            pdf.drawString(10, 28, row)
            pdf.showPage()
        pdf.save()
        results = []
        with fitz.open(stream=stream.getvalue(), filetype='pdf') as doc:
            for word, page in zip(source, doc):
                pix = page.get_pixmap(matrix=fitz.Matrix(4, 4), colorspace=fitz.csGRAY)
                img = Image.frombytes('L', (pix.width, pix.height), pix.samples)
                target = Image.new('L', img.size, 255)
                ImageDraw.Draw(target).text((40, 192), word, anchor='ls', font=ref,
                                            language=profile.language, fill=0)
                results.append((mismatch(img, target), word))
        print(label, len(results), max(results), sum(x > .01 for x, _ in results))
        if len(results) != 108 or max(results)[0] > .01:
            raise AssertionError((label, max(results)))


if __name__ == '__main__':
    check()
