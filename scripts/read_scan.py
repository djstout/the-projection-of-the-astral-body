#!/usr/bin/env python3
"""Make two independent readings of the 1929 scan, to check the main OCR against.

    python3 scripts/read_scan.py              # every page that has no reading yet
    python3 scripts/read_scan.py 12 120-130   # these pages of the text-for-OCR PDF (again)

For each page of original/…text for OCR.pdf (body page N is PDF page N + 35) it writes
    proofreading/readings/scan-text/NNN.txt   the scan's own text layer (OmniPage, made when it was scanned)
    proofreading/readings/vision/NNN.txt      Apple Vision's reading of the page image at 300 dpi

A word all three readings agree on is almost certainly what the page prints; where they differ, look at the scan.
Needs poppler (pdftotext, pdftoppm) and macOS with Xcode's command-line tools: scripts/tools/vision_ocr.swift is
compiled on first use.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "original" / "The Projection of the Astral Body (1929) - text for OCR.pdf"
OUT = ROOT / "proofreading" / "readings"
HELPER_SRC = ROOT / "scripts" / "tools" / "vision_ocr.swift"


def page_count():
    info = subprocess.run(["pdfinfo", str(PDF)], capture_output=True, text=True, check=True).stdout
    return int(next(l.split()[-1] for l in info.splitlines() if l.startswith("Pages:")))


def parse_pages(args, last):
    if not args:
        return list(range(1, last + 1))
    pages = []
    for a in args:
        lo, _, hi = a.partition("-")
        pages += range(int(lo), int(hi or lo) + 1)
    return pages


def main():
    pages = parse_pages(sys.argv[1:], page_count())
    redo = bool(sys.argv[1:])
    for kind in ("scan-text", "vision"):
        (OUT / kind).mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        exe = None
        for n, p in enumerate(pages, 1):
            out_tx, out_vi = OUT / "scan-text" / f"{p:03d}.txt", OUT / "vision" / f"{p:03d}.txt"
            if redo or not out_tx.exists():
                text = subprocess.run(["pdftotext", "-f", str(p), "-l", str(p), str(PDF), "-"],
                                      capture_output=True, text=True, check=True).stdout
                out_tx.write_text(text.replace("\f", ""), encoding="utf-8")
            if redo or not out_vi.exists():
                if exe is None:
                    exe = Path(tmp) / "vision_ocr"
                    subprocess.run(["swiftc", "-O", str(HELPER_SRC), "-o", str(exe)], check=True)
                base = Path(tmp) / "page"
                subprocess.run(["pdftoppm", "-f", str(p), "-l", str(p), "-r", "300", "-gray", "-png", "-singlefile",
                                str(PDF), str(base)], check=True)
                out = subprocess.run([str(exe), f"{base}.png"], capture_output=True, text=True, check=True).stdout
                if "FAILED" in out.splitlines()[0]:
                    sys.exit(f"Vision could not read PDF page {p}")
                out_vi.write_text("\n".join(out.splitlines()[1:]) + "\n", encoding="utf-8")   # drop the "== file" line
            if n % 25 == 0 or n == len(pages):
                print(f"{n}/{len(pages)} pages", flush=True)


if __name__ == "__main__":
    main()
