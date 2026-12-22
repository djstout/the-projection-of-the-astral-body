# Proofreading

The OCR is good, but not perfect. This is how a suspected mistake is checked and fixed.

## 1. Find the page

Every page of the edition carries its 1929 page number. The scan, `original/…scan.pdf`, has extra pages (front
pages scanned twice, plates and their blank backs), so the quickest way to the right page is the page-by-page
`original/…text for OCR.pdf`: there, body page *N* is PDF page *N* + 35. Front matter is in its first 35 pages.

## 2. Look at the scan

Read the line in the scan at a good zoom. Then decide:

- **The OCR misread it.** Add a correction to `PROOFREADING` in `scripts/build_epub.py`:

  ```python
  (OCR page, "the text as the OCR has it", "the text as the book prints it"),
  ```

  Give enough of the line for the wrong text to be unique on its OCR page; the build stops if it isn't found exactly
  once. Group fixes by page, with a short comment where the reason isn't obvious.
- **The book itself is wrong** (a misprint, or a name spelled two ways): leave it as printed, and add a row to
  [`proofreading/book-errors.md`](../proofreading/book-errors.md) so it isn't checked again. Where the OCR quietly
  corrected a misprint, put it back in `MISPRINTS` (`KEEP_MISPRINTS = False` corrects them all).
- **A footnote is wrong:** fix its text in `FOOTNOTES`.

## 3. Rebuild and check

```sh
python3 scripts/build_epub.py
python3 scripts/check_epub.py
python3 scripts/find_ocr_errors.py
python3 scripts/compare_scan.py
```

## The comparison with the scan

`scripts/compare_scan.py` writes [`proofreading/comparison.md`](../proofreading/comparison.md). It sets each page of
the edition beside two further readings of the same scan page, made by `scripts/read_scan.py`: the scan's own text
layer and Apple Vision. It lists the words both readings agree on and the edition doesn't, the words both have and
the edition lacks, and the words neither has. Two OCRs rarely make the same mistake, so these are usually the
edition's. Check each on the scan: fix the edition in `PROOFREADING`, or, when the edition is right, add a row
`Reading: word, p. N` to `proofreading/book-errors.md` so it isn't listed again. It is at none.

## Italics

`scripts/read_slant.py` measures how much each word on the scan leans; `scripts/find_italics.py` turns that into
[`proofreading/italics.md`](../proofreading/italics.md), the phrases the build sets in italics. Mark a wrong row
`drop` in its last column and add a missed one marked `keep`: a rerun remembers both.

## The worklist

`scripts/find_ocr_errors.py` writes [`proofreading/worklist.md`](../proofreading/worklist.md): words still broken by
a hyphen, characters that don't belong in 1929 type, missing spaces after punctuation, and stray capitals. It is at
none. It finds damage, not misreadings: a wrong word that is still a real word passes it.
