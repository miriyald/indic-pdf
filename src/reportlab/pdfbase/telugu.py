"""Experimental Telugu line preparation using Dileep Miriyala's IndicPDF approach."""
from io import BytesIO
from pathlib import Path
from hashlib import sha256
from reportlab.pdfbase.ttfonts import TTFont


class _TeluguFont(TTFont):
    def _unicodeSubset(self, subset):
        return [self.logical.get(code, code) for code in subset]


def prepareTelugu(name, filename, lines):
    """Return a TTFont and encoded lines for Canvas.drawString without reshaping.

    Register the returned font under a unique name. Only static glyf fonts,
    horizontal Telugu, spaces, ZWJ, ZWNJ and WORD JOINER are supported.
    Requires fontTools and uharfbuzz. Use a font permitting modification.
    """
    import uharfbuzz as hb
    from fontTools.ttLib import TTFont as Font
    from fontTools.pens.ttGlyphPen import TTGlyphPen

    data = Path(filename).read_bytes()
    font = Font(BytesIO(data))
    if 'glyf' not in font or 'fvar' in font:
        raise ValueError('Expected static TrueType outlines')
    shaper = hb.Font(hb.Face(data))
    names = font.getGlyphOrder()[:]
    available = iter(c for c in range(0xe000, 0xf900)
                     if c not in font.getBestCmap())
    entries = {}
    logical = {}

    def allocate(char, parts):
        key = char, tuple(parts)
        if key in entries:
            return entries[key]
        code = next(available, None)
        if code is None or len(font.getGlyphOrder()) >= 65535:
            raise ValueError('Telugu glyph capacity exceeded')
        pen = TTGlyphPen(font['glyf'])
        advance = 0
        for gid, dx, dy, width in parts:
            child = names[gid]
            if font['glyf'][child].numberOfContours:
                pen.addComponent(child, (1, 0, 0, 1, advance + dx, dy))
            advance += width
        glyph = pen.glyph()
        glyphName = 'indic%05d' % code
        if glyphName in font['glyf']:
            raise ValueError('Generated glyph name collision')
        font['glyf'][glyphName] = glyph
        glyph.recalcBounds(font['glyf'])
        font['hmtx'][glyphName] = advance, glyph.xMin
        for table in font['cmap'].tables:
            if table.isUnicode() and table.format in (4, 12):
                table.cmap[code] = glyphName
        logical[code] = ord(char)
        entries[key] = chr(code)
        return entries[key]

    def shape(word):
        if not word:
            return ''
        if any(not ('\u0c00' <= c <= '\u0c7f' or c in '\u200c\u200d') for c in word):
            raise ValueError('Expected Telugu text')
        buf = hb.Buffer()
        buf.add_str(word)
        buf.guess_segment_properties()
        hb.shape(shaper, buf)
        groups = {}
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            if not info.codepoint:
                raise ValueError('Missing Telugu glyph')
            groups.setdefault(info.cluster, []).append(
                (info.codepoint, pos.x_offset, pos.y_offset, pos.x_advance))
        starts = list(groups) + [len(word)]
        if starts[0] or starts != sorted(starts):
            raise ValueError('Expected logical cluster order')
        result = []
        for start, end in zip(starts, starts[1:]):
            # First code carries the outlines. Remaining codes have zero advance.
            result.append(allocate(word[start], groups[start]))
            result.extend(allocate(c, ()) for c in word[start+1:end])
        return ''.join(result)

    def line(text):
        return ' '.join(map(shape, text.split(' ')))

    encoded = [allocate('\u2060', ()).join(map(line, s.split('\u2060')))
               if '\u2060' in s else line(s) for s in lines]
    # Distinct face names prevent ReportLab from reusing another generated font.
    identity = sha256(data + repr(entries).encode()).hexdigest()[:20]
    for record in font['name'].names:
        if record.nameID in (1, 3, 4, 6, 16):
            record.string = ('Telugu-' + identity).encode(record.getEncoding())
    stream = BytesIO()
    font.save(stream)
    stream.seek(0)
    result = _TeluguFont(name, stream, shapable=False)
    result.logical = logical
    return result, encoded
