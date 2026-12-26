# Experimental Indic text for ReportLab

Install fonttools and uharfbuzz. Use a static TrueType font whose license permits
modification and embedding. The example uses Noto Sans Telugu Regular.

```python
from reportlab.pdfbase import indic, pdfmetrics
from reportlab.pdfgen.canvas import Canvas

font, rows = indic.TELUGU.prepare("ExampleTelugu", "NotoSansTelugu-Regular.ttf",
                                  ["తెలుగు భాష", "ప్రపంచ ఖండాలు"])
pdfmetrics.registerFont(font)
pdf = Canvas("example.pdf")
pdf.setFont(font.fontName, 18)
for i, row in enumerate(rows):
    pdf.drawString(40, 750 - i * 40, row)
pdf.save()
```

Prepare all lines together. Use one registration name per prepared font. Draw
the returned strings without further shaping. They contain internal glyph codes.
The original prepareTelugu entry point still works. The other profiles are
HINDI, BENGALI, PUNJABI (Gurmukhi), GUJARATI, ODIA, TAMIL, KANNADA and MALAYALAM.
For a related language, e.g. Marathi, try IndicLanguage('Deva', 'mr', 0x0900)
with a matching font and validate the output before use.

HarfBuzz shapes each word. Dileep Miriyala's compound and invisible glyph
approach puts each cluster's outlines on the first character and gives the
remaining characters zero advance. The PDF ToUnicode map retains source order.
The experiment supports one horizontal script per line set, selected punctuation,
ASCII spaces and digits. It does not implement font fallback, automatic wrapping,
bidi layout, or unrestricted glyph counts. Word joiner splits shaping runs.
Extraction tests do not establish typographic correctness for every language.

## Tests

Use the static [Noto fonts](https://github.com/notofonts/noto-fonts/tree/main/hinted/ttf)
named NotoSans{Telugu,Devanagari,Bengali,Gurmukhi,Gujarati,Oriya,Tamil,Kannada,Malayalam}-Regular.ttf
in one folder. Install PyMuPDF and optionally Poppler pdftotext.

```sh
export PYTHONPATH="$PWD/src"
export INDIC_FONT_DIR=/path/to/fonts
export TELUGU_TTF="$INDIC_FONT_DIR/NotoSansTelugu-Regular.ttf"
python -m unittest discover -s tests -p test_pdfbase_indic.py
python -m unittest discover -s tests -p test_pdfbase_telugu.py
python tests/telugu_continents.py "$TELUGU_TTF" world.pdf
```

The generator also writes world.txt with form feeds between pages. Its 210
worksheets pair seven continents across ten themes using 70 reusable facts.
The test compares exact text page by page and checks for multiple font subsets.
