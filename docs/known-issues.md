# Known issues

What the edition may still get wrong, and why.

## Misread words

The text is an AI OCR of the scan, compared word by word with two further readings of the same scan (its own
text layer and Apple Vision); every disagreement was checked on the scan and the comparison is at none. A word all
three readings misread in the same way could still remain. Quote from the scan.

## Italics

The OCR lost the book's italics. They were found again from the slant of each word on the scan
(`scripts/read_slant.py`, `scripts/find_italics.py`); a sample checked on the scan was right, but an odd word may be
italic that shouldn't be, or the reverse. The footnotes are transcribed by hand and keep their own italics.

## The book's own mistakes

The 1929 book spells some names two ways and has a few misprints. The edition keeps them as printed; they are
listed in [`proofreading/book-errors.md`](../proofreading/book-errors.md).

## Plates

The plates are cleaned photographs of the printed halftones and drawings, not redrawn. Fine detail lost in the
1929 printing or the scan can't be recovered.

## Copyright

*The Projection of the Astral Body* was first published in 1929 by Rider & Co., London. Works published in 1929
entered the US public domain on 1 January 2025, so in the United States the book, its introduction and its plates
are free to copy and adapt.

Outside the US the term usually depends on when the authors died. Hereward Carrington died in 1958 and Sylvan
Muldoon in 1969. Where copyright lasts 70 years after death, including the UK and the EU, Carrington's work is
protected until the end of 2028 and Muldoon's until the end of 2039. Readers there should check their own law
before copying or sharing this edition.

Later editions, with new prefaces and revisions, are not part of this project.
