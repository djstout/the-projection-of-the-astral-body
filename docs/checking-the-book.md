# Checking a build

Run these after every change:

```sh
python3 scripts/build_epub.py
python3 scripts/check_epub.py
python3 scripts/find_ocr_errors.py
python3 scripts/compare_scan.py
epubcheck "build/The Projection of the Astral Body.epub"
```

## What `check_epub.py` checks, and the numbers to expect

| Check | Expect |
|---|---|
| mimetype first and stored | yes |
| XML errors | 0 |
| broken internal links | 0 |
| plates embedded | 12 |
| footnotes paired | 48 (refs=48) |
| page-break anchors | 271 |
| index clickable links | 304 |

It also counts leftovers that should never reach the EPUB, all expected to be 0: raw LaTeX from the OCR, unplaced
footnote markers, images still pointing at the web, running heads, quotation marks glued to words, digits that
should have been footnote numbers, table pipes, images nothing uses, and footnote references or notes without their
partner. `python3 scripts/check_epub.py --show <name>` lists the cases of one of them.

## EPUBCheck

[EPUBCheck](https://www.w3.org/publishing/epubcheck/), the official validator, should report
`0 fatals / 0 errors / 0 warnings`.

## By eye

Before a release, open the EPUB in at least one e-ink reader (KOReader) and one phone app (Apple Books), in light
and dark mode: the plates should keep their captions on the same screen, footnotes should pop up, and the index
links should land on the right page.
