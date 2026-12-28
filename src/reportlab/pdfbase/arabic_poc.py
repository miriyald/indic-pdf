"""Experimental single-direction Arabic words. No paragraph bidi layout."""
import unicodedata
from reportlab.pdfbase.indic import _prepare


def _encode(shaper, allocate, line):
    import uharfbuzz as hb

    def word_codes(word):
        if not word or not any(unicodedata.bidirectional(c) == 'AL' for c in word):
            raise ValueError('Expected Arabic words separated by single spaces')
        if not all(c in '\u200c\u200d' or
                   (0x600 <= ord(c) <= 0x6ff and
                    unicodedata.category(c) in ('Lo', 'Lm', 'Mn'))
                   for c in word):
            raise ValueError('Mixed directions and punctuation are outside this PoC')
        buf = hb.Buffer()
        buf.add_str(word)
        buf.direction, buf.script, buf.language = 'rtl', 'Arab', 'ar'
        hb.shape(shaper, buf)
        parts = []
        for glyph, pos in zip(buf.glyph_infos, buf.glyph_positions):
            if not glyph.codepoint:
                raise ValueError('Missing Arabic glyph')
            parts.append((glyph.codepoint, pos.x_offset, pos.y_offset, pos.x_advance))
        width = sum(part[3] for part in parts)
        if not 0 < width < 30000 or len(parts) > 128:
            raise ValueError('Word exceeds compound glyph limits')
        # HarfBuzz already returned the outlines in visual order. The leftmost
        # cell paints the word. Empty cells carry the remaining source text.
        result = []
        previous = 0
        # Experimental selection geometry. Smaller cells for marks prevent
        # MuPDF splitting the stacked marks on sheen in Noto Sans Arabic.
        weights = [1 if unicodedata.category(c) == "Mn" else 2 for c in word]
        total = sum(weights)
        consumed = 0
        for i, char in enumerate(word):
            consumed += weights[i]
            boundary = round(width * consumed / total)
            ink = parts if i == len(word)-1 else ()
            result.append(allocate(char, ink, boundary-previous))
            previous = boundary
        return ''.join(result)

    return ' '.join(word_codes(word) for word in line.split(' '))


def prepareArabic(name, filename, lines):
    """Prepare a static TTF and logical codes for drawArabicRight."""
    return _prepare(None, name, filename, lines, encode_run=_encode)


def drawArabicRight(canvas, font, codes, right, baseline, size):
    """Draw logical codes at decreasing x positions using a registered font."""
    canvas.saveState()
    try:
        canvas.setFont(font.fontName, size)
        x = right
        for code in codes:
            x -= font.stringWidth(code, size)
            canvas.drawString(x, baseline, code)
    finally:
        canvas.restoreState()
