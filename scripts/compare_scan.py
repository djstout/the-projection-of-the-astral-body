#!/usr/bin/env python3
"""Compare the edition with two independent readings of the scan, word by word, and write proofreading/comparison.md.

    python3 scripts/compare_scan.py

The edition's text comes from the built EPUB, so the worklist checks what readers get, after the build's own
changes. The readings are the scan's own text layer (OmniPage) and Apple Vision (proofreading/readings/, made by
read_scan.py). Each printed page of the edition is aligned with each reading; a word is listed when

  - both readings agree with each other and not with the edition ("Both readings disagree"), or
  - both readings have words at the same place that the edition lacks ("Missing from the edition"), or
  - neither reading has the edition's word ("Only in the edition").

Two OCRs rarely make the same mistake, so the first two kinds are usually the edition's mistakes. Settled cases go
into proofreading/book-errors.md as "Reading:" rows, with the page and the word, and are not listed again.
"""
import html
import re
import sys
import zipfile
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EPUB = ROOT / "build" / "The Projection of the Astral Body.epub"
READINGS = ROOT / "proofreading" / "readings"
OUT = ROOT / "proofreading" / "comparison.md"
sys.path.insert(0, str(ROOT / "scripts"))
from build_epub import ROMAN_TO_OCR  # noqa: E402


def ocr_page(label):
    """The page of the text-for-OCR PDF a printed page is on: body page N is N + 35."""
    return ROMAN_TO_OCR.get(label, int(label) + 35 if label.isdigit() else None)


SETTLED = ROOT / "proofreading" / "book-errors.md"


def norm_word(w):
    w = w.lower().replace("’", "'").replace("‘", "'")
    w = re.sub(r"^'+|'+$", "", w)
    return w


def tokens(text):
    """Words, case and punctuation ignored. Hyphens are dropped, so "enor-/mous" and "sought-for" compare equal
    whichever way a line end split them."""
    text = text.replace("′", "'").replace("″", "''")
    text = re.sub(r"-\s*\n\s*", "", text)          # line-end hyphens in the readings
    text = re.sub(r"(?<=\w)-(?=\w)", "", text)
    return [norm_word(w) for w in re.findall(r"[A-Za-z0-9]+(?:['’][A-Za-z]+)*", text) if norm_word(w)]


# ---------------------------------------------------------------------------------------------------------------
# The edition, page by page
# ---------------------------------------------------------------------------------------------------------------

def edition_pages():
    z = zipfile.ZipFile(EPUB)
    opf = z.read("OEBPS/package.opf").decode()
    items = dict(re.findall(r'<item id="([^"]+)" href="([^"]+)"', opf))
    spine = [items[i] for i in re.findall(r'<itemref idref="([^"]+)"', opf)]
    pages = defaultdict(str)
    for f in spine:
        if "index" in f:
            continue                                  # the index is checked by its links
        x = z.read(f"OEBPS/{f}").decode()
        x = x[x.find("<body"):]
        notes = dict(re.findall(r'<aside class="footnote"[^>]*id="([^"]+)">(.*?)</aside>', x, flags=re.S))
        x = re.sub(r'<section class="footnotes".*?</section>', "", x, flags=re.S)
        x = re.sub(r'<p class="(readers-note|colophon-note|chapter-kicker)[^"]*">(.*?)</p>',
                   lambda m: "".join(re.findall(r'<span class="pb"[^>]*></span>', m.group(2))), x, flags=re.S)
        x = re.sub(r'<div class="figure".*?</div>',                     # plates are on pages of their own
                   lambda m: "".join(re.findall(r'<span class="pb"[^>]*></span>', m.group(0))), x, flags=re.S)
        x = re.sub(r'<span class="fn-num">.*?</span>', "", x)
        parts = re.split(r'<span class="pb" id="p([^"]+)"[^>]*></span>', x)
        for k in range(1, len(parts), 2):
            body = parts[k + 1]
            for target in re.findall(r'<a class="fn-ref"[^>]*href="#([^"]+)"', body):   # a note is printed on the
                if target in notes:                                                     # page of its marker
                    pages["foot " + parts[k]] += "\n" + re.sub(r'<span class="fn-num">.*?</span>', "", notes[target])
            body = re.sub(r'<a class="fn-ref"[^>]*>.*?</a>', "", body)
            pages[parts[k]] += "\n" + body
    out = {}
    for label in [l for l in pages if not l.startswith("foot ")]:
        out[label] = html.unescape(re.sub(r"<[^>]+>", " ", pages[label] + "\n" + pages.get("foot " + label, "")))
    return out


# ---------------------------------------------------------------------------------------------------------------
# The readings
# ---------------------------------------------------------------------------------------------------------------

# a running head: the page number and "THE PROJECTION OF THE ASTRAL BODY", or a chapter title in capitals
HEAD = re.compile(r"^\s*[\d\]IlO]{0,3}[.:]?\s*[A-Z][A-Z’'\"“”?.,:;\- ]+[\s\d\]IlO]*$|^\s*\d{1,3}\s*$")
LIBRARY = re.compile(r"^$")


def reading(kind, pdf):
    f = READINGS / kind / f"{pdf:03d}.txt"
    if not f.exists():
        return ""
    lines = f.read_text(encoding="utf-8").splitlines()
    out = []
    for i, l in enumerate(lines):
        s = l.strip()
        letters = re.sub(r"[^A-Za-z]", "", s)
        title = i > 0 and re.fullmatch(r"CHAPTER [IVXL]+", lines[0].strip())   # a chapter's title, under its number
        if i < 2 and not title and (HEAD.match(s) or (letters and sum(c.isupper() for c in letters) > 0.75 * len(letters)
                                         and re.search(r"(^[\d\]IlO>]{1,4}\b|\b[\d\]IlO]{1,3}\.?$)", s))):
            continue                                  # running head and page number
        if LIBRARY.search(s) or re.fullmatch(r"(CHAPTER [IVXL]+|[*•%.\s]+)", s):
            continue                                  # the library's stamp, and the chapter number
        out.append(l)
    return "\n".join(out)


