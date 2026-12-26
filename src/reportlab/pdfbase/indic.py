"""Experimental Indic line preparation using Dileep Miriyala's IndicPDF approach."""
from io import BytesIO
from pathlib import Path
from hashlib import sha256
from reportlab.pdfbase.ttfonts import TTFont


class _IndicFont(TTFont):
    def _unicodeSubset(self, subset):
        return [self.logical.get(code, code) for code in subset]


class IndicLanguage:
    """One horizontal script per font. Override accepts for custom repertoires."""

    def __init__(self, script, language, block):
        self.script = script
        self.language = language
        self.block = block

    def accepts(self, char):
        return (self.block <= ord(char) < self.block + 128
                or char in '\u200c\u200d।॥.,?!()0123456789-')

    def prepare(self, name, filename, lines):
        """Return a registerable font and encoded lines for unshaped drawString.

        Requires fontTools, uharfbuzz and a modifiable static TrueType font.
        Use a distinct registration name for each prepared document.
        """
        return _prepare(self, name, filename, lines)


TELUGU = IndicLanguage('Telu', 'te', 0x0c00)
HINDI = IndicLanguage('Deva', 'hi', 0x0900)
BENGALI = IndicLanguage('Beng', 'bn', 0x0980)
PUNJABI = IndicLanguage('Guru', 'pa', 0x0a00)
GUJARATI = IndicLanguage('Gujr', 'gu', 0x0a80)
ODIA = IndicLanguage('Orya', 'or', 0x0b00)
TAMIL = IndicLanguage('Taml', 'ta', 0x0b80)
KANNADA = IndicLanguage('Knda', 'kn', 0x0c80)
MALAYALAM = IndicLanguage('Mlym', 'ml', 0x0d00)


def _prepare(profile, name, filename, lines):
    from functools import lru_cache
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
            raise ValueError('Indic glyph capacity exceeded')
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

    @lru_cache(maxsize=8192)
    def shape(word):
        if not word:
            return ''
        if not all(map(profile.accepts, word)):
            raise ValueError('Expected text for ' + profile.script)
        buf = hb.Buffer()
        buf.add_str(word)
        buf.direction = 'ltr'
        buf.script = profile.script
        buf.language = profile.language
        hb.shape(shaper, buf)
        groups = {}
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            if not info.codepoint:
                raise ValueError('Missing Indic glyph')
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
            record.string = ('Indic-' + identity).encode(record.getEncoding())
    stream = BytesIO()
    font.save(stream)
    stream.seek(0)
    result = _IndicFont(name, stream, shapable=False)
    result.logical = logical
    return result, encoded
