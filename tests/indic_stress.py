"""Generate mixed-script and synthetic conjunct tests. Run with INDIC_FONT_DIR."""
import os
from pathlib import Path
from reportlab.pdfbase import indic, pdfmetrics
from reportlab.pdfgen.canvas import Canvas

# Synthetic stress inputs, including deliberately uncommon consonant sequences.
CASES = [
    (indic.TELUGU, 'Telugu', 'Telugu', 'క్గ క్గ్ఘ క్చ్త క్ష జ్ఞ త్ర స్త్ర ర్క్ష శ్ర ద్ధ న్త్ర క్ష్మ', 'ాిీుూెైో'),
    (indic.HINDI, 'Hindi', 'Devanagari', 'क्ग क्ग्घ क्च्त क्ष ज्ञ त्र स्त्र र्क्ष श्र द्ध न्त्र क्ष्म', 'ािीुूेैो'),
    (indic.BENGALI, 'Bengali', 'Bengali', 'ক্গ ক্গ্ঘ ক্চ্ত ক্ষ জ্ঞ ত্র স্ত্র র্ক্ষ শ্র দ্ধ ন্ত্র ক্ষ্ম', 'ািীুূেৈো'),
    (indic.PUNJABI, 'Punjabi', 'Gurmukhi', 'ਕ੍ਗ ਕ੍ਗ੍ਘ ਕ੍ਚ੍ਤ ਕ੍ਰ ਪ੍ਰ ਤ੍ਰ ਸ੍ਤ੍ਰ ਰ੍ਕ੍ਰ ਸ਼੍ਰ ਦ੍ਧ ਨ੍ਤ੍ਰ ਕ੍ਲ', 'ਾਿੀੁੂੇੈੋ'),
    (indic.GUJARATI, 'Gujarati', 'Gujarati', 'ક્ગ ક્ગ્ઘ ક્ચ્ત ક્ષ જ્ઞ ત્ર સ્ત્ર ર્ક્ષ શ્ર દ્ધ ન્ત્ર ક્ષ્મ', 'ાિીુૂેૈો'),
    (indic.ODIA, 'Odia', 'Oriya', 'କ୍ଗ କ୍ଗ୍ଘ କ୍ଚ୍ତ କ୍ଷ ଜ୍ଞ ତ୍ର ସ୍ତ୍ର ର୍କ୍ଷ ଶ୍ର ଦ୍ଧ ନ୍ତ୍ର କ୍ଷ୍ମ', 'ାିୀୁୂେୈୋ'),
    (indic.TAMIL, 'Tamil', 'Tamil', 'க்க க்க்த க்ச்த க்ஷ ஞ்ச த்ர ஸ்த்ர ர்க்ஷ ஸ்ர த்த ந்த்ர க்ஷ்ம', 'ாிீுூெைோ'),
    (indic.KANNADA, 'Kannada', 'Kannada', 'ಕ್ಗ ಕ್ಗ್ಘ ಕ್ಚ್ತ ಕ್ಷ ಜ್ಞ ತ್ರ ಸ್ತ್ರ ರ್ಕ್ಷ ಶ್ರ ದ್ಧ ನ್ತ್ರ ಕ್ಷ್ಮ', 'ಾಿೀುೂೆೈೋ'),
    (indic.MALAYALAM, 'Malayalam', 'Malayalam', 'ക്ഗ ക്ഗ്ഘ ക്ച്ത ക്ഷ ജ്ഞ ത്ര സ്ത്ര ര്ക്ഷ ശ്ര ദ്ധ ന്ത്ര ക്ഷ്മ', 'ാിീുൂെൈോ'),
]


def corpus():
    for profile, label, script, stems, signs in CASES:
        rows = [' '.join([stem] + [stem + v for v in signs]) for stem in stems.split()]
        yield profile, label, script, rows


def build(path):
    pdf = Canvas(str(path), pagesize=(760, 824))
    pdf.setTitle('Indic conjunct tests')
    data = []
    for profile, label, script, rows in corpus():
        ttf = Path(os.environ['INDIC_FONT_DIR']) / ('NotoSans%s-Regular.ttf' % script)
        sample = ' '.join(rows[i].split()[j] for i, j in enumerate([1, 1, 2, 4, 6, 7]))
        font, codes = profile.prepare('Stress' + script, ttf, [sample] + rows)
        pdfmetrics.registerFont(font)
        data.append((font, label, [sample] + rows, codes))
    pages = []
    for n in range(len(data) + 1):
        title = data[n-1][1] if n else 'Nine scripts'
        lines = [title, 'Consonant clusters and dependent vowels']
        pdf.setFillColor('#123448')
        pdf.rect(0, 712, 760, 112, fill=1, stroke=0)
        pdf.setFillColor('#ffffff')
        pdf.setFont('Helvetica-Bold', 26)
        pdf.drawString(40, 768, title)
        pdf.setFont('Helvetica', 13)
        pdf.drawString(40, 738, lines[1])
        for i in range(12 if n else len(data)):
            font, label, original, codes = data[n-1 if n else i]
            k = i+1 if n else 0
            y = 670 - i*(55 if n else 75)
            if not n:
                pdf.setFillColor('#08766B')
                pdf.setFont('Helvetica-Bold', 12)
                pdf.drawString(40, y+12, label)
                lines.append(label)
                y -= 19
            size = min(21, 670 / font.stringWidth(codes[k], 1))
            pdf.setFont(font.fontName, size)
            pdf.setFillColor('#133449')
            pdf.drawString(40, y, codes[k])
            lines.append(original[k])
            pdf.setStrokeColor('#d1e0e2')
            pdf.line(40, y-20, 720, y-20)
        if not n:
            # Exercise font switches on one baseline as well as separate lines.
            run = pdf.beginText(40, 26)
            words = []
            for font, label, original, codes in data:
                words.append(original[0].split()[0])
                run.setFont(font.fontName, 17)
                run.textOut(codes[0].split()[0] + (' ' if len(words) < len(data) else ''))
            pdf.drawText(run)
            lines.append(' '.join(words))
        pdf.showPage()
        pages.append('\n'.join(lines)+'\n')
    pdf.save()
    return pages


if __name__ == '__main__':
    import sys
    output = Path(sys.argv[1])
    output.with_suffix('.txt').write_text('\f'.join(build(output)), encoding='utf8')
