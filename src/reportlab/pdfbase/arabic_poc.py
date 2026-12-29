"""Experimental single-direction Arabic words. No paragraph bidi layout."""
import unicodedata
from reportlab.pdfbase.indic import _prepare


def _validate(word):
    if not word or not any(unicodedata.bidirectional(c) == 'AL' for c in word):
        raise ValueError('Expected Arabic words separated by single spaces')
    if not all(c in '\u200c\u200d' or
               (0x600 <= ord(c) <= 0x6ff and
                unicodedata.category(c) in ('Lo', 'Lm', 'Mn'))
               for c in word):
        raise ValueError('Mixed directions and punctuation are outside this PoC')


def _shape(shaper, word, script='Arab', language='ar'):
    import uharfbuzz as hb

    buf = hb.Buffer()
    buf.add_str(word)
    buf.direction, buf.script, buf.language = 'rtl', script, language
    hb.shape(shaper, buf)
    parts = []
    for glyph, pos in zip(buf.glyph_infos, buf.glyph_positions):
        if not glyph.codepoint:
            raise ValueError('Missing Arabic glyph')
        parts.append((glyph.codepoint, pos.x_offset, pos.y_offset, pos.x_advance))
    width = sum(part[3] for part in parts)
    if not 0 < width < 30000 or len(parts) > 128:
        raise ValueError('Run exceeds compound glyph limits')
    return parts, width


def _encode(shaper, allocate, line):
    def word_codes(word):
        _validate(word)
        parts, width = _shape(shaper, word)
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


def _encode_line(shaper, allocate, line):
    for word in line.split(' '):
        _validate(word)
    # Limit the ToUnicode destination to 512 bytes in UTF-16BE.
    if len(line.encode('utf-16-be')) > 512:
        raise ValueError('Line exceeds ToUnicode mapping limits')
    parts, width = _shape(shaper, line)
    return allocate(line, parts, width)


def prepareArabicLines(name, filename, lines):
    """Return a font and one compound code per short Arabic-only line."""
    return _prepare(None, name, filename, lines, encode_run=_encode_line)


def drawArabicLine(canvas, font, code, right, baseline, size):
    """Expose the logical line to readers using either ActualText or ToUnicode."""
    if len(code) != 1 or ord(code) not in font.logical:
        raise ValueError('Expected one prepared line code')
    source = font.logical[ord(code)]
    if isinstance(source, int):
        source = chr(source)
    actual = source.encode('utf-16-be').hex()
    canvas.saveState()
    try:
        canvas.setFont(font.fontName, size)
        canvas.addLiteral('/Span << /ActualText <FEFF%s> >> BDC' % actual)
        try:
            canvas.drawRightString(right, baseline, code)
        finally:
            canvas.addLiteral('EMC')
    finally:
        canvas.restoreState()


def _selective(shaper, allocate, line):
    """Store text in logical order, position outlines from the shaped run."""
    import uharfbuzz as hb
    for word in line.split(' '):
        _validate(word)
    buf = hb.Buffer()
    buf.add_str(line)
    buf.direction, buf.script, buf.language = 'rtl', 'Arab', 'ar'
    buf.cluster_level = hb.BufferClusterLevel.MONOTONE_CHARACTERS
    hb.shape(shaper, buf)
    groups = {}
    pen = 0
    for glyph, pos in zip(buf.glyph_infos, buf.glyph_positions):
        if not glyph.codepoint:
            raise ValueError('Missing Arabic glyph')
        origin, parts = groups.setdefault(glyph.cluster, (pen, []))
        parts.append((glyph.codepoint, pos.x_offset, pos.y_offset, pos.x_advance))
        pen += pos.x_advance

    scale = shaper.face.upem
    starts = sorted(groups) + [len(line)]
    if starts[0] != 0:
        raise ValueError('Incomplete shaping result')
    cells = []
    for start, end in zip(starts, starts[1:]):
        origin, parts = groups[start]
        width = sum(p[3] for p in parts)
        # Factor out translation. Only the relative geometry of a merged
        # group belongs in the font, never its position in this line.
        _, dx, dy, _ = parts[0]
        ink = [(gid, x-dx, y-dy, advance) for gid, x, y, advance in parts]
        if len(ink) == 1:
            ink = [(ink[0][0], 0, 0, 0)]
            width = 0  # Use the existing glyph's native metrics.
        code = allocate(line[start], ink, width)
        cells.append((code, (origin + dx - pen) / scale, dy / scale))
        # Only a many-to-one or reordered group needs extra logical cells.
        for char in line[start+1:end]:
            cells.append((allocate(char, ()), (origin - pen) / scale, 0))
    return cells


def prepareArabicClusters(name, filename, lines):
    """Return a font and positioned codes. Only ambiguous groups need new ink."""
    return _prepare(None, name, filename, lines, encode_run=_selective, reuse_outlines=True)


def drawArabicClusters(canvas, font, cells, right, baseline, size):
    canvas.saveState()
    try:
        canvas.setFont(font.fontName, size)
        text = ''.join(chr(font.logical.get(ord(c), ord(c))) for c, _, _ in cells)
        canvas.addLiteral('/Span << /ActualText <FEFF%s> >> BDC' % text.encode('utf-16-be').hex())
        try:
            for code, x, y in cells:
                canvas.drawString(right + x*size, baseline + y*size, code)
        finally:
            canvas.addLiteral('EMC')
    finally:
        canvas.restoreState()


def prepareArabicWords(name, filename, lines):
    """Encode each word with a sequence mapping and preserve explicit spaces."""
    def encode(shaper, allocate, line):
        return ' '.join(_encode_line(shaper, allocate, w) for w in line.split(' '))

    return _prepare(None, name, filename, lines, encode_run=encode)


def drawArabicWords(canvas, font, codes, right, baseline, size):
    """Keep the whole line in one TJ operation for PDFium hit geometry."""
    from reportlab.lib.rl_accel import fp_str
    chunks = font.splitString(codes, canvas._doc)
    if len(chunks) != 1:
        raise ValueError('This experiment requires a line within one font subset')
    subset, data = chunks[0]
    resource = font.getSubsetInternalName(subset, canvas._doc)
    source = []
    items = []
    previous = 0
    # Some Nastaliq fonts have unusually narrow spaces. Avoid accidental
    # inferred word breaks when advancing between explicit space codes.
    step = max(1, min(100, int(font.stringWidth(' ', 1000) / 3)))
    for code, byte in zip(codes, data):
        value = ' ' if code == ' ' else font.logical[ord(code)]
        source.append(chr(value) if isinstance(value, int) else value)
        width = round(font.stringWidth(code, 1000))
        if not items:
            x = right - width * size / 1000
        else:
            # Move from the end of the previous word to the next word's
            # left edge. Keep steps below pypdf's inferred-space threshold.
            steps, remainder = divmod(previous + width, step)
            items.extend([str(step)] * steps)
            if remainder:
                items.append(str(remainder))
        items.append('<%02X>' % byte)
        previous = width
    actual = ''.join(source).encode('utf-16-be').hex()
    canvas.addLiteral('/Span << /ActualText <FEFF%s> >> BDC' % actual)
    canvas.addLiteral('BT %s %s Tf 1 0 0 1 %s Tm [%s] TJ ET EMC' %
                      (resource, fp_str(size), fp_str(x, baseline), ' '.join(items)))
