# PDF.js and RTL follow-up

## Acrobat checklist

Extract the kit. Open Acrobat-check.html locally. Open phrases/words.pdf in
Acrobat Reader and copy one page at a time. Record the Reader version, OS,
page, font and first differing code point. Try Find on يا and repeated نور.
Check the other folders and especially parentheses and digit order in
Mixed/words.pdf. The checker does not read the clipboard automatically.
No Acrobat result is claimed.

## What changed

On our files the legacy PDF.js 6.5.438 worker runs bidi on each text chunk even
when ToUnicode already provides logical order. Negative advances between
positioned words can flush chunks and lose spaces. The experimental worker
collects pre-bidi strings inside a direct inline Span with ActualText. It
only uses those strings if joining them directly or with single spaces reproduces the
replacement text exactly, the baseline is consistent, and the span passes
the RTL and size checks. Otherwise it keeps the stock output. Text item
positions are retained. Buffering is bounded to handle a span at a batch
boundary. This does not implement general ActualText semantics, nesting,
multi-line spans, arbitrary scripts or vertical text. It is an isolated
build experiment, not a Firefox update or an upstream patch. Never deploy
the generated worker globally. Test using the pinned version in isolation.

| Current samples | Lines | Stock PDF.js exact | Worker exact | Worker Find at expected offset |
|---|---:|---:|---:|---:|
| Arabic | 56 | 0 | 56 | 56 |
| Urdu | 12 | 0 | 12 | 12 |
| Persian | 12 | 0 | 12 | 12 |
| Hebrew | 12 | 0 | 12 | 12 |
| Mixed RTL | 10 | 0 | 10 | 10 |

These are Node engine tests of getTextContent and PDFFindController.
Offsets are UTF-16 indices in concatenated text items excluding line endings.
A match anywhere on a page is insufficient. Pixel output matched byte for
byte across stock and experimental PNGs. One two-line control PDF checks
plain Latin text and mismatched replacement text. More controls and upstream
source-level work are required before use outside these fixtures.

## Generator results

The word experiment limits TJ steps relative to each font's space width.
This eliminated the observed pypdf extra spaces for Urdu Nastaliq. In the
extension demo a single-letter RTL token shares a mapping with a neighbouring
word including the original space. This prevented pypdf direction changes
in Persian. All 92 single-direction samples now round-trip via MuPDF, PDFium,
pypdf and Poppler bbox XML. Poppler plain-text direction handling remains
unresolved. The PDFium highlight center for يا is still outside its word.

The ten mixed lines use FriBidi levels and visual positions with HarfBuzz
shaping of logical substrings in DejaVu Sans. The generator splits at level-one
spaces and keeps each separator in the preceding compound. Embedded LTR
phrases stay together. A whole-line compound previously caused PDFium to
swap three pairs of rows. Separate space codes caused MuPDF to break two
rows. All ten rows now retain their order in both engines. The compounds
can still contain several words,
so do not infer precise selection geometry. This is a fixed short-line
experiment, not a paragraph layout engine. MuPDF and pypdf recover all ten.
PDFium mirrors opening parentheses on rows 4 and 8, finding eight of
ten queries. MuPDF finds all ten. The full strict reader gate remains open.

Run mixed.py with the output directory followed by --strict to fail on
any mixed text or search mismatch. The default run reports known differences
and checks row order separately.

The [PDFium text page implementation](https://github.com/chromium/pdfium/blob/main/core/fpdftext/cpdf_textpage.cpp)
uses adjacent glyph widths to decide when to sort objects together.
ProcessMarkedContent also divides an ActualText span into equal character
widths. This explains why exact search offsets can coexist with a misplaced
highlight in a proportional font. Treat these as observations about upstream
code, not a guarantee for every bundled viewer version.

## Reproduce

Use the setup in READERS.md plus libfribidi and DejaVu Sans. Set MIXED_TTF
if needed. Run from the repository root with Bash. Install pdfjs-dist@6.5.438
and @napi-rs/canvas@1.2.1 in a disposable directory. Copy the two .mjs files
there and set READER to its absolute path. The worker builder verifies the
bundled worker checksum and writes a separate rtl.worker.mjs beside itself.

```sh
python demos/arabic/accuracy.py output
python demos/arabic/extensions.py output
python demos/arabic/mixed.py output
python demos/arabic/check_worker.py output --control
node "$READER/worker-poc.mjs"
node "$READER/pdfjs.mjs" output/*/
RTL_WORKER=1 node "$READER/pdfjs.mjs" output/*/
python demos/arabic/check_worker.py output
python demos/arabic/reader_metrics.py output/{short,phrases,Urdu,Hebrew,Persian,Mixed}
python demos/arabic/acrobat_kit.py output
```

Inspect stock pdfjs.json and experimental patched.json separately. No reference
text is supplied to the worker. The test harness uses source.txt for comparison
and search queries. Stock output remains the relevant result for readers
without this change.
