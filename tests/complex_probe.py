"""Compare stock shapeStr with the Indic method. Arabic is a negative control."""
import os
from pathlib import Path
from reportlab.pdfbase import indic, pdfmetrics, ttfonts
from reportlab.pdfgen.canvas import Canvas
from io import BytesIO
import subprocess
import fitz
from PIL import ImageFont, ImageDraw, Image

CASES = [
    ('Sinhala', 'Sinh', 'si', 0xd80, 'ශ්‍රී ලංකාව ක්‍රමය ප්‍රශ්නය'),
    ('Khmer', 'Khmr', 'km', 0x1780, 'ភាសាខ្មែរ ស្ត្រី កម្ពុជា'),
    ('Myanmar', 'Mymr', 'my', 0x1000, 'မြန်မာ ဘာသာ စာအုပ်'),
    ('Thai', 'Thai', 'th', 0xe00, 'ภาษาไทย น้ำ เก้าอี้'),
    ('Arabic', 'Arab', 'ar', 0x600, 'العَرَبِيَّة'),
]


def compare(path, source, pdf_bytes, lang):
    with fitz.open(stream=pdf_bytes, filetype='pdf') as doc:
        text = doc[0].get_text()
        pix = doc[0].get_pixmap(matrix=fitz.Matrix(4, 4), colorspace=fitz.csGRAY)
        image = Image.frombytes('L', (pix.width, pix.height), pix.samples)
    other = subprocess.check_output(['pdftotext', '-raw', '-', '-'], input=pdf_bytes).decode()
    ref = Image.new('L', image.size, 255)
    font = ImageFont.truetype(str(path), 112, layout_engine=ImageFont.Layout.RAQM)
    ImageDraw.Draw(ref).text((120, 280), source, font=font, language=lang, anchor='ls', fill=0)
    return text, other, ref, image


def run(folder):
    folder.mkdir(exist_ok=True, parents=True)
    report = Canvas(str(folder / 'comparison.pdf'), pagesize=(680, 630))
    report.setTitle('Complex script extraction probes')
    for name, tag, lang, block, source in CASES:
        path = Path(os.environ['INDIC_FONT_DIR']) / ('NotoSans%s-Regular.ttf' % name)
        images = []
        results = ['Direct font reference']
        (folder / (name+'-source.txt')).write_text(source, encoding='utf8')
        for mode in ['stock', 'indic']:
            if mode == 'stock':
                font = ttfonts.TTFont(name, str(path))
                pdfmetrics.registerFont(font)
                row = ttfonts.shapeStr(source, name, 28, force=True)
            else:
                profile = indic.IndicLanguage(tag, lang, block)
                try:
                    font, (row,) = profile.prepare('Test' + name, path, [source])
                except ValueError as exc:
                    print(name, exc)
                    continue
                pdfmetrics.registerFont(font)
            buf = BytesIO()
            pdf = Canvas(buf, pagesize=(620, 110))
            pdf.setFont(font.fontName, 28)
            pdf.drawString(30, 70, row)
            pdf.save()
            text, other, ref, image = compare(path, source, buf.getvalue(), lang)
            (folder / (name+'-'+mode+'.pdf')).write_bytes(buf.getvalue())
            for reader, value in [('MuPDF', text), ('Poppler', other)]:
                (folder / (name+'-'+mode+'-'+reader+'.txt')).write_text(value, encoding='utf8')
            status = ['exact' if x else 'different' for x in
                      (text == source+'\n', other == source+'\n\f')]
            results.append(('ReportLab shapeStr' if mode == 'stock' else 'Indic approach')
                           + '     /     MuPDF ' + status[0] + '     /     Poppler ' + status[1])
            print(name, mode, text == source+'\n', other == source+'\n\f', repr(text[:22]))
            if not images:
                images.append(ref)
            images.append(image)
        from reportlab.lib.utils import ImageReader
        report.setFillColor('#123448')
        report.rect(0, 530, 680, 100, fill=1, stroke=0)
        report.setFillColor('#ffffff')
        report.setFont('Helvetica-Bold', 26)
        report.drawString(34, 572, name)
        report.setFont('Helvetica', 12)
        report.drawString(34, 548, 'Rendered samples and exact Unicode extraction')
        for i, image in enumerate(images):
            report.setFillColor('#18685c')
            report.setFont('Helvetica-Bold', 13)
            report.drawString(34, 490-i*150, results[i])
            report.drawImage(ImageReader(image), 30, 376-i*150, 620, 110)
        report.setFillColor('#123448')
        report.setFont('Helvetica', 11)
        report.drawString(34, 34, 'Visual reference only. Use the individual PDFs for copy and paste tests.')
        report.showPage()
    report.save()


if __name__ == '__main__':
    import sys
    run(Path(sys.argv[1]))
