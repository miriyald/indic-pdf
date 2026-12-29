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

    def __init__(self, script, language, block, block_size=128):
        self.script = script
        self.language = language
        self.block = block
        self.block_size = block_size

    def accepts(self, char):
        return (self.block <= ord(char) < self.block + self.block_size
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
SINHALA = IndicLanguage("Sinh", "si", 0x0d80)
THAI = IndicLanguage("Thai", "th", 0x0e00)
LAO = IndicLanguage("Laoo", "lo", 0x0e80)
TIBETAN = IndicLanguage("Tibt", "bo", 0x0f00, 256)
MYANMAR = IndicLanguage("Mymr", "my", 0x1000, 160)
KHMER = IndicLanguage("Khmr", "km", 0x1780)
BALINESE = IndicLanguage("Bali", "ban", 0x1b00)
JAVANESE = IndicLanguage("Java", "jv", 0xa980, 96)
MARATHI = IndicLanguage("Deva", "mr", 0x0900)
NEPALI = IndicLanguage("Deva", "ne", 0x0900)
SANSKRIT = IndicLanguage("Deva", "sa", 0x0900)
ASSAMESE = IndicLanguage("Beng", "as", 0x0980)
BRAHMI = IndicLanguage('Brah', 'und', 0x11000)


def _prepare(profile, name, filename, lines, encode_run=None, reuse_outlines=False):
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
    cmap = font.getBestCmap()
    available = iter(c for c in range(0xe000, 0xf900)
                     if c not in cmap)
    entries = {}
    logical = {}

    original = dict(cmap) if reuse_outlines else None
    outlines = {}

    def allocate(char, parts, logical_width=0):
        key = char, tuple(parts), logical_width
        if key in entries:
            return entries[key]
        glyphName = None
        if reuse_outlines:
            if len(parts) == 1:
                glyphName = names[parts[0][0]]
                if original.get(ord(char)) == glyphName:
                    return char
            else:
                glyphName = outlines.get((tuple(parts), logical_width))
        code = next(available, None)
        if code is None:
            raise ValueError('Indic code capacity exceeded')
        if glyphName is None:
            glyphName = build_outline(code, parts, logical_width)
            if reuse_outlines:
                outlines[tuple(parts), logical_width] = glyphName
        for table in font['cmap'].tables:
            if table.isUnicode() and table.format in (4, 12):
                table.cmap[code] = glyphName
        logical[code] = ord(char) if len(char) == 1 else char
        entries[key] = chr(code)
        return entries[key]

    def build_outline(code, parts, logical_width):
        if len(font.getGlyphOrder()) >= 65535:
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
        font['hmtx'][glyphName] = logical_width, glyph.xMin
        return glyphName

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
            parts = groups[start]
            width = sum(part[3] for part in parts)
            # Co-located empty glyphs can be discarded as duplicate overprints
            # by layout-aware extractors. Share the advance, keeping all ink
            # on the first character and preserving both cluster boundaries.
            previous = 0
            for i, char in enumerate(word[start:end]):
                boundary = round(width * (i + 1) / (end - start))
                result.append(allocate(char, parts if i == 0 else (), boundary - previous))
                previous = boundary
        return ''.join(result)

    def line(text):
        return ' '.join(map(shape, text.split(' ')))

    if encode_run is not None:
        encoded = [encode_run(shaper, allocate, s) for s in lines]
    else:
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
    if reuse_outlines:
        result.generatedOutlines = len(outlines)
        result.generatedCompounds = sum(bool(parts) for parts, _ in outlines)
    return result, encoded
