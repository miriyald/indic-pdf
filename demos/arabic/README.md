# Arabic word-level experiment

Open line.pdf first. Compare logical.pdf for the earlier word-based output. Page one uses Noto Sans Arabic, page two uses Noto
Naskh Arabic. Both use the same 14 source lines in source.txt. Compare the
unmodified text, especially the last two lines, which swap the order of two
combining marks. The source also contains ZWJ, ZWNJ, tatweel and lam-alef.

## Short-line experiment

For Arabic-only lines, prepareArabicLines shapes a complete line, including
spaces, in context. It maps a single compound glyph to a Unicode sequence in
ToUnicode. drawArabicLine emits the same source via ActualText. One code per
line reduces selection granularity, limits reuse, and can increase file size.
Do not use it for long paragraphs. The PoC caps each line at 128 shaped glyphs,
a total advance below 30000 font units and 512 UTF-16BE bytes.

On the 28 line/font pairs, line.pdf preserved each line exactly in PyMuPDF
1.26.6, pypdf 6.21.4 and pypdfium2 5.13.0 after splitting line endings.
The earlier logical.pdf yielded split text in pypdf and missing characters
in PDFium. Native Poppler 25.03.0 extraction still fails on line.pdf. Both
default and raw modes produce complete lines wrapped in U+202B and U+202C
with the payload reversed. Only for this controlled experiment, verify.py
checks that removing those wrappers and reversing each payload recovers the
source. This is a diagnostic, not a general RTL repair. Neither strategy
is universally lossless. Compare extraction.json before selecting an API.

## Word approach

Shape each word as a contextual RTL run. Build one compound outline from the
HarfBuzz output. Attach it to the last logical character, positioned at the
left edge. Empty glyphs carry the other characters. Their total advance equals
the word advance. Combining marks receive half the weight of letters. This is
a heuristic for extraction and does not guarantee precise partial selection.
Issue text operations in original logical order at decreasing x coordinates.
Use the existing per-font ToUnicode mapping without a hidden text layer.

## Observations

Using PyMuPDF 1.26.6 and Poppler 25.03.0 on the two named fonts, the following
results cover 28 line/font pairs. Default Poppler inserts blank lines and
encloses RTL output in U+202B and U+202C. Wrapped output is not exact.

| PDF | MuPDF exact lines | MuPDF search hits out of 28 queries | Default Poppler |
| --- | ---: | ---: | --- |
| stock.pdf (forced ReportLab shapeStr) | 0 | 0 | Changed text and line breaks |
| visual.pdf (same compounds drawn left to right in visual order) | 20 | 20 | All wrapped |
| actualtext.pdf (logical operations with logical ActualText per line) | 28 | 28 | Reordered |
| logical.pdf (logical operations) | 28 | 28 | All wrapped |

Raw Poppler splits logical.pdf into 102 nonempty lines per page. This is an
open failure. extraction.json retains all results without normalization.
Search counts indicate at least one match on the page per source query.
The rendering check uses a direct Pillow/libraqm reference, with a tolerance
of three pixels at 88 pixels per em and at most 1% unmatched ink. Both paths
use HarfBuzz. Viewer clipboard behavior and accessibility are unverified.

## Run from the repository root

Install pypdf, pypdfium2, fontTools, uharfbuzz, PyMuPDF, Pillow with libraqm, and Poppler.
Use static NotoSansArabic-Regular.ttf and NotoNaskhArabic-Regular.ttf from
https://github.com/notofonts/noto-fonts/tree/main/hinted/ttf in one directory.

```sh
export INDIC_FONT_DIR=/path/to/fonts
export PYTHONPATH="$PWD/src:$PWD/tests"
python demos/arabic/probe.py output > results.txt
python demos/arabic/verify.py output
```

The verifier checks both PDFs for rendering, exact MuPDF page text, searches
and the documented reader-specific Poppler results. Raw Poppler remains
diagnostic. This proof of concept accepts Arabic words separated by single
ASCII spaces. Mixed scripts, punctuation, numbers, paragraph bidi, automatic
wrapping and Urdu remain outside scope. The next experiment should isolate
how readers group positioned operators before extending to bidi paragraphs.

## Selective cluster experiment

Open selective.pdf to test reuse. Call prepareArabicClusters with a font name,
TTF file and list of Arabic lines. Register the returned font and pass each
positioned row to drawArabicClusters(canvas, font, row, right, baseline, size).

HarfBuzz shapes the entire RTL run with monotone character clusters. Ordinary
RTL direction is handled by positioning. Source order is preserved in the PDF
operations. A nominal single glyph uses the original font character directly.
Contextual forms receive reusable codes for the same outline. Only a group
with multiple glyphs at a single cluster index receives a compound. When a
group spans multiple input characters, its remaining codes point to a shared
empty glyph. Absolute offsets are applied at draw time and do not affect
the outline cache. ActualText is emitted per line, so content bytes still
grow with text length even when font mappings stay fixed.

Run `python demos/arabic/scale.py` with the same environment. It compares the
14 samples with all 2744 ordered triples in temporary in-memory PDFs. Each
font had 33 extra character codes at both sizes, including contextual aliases.
Noto Sans Arabic used three new compounds and one empty glyph. Noto Naskh
Arabic used only one empty glyph. The complete embedded ToUnicode tables
(including reserved entries) had 144 and 143 entries respectively. Each PDF
used one TrueType subset. New vocabulary and new shaping contexts can still
require new codes. This experiment tests reuse, not a fixed global limit.

On the original 28 samples, rendering, MuPDF search and extraction, and
PDFium extraction passed. pypdf split the characters. Poppler reversed
the payload inside direction markers. Keep line.pdf for comparison with
readers that require the full line mapping.

## Arabic accuracy checks

Use the environment above. Run `python demos/arabic/accuracy.py output`
to generate two two-page PDFs, the original strings, and JSON evidence.
Append `--strict` to fail on outstanding native extraction or highlight errors.
The check deliberately remains incomplete until those errors are resolved.

The words variant uses one compound per shaped word, explicit space codes,
a single TJ operator per line and logical ActualText. One operation keeps
PDFium's selection geometry across the line. Separate word mappings avoid
zero-width MuPDF search rectangles on the second word. One font subset per
line is required. Only short unidirectional Arabic lines are supported.

The two fonts cover 28 distinct samples, 56 line checks and 146 word
occurrences. No mark normalization, string reversal or bidi-control stripping
is used. Source comparisons split platform line endings. Poppler -bbox is
parsed as XML and reports text for each span. That does not verify word-level
XML geometry. Default and raw pdftotext output remain separate failures.

MuPDF hits are checked against the expected row and word edges from the
reference font. PDFium searches check the exact character index and length,
then check whether a highlight center falls inside the expected word and
row. This is weaker than testing exact rectangle edges. In Noto Sans Arabic,
the highlight for يا in صباح الخير يا صديقي misses this criterion. The reader
still finds the correct text offset. Search for arbitrary substrings inside
one compound, clipboard behavior and accessibility remain unverified.
