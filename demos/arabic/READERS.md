# Right-to-left PDF verification
See [current worker and generator results](WORKER.md) for the follow-up. The results below are the earlier baseline.

## Adobe Acrobat Reader is the primary pending check

No desktop Acrobat was available on the Linux test machine. These results are
engine tests. They make no claim about Acrobat, Firefox, Chrome or Edge UI,
selection or clipboard behavior. The Adobe connector does not provide a
desktop Find and clipboard test.

In the offline kit open Acrobat-check.html, then open phrases/words.pdf in
Acrobat Reader. The source and PDF are separate. Test each page and save the
version, OS, font, search query, hit location, and first differing Unicode
code point. Repeat with short, Urdu, Persian and Hebrew. Use the PDF.js PNGs
as secondary visual references. They are not Adobe screenshots. Search for
يا in صباح الخير يا صديقي, the repeated نور, and both orders of Arabic
combining marks. Check full words, substrings, multiword phrases and selected
text independently. In Persian check U+200C in می‌روم. A page that looks right
can still fail every copy test. No upload or credential is needed.

## Results from the word-based experiment

Each source line was rendered with two fonts. Counts include both fonts.
Only platform line separators were split for exact comparisons. No reversal,
Unicode normalization or silent control removal earns a pass.

| Exact lines | Arabic | Urdu | Persian | Hebrew |
|---|---:|---:|---:|---:|
| MuPDF | 56/56 | 12/12 | 12/12 | 12/12 |
| PDFium | 56/56 | 12/12 | 12/12 | 12/12 |
| pypdf | 56/56 | 8/12 | 8/12 | 12/12 |
| Poppler -bbox XML text | 56/56 | 12/12 | 12/12 | 12/12 |
| Poppler plain text, default or -raw | 0/56 | 0/12 | 0/12 | 0/12 |
| Mozilla PDF.js text items joined by hasEOL | 0/56 | 0/12 | 0/12 | 0/12 |

PDFium and PDF.js rendered all 92 samples within the ink comparison tolerance
against MuPDF. The check compares thresholded ink at 2x with three pixels
of displacement and at most 1% unmatched ink. MuPDF was separately checked
against Pillow/libraqm. This does not test every possible glyph or spelling.

MuPDF and PDFium found all 92 phrase queries. The additional languages were
checked for presence, not precise highlight geometry. For Arabic both engines
located 146 word queries. MuPDF matched 146 reference positions. One PDFium
highlight center missed the expected word (يا, Noto Sans Arabic).
PDF.js Find with diacritic matching returned hits on just 2 of 92 page/query
pairs. Both were لا, which can match elsewhere on the page. This is not a
confirmed intended-location hit. A positive control searching the first
extracted string found matches for each fixture. PDF.js text items contain
reversed words and missing spaces. For example سلام became مالس.

## Poppler finding

With Poppler 25.03.0 the two plain-text modes returned U+202B, the reversed
line payload, and U+202C. For سلام the source is 0633 0644 0627 0645, while
the returned sequence is 202B 0645 0627 0644 0633 202C. In the same PDF
the -bbox XML contains the source sequence. The XML path shows that the
text survives in these files, without establishing the accuracy of selection
geometry. This is evidence of an output-path difference. It does not establish
an ISO violation or the specific internal cause. Do not reverse stored Unicode
to accommodate one reader. Keep the plain-text failures open.

## Extension priorities

1. Hebrew with niqqud had the strongest transfer results. It requires RTL
   layout and mark placement but lacks Arabic contextual joining. Test final
   forms, cantillation, Hebrew punctuation, numbers and mixed Hebrew/English.
2. Persian shares Arabic joining. Test Persian kaf and yeh, ZWNJ and digits.
   pypdf reordered words in پژوهش و آموزش and یک کتاب خوب in both fonts.
3. Urdu in Naskh passed the pypdf sample. Nastaliq inserted extra spaces on
   four lines. Check diagonal joins, baseline shifts, overlaps and interword
   space before promoting the experimental path.
4. Untested candidates include Dari, Pashto, Arabic-script Sindhi, Shahmukhi
   Punjabi, Sorani Kurdish, Uyghur and Arabic-script Kashmiri. Each needs its
   own language tag, font coverage and a native-language corpus. Syriac and
   Thaana need independent script profiles. Bidirectional numbers, punctuation,
   paragraphs, wrapping and mixed-script runs remain outside this trial.

## Optimization opportunities after correctness

* The two-page Arabic phrases PDF is 35,828 bytes. Repeated 100-unit TJ steps
  occupy about 13,532 of 20,610 decoded page-stream bytes. Compression means
  this is not a prediction of file-size savings. Test fewer steps against
  pypdf's space inference, PDFium highlights and PDF.js extraction.
* Cache shaping per font, language, features and contextual word if profiling
  shows repeated shaping is expensive. Preserve distinct original spellings.
* Compare word compounds with the selective variant only after native reader
  checks pass. Do not merge different Unicode mappings that share ink.

## Reproduce

Follow README.md for Python and Poppler setup. Also install the static Regular
Noto Nastaliq Urdu, Sans Hebrew and Serif Hebrew TTFs alongside the Arabic fonts.
Use Node 24 with pdfjs-dist 6.5.438 and @napi-rs/canvas 1.2.1 installed where
pdfjs.mjs can import them. The Node harness uses PDF.js rendering, text items
and PDFFindController with minimal DOM stubs, not the Firefox application.

```sh
python demos/arabic/accuracy.py output
python demos/arabic/extensions.py output
node demos/arabic/pdfjs.mjs output/{short,phrases,Urdu,Persian,Hebrew}
python demos/arabic/reader_metrics.py output/{short,phrases,Urdu,Persian,Hebrew}
python demos/arabic/acrobat_kit.py output
```

Use accuracy.py with --strict for the Arabic gate. It remains red. Inspect
the newer engine reports separately. The extension fixtures are experimental
and do not change the public Arabic language validation rules.
