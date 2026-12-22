# How the build works

`scripts/build_epub.py` turns the ScanRead.AI OCR text into the EPUB in one pass. Nothing in `original/` is ever
edited: every correction is written into the script, so each change to the text can be traced and undone.

## The sources

- `original/The Projection of the Astral Body (1929) - scan.pdf` — the Internet Archive scan of the 1929 first
  edition, 347 pages, including duplicated front pages and blank plate backs.
- `original/The Projection of the Astral Body (1929) - text for OCR.pdf` — the 277 text pages cut from the scan and
  given to ScanRead.AI, without the duplicates, plates and blanks. **The OCR's page numbers are this file's pages**:
  front matter is OCR pages 1–35, and for the body, OCR page = printed page + 35.
- `original/The Projection of the Astral Body (1929) - OCR.md` — ScanRead.AI's output, one `<!-- Page N -->`
  marker per OCR page.
- `artwork/` — the cover, and the twelve plates cleaned from the scan, named by the page they face.

## The steps

1. **Read the OCR into pages** (`load_pages`) and apply the corrections in `PROOFREADING`: each is
   `(OCR page, wrong text, right text)`, and the wrong text must appear exactly once on that page, or the build
   stops. `PROOFREADING_MULTI` is the same for text that appears a known number of times.
2. **Clean each page** (`parse_page_blocks`): drop running heads and page numbers, rejoin words hyphenated at line
   ends (keeping real compounds such as *sub-conscious* and *cord-activity*), set quotation marks and dashes, and
   sort lines into paragraphs, headings, quotations and scene breaks.
3. **Footnotes.** The OCR's footnotes are unreliable, so all 48 are transcribed from the scan into `FOOTNOTES`,
   keyed by `(OCR page, note number)`. A `[FN:page:n]` marker in the text (put there by a `PROOFREADING` fix where
   the OCR lost it) places the reference.
4. **Chapters.** `CHAPTERS` gives each part of the book its first and last OCR page, title and byline: the
   Preface, Carrington's Introduction, the Extracts from Muldoon's Letters, Chapters I–XVI, and the Index.
5. **Plates.** `PLATES` places each of the twelve plates at the page it faces, with its title, caption and a
   description for screen readers.
6. **Page markers.** Every printed page gets an anchor (`p12`, `pxiv`) and an entry in the EPUB's page list, so
   "go to page" uses the 1929 numbers. `ROMAN_MAP` gives the front matter's Roman numerals.
7. **The index** (OCR pages 274–277, printed pp. 239–242) is rebuilt with an A–Z bar, and every page number
   becomes a link to that page.
8. **Package** the EPUB 3 file: title page, contents, list of illustrations, chapters, index, navigation and the
   stylesheet.

`scripts/build_pdf.py` then typesets the built EPUB as a 6 × 9 inch PDF with WeasyPrint, so the two always match.

## Changing things

- **A misread word:** add `(OCR page, wrong, right)` to `PROOFREADING`, with enough context to be unique on the page.
  [proofreading.md](proofreading.md) explains how to check it first.
- **A footnote:** edit its text in `FOOTNOTES`.
- **A plate caption or description:** edit `PLATES`.
- Then rebuild and check: see [checking-the-book.md](checking-the-book.md).
