# Arabic PDF text preservation proposal

Status: [Arabic-only word PoC](demos/arabic/README.md) available. Paragraph bidi and Urdu remain pending.

## Acceptance criteria

For a supported font, reader and input, preserve both the shaped appearance and
the original logical Unicode sequence. Treat storage, extraction, selection,
search and accessible reading order as separate tests. Never silently drop
unsupported characters. No guarantee applies to readers that reconstruct text
from geometry or ignore replacement text.

The existing Arabic probe illustrates the risk. With العَرَبِيَّة the stock
shaped PDF returned presentation forms and private codes. The left-to-right
Indic experiment broke joining and extraction order. A direction switch alone
does not establish how a reader will recover the source.

## Proposed first experiment

1. Retain the untouched paragraph with source offsets. Use a Unicode bidi
   implementation such as ICU (UAX #9) to determine embedding levels and line
   runs. Resolve script, language and font without splitting joining sequences.
   Preserve digits, isolates, controls, spaces and combining mark order.
2. Shape complete contextual runs with HarfBuzz, Arabic script, language ar
   and direction from the resolved level. Use the original context at run
   boundaries and reshape after line breaking. Map each distinct cluster start
   to the next greater source offset, even when output clusters descend.
   Retain glyph IDs, advance and signed offsets. Keep logical and visual indices
   separate. Never reverse a string or convert the source to presentation forms.
3. Start with native positioned glyphs in a subset font. Assign CIDs by glyph
   and source mapping, with explicit CIDToGIDMap when IDs differ. Emit the
   logical Unicode sequence in ToUnicode for unambiguous single-glyph clusters.
   For a multi-glyph or reordered run, enclose all its drawing operators in
   one marked-content span with ActualText equal to the exact logical substring
   in UTF-16BE with BOM. Avoid assigning the entire sequence to each glyph.
   Place spans in logical content order at resolved visual positions. Compare
   span boundaries at cluster, run and line granularity for selection quality.
4. In a second prototype, reuse the compound builder for full contextual
   clusters. Keep visible outlines at their shaped positions. Test logical
   character mappings with explicit positions for invisible carriers. Compare
   against step 3 with readers that ignore ActualText. Check for duplicate
   suppression, unwanted inserted spaces, reversed output and broken cursive
   connections. Do not use a second hidden text layer.
5. For tagged output, associate marked content with structure elements in
   logical order and set language metadata. Validate with a screen reader.
   If a target reader drops controls or reorders content, record that limitation
   rather than accepting normalized output as exact. Where byte-exact archival
   recovery is required, consider an optional embedded UTF-8 source with a
   checksum and explicit consent. This is separate from searchable PDF text.

## Test gate before expanding to Urdu

Use Noto Naskh Arabic and Noto Sans Arabic. Begin with سلام, لا, لَا,
العَرَبِيَّة, combining marks in both input orders, repeated diacritics,
tatweel, ZWJ and ZWNJ. Add Arabic and European digits, decimal separators,
paired brackets, English and Telugu runs, bidi isolates and wrapped paragraphs.
Verify joining against a reference renderer. Compare raw code points, including
controls and combining marks, with MuPDF, Poppler raw and layout, PDF.js and
Acrobat copy/paste. Test exact search and partial word selection separately.
Report failures by font, reader, and example. Select an approach only after
these measurements. Urdu Nastaliq needs a separate positioning and overlap
suite because of diagonal stacking and contextual ligatures.
