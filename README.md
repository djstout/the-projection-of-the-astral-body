<p align="center">
  <img src="artwork/cover.jpg" alt="Cover of the Reader's Edition: The Projection of the Astral Body, by Sylvan J. Muldoon and Hereward Carrington, 1929" width="260">
</p>

<h1 align="center">The Projection of the Astral Body</h1>

<p align="center">
  <em>by Sylvan J. Muldoon and Hereward Carrington (London: Rider &amp; Co., 1929)</em><br>
  A Reader's Edition for phones, e-readers and print
</p>

<p align="center">
  <a href="https://github.com/djstout/the-projection-of-the-astral-body/releases/latest/download/The.Projection.of.the.Astral.Body.epub"><b>Reader's Edition EPUB</b></a> ·
  <a href="https://github.com/djstout/the-projection-of-the-astral-body/releases/latest/download/The.Projection.of.the.Astral.Body.pdf"><b>Reader's Edition PDF</b></a><br>
  <a href="https://archive.org/download/1929MuldoonCarringtonTheProjectionOfTheAstralBody/1929__muldoon_carrington___the_projection_of_the_astral_body.pdf">Original book (PDF)</a> ·
  <a href="https://github.com/djstout/the-projection-of-the-astral-body/releases/tag/v1.0">What's in 1.0</a> ·
  <a href="https://github.com/djstout/the-projection-of-the-astral-body/releases">All releases</a>
</p>

---

*The Projection of the Astral Body* is Sylvan Muldoon's account of leaving his body, from his first experience at
the age of twelve to the methods he worked out for doing it at will, with a long introduction by the psychical
researcher Hereward Carrington. First published in 1929, it is one of the founding books on what is now called the
out-of-body experience. This edition rebuilds the first edition from a scan, so you can read it comfortably on a
phone or e-reader, or print it.

## Downloads

### The Reader's Edition

| | |
|---|---|
| [**EPUB**](https://github.com/djstout/the-projection-of-the-astral-body/releases/latest/download/The.Projection.of.the.Astral.Body.epub) | For a phone, tablet or e-reader: Apple Books, KOReader, Kobo, Moon+ Reader, ReadEra, Thorium and others. This is the edition at its best: footnotes pop up, and the contents, plates and index are a tap away. |
| [**PDF**](https://github.com/djstout/the-projection-of-the-astral-body/releases/latest/download/The.Projection.of.the.Astral.Body.pdf) | For a computer, or for printing: 396 pages at 6 × 9 inches, with every link working. |

### The original book

| | |
|---|---|
| [**PDF**](https://archive.org/download/1929MuldoonCarringtonTheProjectionOfTheAstralBody/1929__muldoon_carrington___the_projection_of_the_astral_body.pdf) | The 1929 first edition as scanned, page by page. Use it to check anything in this edition. |

It comes from the [Internet Archive's copy](https://archive.org/details/1929MuldoonCarringtonTheProjectionOfTheAstralBody).
The scan, and the AI OCR text this edition is built from (made with ScanRead.AI), are in [`original/`](original/).

## What the edition adds

- **All twelve plates.** The two portraits, the five pen-and-ink drawings of the phantom and its cord, the Ka, the
  Old Chinese print, the departure at death and the atomic structure of the astral body: cleaned from the scan, each
  kept on one page with its caption, and listed in a List of Illustrations that links to each one.
- **Footnotes that pop up.** All 48 of the book's footnotes, checked against the scan, link both ways: tap the
  number to read the note, and tap ↩ to go back.
- **A working index.** The book's index, with an A–Z bar, and each of its 304 page numbers jumps to that page.
- **The 1929 page numbers.** Each original page is marked, and "go to page" in your reader uses the printed
  numbers (front matter in Roman numerals), so you can cite the book or check the scan.
- **Clean text.** Line-end hyphens rejoined, running heads and page numbers taken out, quotation marks and dashes
  set properly, and the chapter titles in the book's own wording.
- **A layout that adapts.** Your reader's font, size and day, sepia and dark modes are respected.

## How accurate is it?

The text comes from an AI reading (OCR) of a scan of the first edition, made with ScanRead.AI, which reads clean
1920s type well. On top of it:

- 68 corrections checked against the scan live in `PROOFREADING` in `scripts/build_epub.py`, and all 48 footnotes
  are transcribed from the scan.
- [`proofreading/book-errors.md`](proofreading/book-errors.md) records 19 mistakes and inconsistencies in the 1929
  book itself (*noctual paralysis*, *Eusapia Paladino*, *Dr. Van Eedan*…), which this edition keeps as printed.
- [`proofreading/worklist.md`](proofreading/worklist.md), the automated check for broken hyphens, stray characters
  and similar OCR damage, is at none.

The text has not yet been compared word by word with a second reading of the scan, as the
[Stout & Allied Families](https://github.com/djstout/stout-and-allied-families) edition has, so an occasional
misread word may remain. Before you quote it, check the scan: every page is marked.

### Found a mistake?

[Open an issue](https://github.com/djstout/the-projection-of-the-astral-body/issues) with the page number, what the
edition says, and what the scan says. Corrections confirmed against the scan go into the next release.
[`docs/proofreading.md`](docs/proofreading.md) explains how they're recorded.

## Building it yourself

Everything is built from the ScanRead.AI OCR file in `original/`, which is never edited. All corrections live in the
scripts, so every change to the text can be traced.

You'll need Python 3. The EPUB needs nothing else. The PDF needs [WeasyPrint](https://weasyprint.org), and checking
needs [EPUBCheck](https://www.w3.org/publishing/epubcheck/).

```sh
python3 scripts/build_epub.py       # the EPUB, in a few seconds
python3 scripts/check_epub.py       # should report 0 XML errors and 0 broken links
python3 scripts/build_pdf.py        # the PDF (brew install weasyprint)
python3 scripts/find_ocr_errors.py  # the proofreading worklist
epubcheck "build/The Projection of the Astral Body.epub"   # the official validator (brew install epubcheck)
```

### What's where

```
original/        the 1929 scan, the page-by-page PDF given to ScanRead.AI, and its OCR text, as received
artwork/         the cover and the 12 plates, named by book page (p052-…)
scripts/
  build_epub.py      turns the OCR into the EPUB: every correction and footnote is here
  build_pdf.py       typesets the EPUB as a PDF
  check_epub.py      checks a build and counts known problems
  find_ocr_errors.py the proofreading worklist
proofreading/    the worklist and the book's own mistakes
docs/            how it all works
build/           the EPUB (the PDF is attached to releases instead)
```

### Documentation

| | |
|---|---|
| [How the build works](docs/how-the-build-works.md) | Each step from OCR to EPUB, and how to change things |
| [Proofreading](docs/proofreading.md) | Checking the text against the scan and recording a fix |
| [Checking a build](docs/checking-the-book.md) | The checks, and the numbers to expect |
| [Known issues](docs/known-issues.md) | What's still imperfect, and the copyright findings |

## Copyright and sources

The book was published in 1929, so it has been in the public domain in the United States since 1 January 2025.
Elsewhere it may not be: Sylvan Muldoon died in 1969, so in countries where copyright lasts 70 years after the
author's death, including the UK and the EU, it stays in copyright until the end of 2039.
[docs/known-issues.md](docs/known-issues.md#copyright) has the details. Later editions and their new prefaces are
not part of this project.

The scan comes from the [Internet Archive](https://archive.org/details/1929MuldoonCarringtonTheProjectionOfTheAstralBody):
an August 1929 Rider & Co. printing of the first edition, with all twelve plates.
