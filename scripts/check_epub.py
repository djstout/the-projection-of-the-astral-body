#!/usr/bin/env python3
"""Verify the built EPUB for structural validity, link integrity, footnotes,
plates, and leftover raw OCR artifacts.

Usage:
    python3 scripts/check_epub.py
    python3 scripts/check_epub.py --show broken_hyphen
"""
from __future__ import annotations

import html
import posixpath
import re
import sys
import zipfile

REPO = "https://github.com/djstout/the-projection-of-the-astral-body"
from pathlib import Path
from xml.dom import minidom

DEFAULT = Path(__file__).resolve().parent.parent / "build" / "The Projection of the Astral Body.epub"


def plain_text(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def main() -> int:
    args = sys.argv[1:]
    show = None
    if "--show" in args:
        i = args.index("--show")
        show = args[i + 1]
        del args[i:i + 2]
    epub = Path(args[0]) if args else DEFAULT

    z = zipfile.ZipFile(epub)
    names = z.namelist()
    files = {n: z.read(n).decode("utf-8") for n in names if n.endswith((".xhtml", ".opf", ".ncx"))}
    chapters = "\n".join(t for n, t in files.items() if "/ch" in n or n.endswith("/title.xhtml"))

    # 1. Structure: mimetype, XML well-formedness, internal links & images
    ok_mimetype = names[0] == "mimetype" and z.getinfo("mimetype").compress_type == zipfile.ZIP_STORED
    ids: dict[str, set[str]] = {}
    xml_errors = 0
    for n, t in files.items():
        try:
            d = minidom.parseString(t.encode("utf-8"))
            ids[n] = {e.getAttribute("id") for e in d.getElementsByTagName("*") if e.getAttribute("id")}
        except Exception as e:
            xml_errors += 1
            print(f"  XML error in {n}: {e}")

    broken: list[tuple[str, str]] = []
    referenced_images: set[str] = set()
    for n, t in files.items():
        if not n.endswith(".xhtml"):
            continue
        for ref in re.findall(r'\b(?:href|src|xlink:href)="([^"]+)"', t):
            if ref == REPO:                    # the edition's one outside link, to its own repository
                continue
            if ref.startswith(("http:", "https:", "mailto:")):
                broken.append((n, ref))
                continue
            path, _, frag = ref.partition("#")
            target = posixpath.normpath(posixpath.join(posixpath.dirname(n), path)) if path else n
            if target.startswith("OEBPS/images/"):
                referenced_images.add(target)
            if target not in names or (frag and frag not in ids.get(target, set())):
                broken.append((n, ref))

    all_images = {n for n in names if n.startswith("OEBPS/images/")}
    unreferenced_images = sorted(all_images - referenced_images)

    # 2. Footnote pairing check
    fn_refs = re.findall(r'id="fnref-([^"]+)"', chapters)
    fn_notes = re.findall(r'id="fn-([^"]+)"', chapters)
    orphan_fn_refs = sorted(set(fn_refs) - set(fn_notes))
    orphan_fn_notes = sorted(set(fn_notes) - set(fn_refs))

    # 3. Leftover OCR artifacts check
    paras = [p for _, p in re.findall(r"<(p|h2)\b[^>]*>(.*?)</\1>", chapters, re.S)]
    problems: dict[str, list[str]] = {
        "raw_latex": [plain_text(p) for p in paras if "$" in plain_text(p)],
        "raw_fn_token": [plain_text(p) for p in paras if "[FN:" in p or "[PB:" in p or "[PAGE:" in p],
        "external_img": [p for p in re.findall(r"<img\b[^>]*>", chapters) if "http" in p],
        "running_header": [
            plain_text(p) for p in paras
            if re.fullmatch(
                r"(?:\d+\s+)?THE PROJECTION OF THE ASTRAL BODY(?:\s+\d+)?|"
                r"(?:[ivxlc]+\s+)?EXTRACTS FROM MR\.\s*MULDOON[’']S LETTERS(?:\s+[ivxlc]+)?",
                plain_text(p), re.I,
            )
        ],
        "glued_quotes": [
            plain_text(p) for p in paras
            if re.search(r"[a-z][“”][a-z]|^”", plain_text(p), re.I)
        ],
        "trailing_digit_sup": [
            plain_text(p) for p in paras
            if re.search(r'[.!?:”"\'\)][12](?:\s|$)', plain_text(p))
            and not re.search(r"No\.\s*1|Exp\.|Anamnesis Edition \d", plain_text(p))
        ],
        "pipe_char": [plain_text(p) for p in paras if "|" in plain_text(p)],
        "unreferenced_images": unreferenced_images,
        "orphan_fn_refs": orphan_fn_refs,
        "orphan_fn_notes": orphan_fn_notes,
    }

    idx_links = files.get("OEBPS/ch20_index.xhtml", "").count('class="idx-link"')
    plates_count = chapters.count('class="figure"')
    pagebreaks = chapters.count('epub:type="pagebreak"')

    print(f"{epub.name}: {len(names)} files, {epub.stat().st_size / 1024 / 1024:.2f} MB")
    print(f"  mimetype first and stored : {'yes' if ok_mimetype else 'NO'}")
    print(f"  XML errors                : {xml_errors}")
    print(f"  broken internal links     : {len(broken)}")
    for n, ref in broken[:15]:
        print(f"      {n} -> {ref}")
    print(f"  plates embedded           : {plates_count}")
    print(f"  footnotes paired          : {len(fn_notes)} (refs={len(fn_refs)})")
    print(f"  pagebreak anchors         : {pagebreaks}")
    print(f"  index clickable links     : {idx_links}")
    print("  artifact checks:")
    total_probs = 0
    for k, v in problems.items():
        total_probs += len(v)
        print(f"    {k:<22}: {len(v)}")
    if show:
        if show not in problems:
            sys.exit(f"--show takes one of: {', '.join(problems)}")
        for item in problems[show][:25]:
            print("      ·", item[:200])

    return 0 if (ok_mimetype and not xml_errors and not broken and total_probs == 0) else 1


if __name__ == "__main__":
    sys.exit(main())
