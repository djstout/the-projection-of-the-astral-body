#!/usr/bin/env python3
"""Measure how much each word on each page of the scan leans, to find the italics the OCR lost.

    python3 scripts/read_slant.py            # every page
    python3 scripts/read_slant.py 120 140    # some pages of the text-for-OCR PDF

Apple Vision finds each word's box on the page image (the text-for-OCR PDF at 300 dpi) (scripts/tools/vision_words.swift, compiled on
first use). The word is then un-sheared by italic angles: italic letters lean about 12°, so un-shearing makes their
strokes stand straighter and the column profile of the ink sharper. The score is the best sharpness un-sheared over
the sharpness as printed: about 0.9 for upright type, over 1.1 for italic.

Writes proofreading/readings/slant/NNN.txt: one line per word, "score<TAB>line<TAB>word". find_italics.py turns these
into the list of italic phrases the build uses. Needs the page images, macOS with Xcode's command-line tools,
poppler (pdftoppm) and Pillow, like read_scan.py.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "original" / "The Projection of the Astral Body (1929) - text for OCR.pdf"
HELPER_SRC = ROOT / "scripts" / "tools" / "vision_words.swift"
OUT = ROOT / "proofreading" / "readings" / "slant"
SHEARS = (0.15, 0.2, 0.25, 0.3)


def column_sharpness(img):
    cols = list(img.resize((img.width, 1), Image.BOX).get_flattened_data())
    s = sum(cols)
    return sum(v * v for v in cols) / (s * s) * len(cols) if s else 0


def slant_score(page, box):
    x0, y0, x1, y1 = box
    word = page.crop((x0 - 4, y0, x1 + 4, y1)).point(lambda v: 255 if v < 128 else 0)
    w, h = word.size
    if h < 10 or w < 10:
        return None
    base = Image.new("L", (w + 2 * h, h), 0)
    base.paste(word, (h, 0))
    upright = column_sharpness(base)
    if not upright:
        return None
    leaning = max(column_sharpness(base.transform(base.size, Image.AFFINE, (1, -a, a * h / 2, 0, 1, 0),
                                                  resample=Image.NEAREST)) for a in SHEARS)
    return leaning / upright


def main():
    args = [int(a) for a in sys.argv[1:]]
    OUT.mkdir(parents=True, exist_ok=True)
    info = subprocess.run(["pdfinfo", str(PDF)], capture_output=True, text=True, check=True).stdout
    pages = int(next(l.split()[-1] for l in info.splitlines() if l.startswith("Pages:")))
    first, last = (args + [1, pages])[:2] if len(args) != 1 else (args[0], args[0])
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        exe = tmp / "vision_words"
        subprocess.run(["swiftc", "-O", str(HELPER_SRC), "-o", str(exe)], check=True, capture_output=True)
        for pdf in range(first, last + 1):
            png = tmp / "page.png"
            subprocess.run(["pdftoppm", "-f", str(pdf), "-l", str(pdf), "-r", "300", "-gray", "-png", "-singlefile",
                            str(PDF), str(tmp / "page")], check=True)
            rows = subprocess.run([str(exe), str(png)], capture_output=True, text=True, check=True).stdout.splitlines()
            page = Image.open(png).convert("L")
            out = []
            for r in rows[1:]:
                line, x0, y0, x1, y1, word = r.split("\t", 5)
                sc = slant_score(page, (int(x0), int(y0), int(x1), int(y1)))
                out.append(f"{sc:.2f}\t{line}\t{word}" if sc else f"-\t{line}\t{word}")
            (OUT / f"{pdf:03d}.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
            print(f"page {pdf}: {len(out)} words", flush=True)


if __name__ == "__main__":
    main()
