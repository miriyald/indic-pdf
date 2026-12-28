# Arabic word-level experiment

Open logical.pdf first. Page one uses Noto Sans Arabic, page two uses Noto
Naskh Arabic. Both use the same 14 source lines in source.txt. Compare the
unmodified text, especially the last two lines, which swap the order of two
combining marks. The source also contains ZWJ, ZWNJ, tatweel and lam-alef.

## Approach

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

Install fontTools, uharfbuzz, PyMuPDF, Pillow with libraqm, and Poppler.
Use static NotoSansArabic-Regular.ttf and NotoNaskhArabic-Regular.ttf from
https://github.com/notofonts/noto-fonts/tree/main/hinted/ttf in one directory.

```sh
export INDIC_FONT_DIR=/path/to/fonts
export PYTHONPATH="$PWD/src:$PWD/tests"
python demos/arabic/probe.py output > results.txt
python demos/arabic/verify.py output
```

The verifier checks logical.pdf rendering, exact MuPDF page text, searches
and default Poppler content with known wrappers allowed. Raw Poppler remains
diagnostic. This proof of concept accepts Arabic words separated by single
ASCII spaces. Mixed scripts, punctuation, numbers, paragraph bidi, automatic
wrapping and Urdu remain outside scope. The next experiment should isolate
how readers group positioned operators before extending to bidi paragraphs.
