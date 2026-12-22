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
  [`proofreading/book-errors.md`](../proofreading/book-errors.md) so it isn't checked again. The edition corrects
  a misprint only where it is plainly the typesetter's slip and would mislead (one footnote's *crpyto-conscious*).
- **A footnote is wrong:** fix its text in `FOOTNOTES`.

## 3. Rebuild and check

```sh
python3 scripts/build_epub.py
python3 scripts/check_epub.py
python3 scripts/find_ocr_errors.py
```

## The worklist

`scripts/find_ocr_errors.py` writes [`proofreading/worklist.md`](../proofreading/worklist.md): words still broken by
a hyphen, characters that don't belong in 1929 type, missing spaces after punctuation, and stray capitals. It is at
none. It finds damage, not misreadings: a wrong word that is still a real word passes it.