def align(ed, rd):
    """For each edition word: the reading's word at that place, "" if the reading has none, None if unclear.
    Also the words the reading has before each edition word that the edition lacks."""
    mapped = [None] * len(ed)
    inserted = defaultdict(list)
    for op, i1, i2, j1, j2 in SequenceMatcher(None, ed, rd, autojunk=False).get_opcodes():
        if op == "equal" or (op == "replace" and i2 - i1 == j2 - j1):
            for k in range(i2 - i1):
                mapped[i1 + k] = rd[j1 + k]
        elif op == "delete":
            for k in range(i1, i2):
                mapped[k] = ""
        elif op == "insert":
            inserted[i1] += rd[j1:j2]
    return mapped, inserted


# ---------------------------------------------------------------------------------------------------------------

def settled():
    """(page, word) pairs already checked: "Reading: word, p. N" rows in book-errors.md."""
    out = set()
    if SETTLED.exists():
        for word, page in re.findall(r"Reading: `?([^`,|]+?)`?, p\. ([0-9ivx]+)", SETTLED.read_text(encoding="utf-8")):
            out.add((page, norm_word(word.strip())))
    return out


OLDSTYLE = str.maketrans("ilo", "110")

# Footnotes that run on to the foot of the next page. The edition gives each note whole, on the page its marker is on,
# so the end of the note is "only in the edition" there and "missing" from the next page: long runs on these pages
# are not listed.
CONTINUED = {87, 104, 116}
# Tables, which the readings take column by column; checked by hand against the scan.
TABLES = set()


def context(ed, i, n=5):
    return " ".join(ed[max(0, i - n):i]) + " **" + " ".join(ed[i:i + 1]) + "** " + " ".join(ed[i + 1:i + 1 + n])


def main():
    if not EPUB.exists():
        sys.exit("Build the EPUB first: python3 scripts/build_epub.py")
    pages = edition_pages()
    done = settled()
    disagree, missing, only = [], [], []
    for label in pages:
        pdf = ocr_page(label)
        if pdf is None:
            continue
        ed = tokens(pages[label])
        a, b = tokens(reading("scan-text", pdf)), tokens(reading("vision", pdf))
        if not ed or not a or not b:
            continue
        ma, ia = align(ed, a)
        mb, ib = align(ed, b)
        where = f"p. {label} (scan {pdf})"
        run = [0] * len(ed)                               # length of the run of words neither reading has
        for i in range(len(ed)):
            if ma[i] == "" and mb[i] == "":
                run[i] = run[i - 1] + 1 if i else 1
        for i in range(len(ed) - 2, -1, -1):
            if run[i] and run[i + 1]:
                run[i] = run[i + 1]
        for i, w in enumerate(ed):
            x, y = ma[i], mb[i]
            if (pdf in CONTINUED and run[i] >= 8) or pdf in TABLES:
                continue
            if (label, w) in done:
                continue
            if w.isdigit() and x and x.translate(OLDSTYLE) == w:
                continue                                  # the readings take old-style figures for letters (i2, ioi)
            if x and y and x == y and x != w and not (x.startswith(w) and re.fullmatch(r"[0-9il]+", x[len(w):])):
                disagree.append((where, w, x, context(ed, i)))
            elif x == "" and y == "" and not w.isdigit() and w != "fig":    # captions: the readings garble "FIG."
                only.append((where, w, context(ed, i)))
        for i in sorted(set(ia) & set(ib)):
            common = [w for w in ia[i] if w in ib[i] and not re.fullmatch(r"[0-9il]+|[a-z]", w)]   # single letters: labels in a figure
            if (pdf - 1 in CONTINUED and len(common) >= 8) or pdf in TABLES:
                continue
            moved = len(common) >= 4 and " ".join(common) in " ".join(ed)     # set elsewhere on the page, as a title
            if common and not moved and not all((label, w) in done for w in common):
                missing.append((where, " ".join(common), context(ed, i) if i < len(ed) else "(end of page)"))

    lines = ["# Comparison with the scan", "",
             "Written by `scripts/compare_scan.py`: the edition compared word by word with two other readings of "
             "the scan (the scan's own text layer and Apple Vision). Check each against the scan. Fix the edition's "
             "mistakes in `PROOFREADING` in `scripts/build_epub.py`; record a reading that is right as printed in "
             "`proofreading/book-errors.md` as `Reading: word, p. N`.", "",
             f"- Both readings disagree with the edition: **{len(disagree)}**",
             f"- Missing from the edition: **{len(missing)}**",
             f"- Only in the edition: **{len(only)}**", ""]
    lines += [f"## Both readings disagree with the edition ({len(disagree)})", ""]
    lines += [f"- {p}: edition `{w}`, readings `{x}` — {c}" for p, w, x, c in disagree] or ["_None._"]
    lines += ["", f"## Missing from the edition ({len(missing)})", ""]
    lines += [f"- {p}: readings have `{w}` before — {c}" for p, w, c in missing] or ["_None._"]
    lines += ["", f"## Only in the edition ({len(only)})", ""]
    lines += [f"- {p}: `{w}` — {c}" for p, w, c in only] or ["_None._"]
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {OUT.relative_to(ROOT)}: {len(disagree)} disagreements, {len(missing)} missing, {len(only)} only in the edition")


if __name__ == "__main__":
    main()
