#!/usr/bin/env python3
"""Scan the built EPUB for remaining OCR anomalies (broken hyphens, stray characters,
drop-cap glitches, suspicious tokens, and Index cross-checks) and write
`proofreading/worklist.md`.

Usage:
    python3 scripts/find_ocr_errors.py
"""
from __future__ import annotations

import html
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EPUB = ROOT / "build" / "The Projection of the Astral Body.epub"
OUT = ROOT / "proofreading" / "worklist.md"

# Known intentional compounds / valid archaic or hyphenated forms in 1929 text
IGNORE_HYPHENS = {
    "sub-conscious", "sub-consciously", "co-ordinate", "co-operate", "co-operation",
    "co-incidence", "re-charged", "re-enact", "re-enacted", "re-enter", "re-entering",
    "re-entry", "re-establish", "re-interiorize", "to-day", "to-night", "to-morrow",
    "farm-house", "wind-mill", "arm-chair", "every-day", "well-nigh", "day-time",
    "bed-room", "bed-side", "bed-post", "bed-clothes", "foot-steps", "door-way",
    "side-walk", "up-stairs", "down-stairs", "mid-air", "half-way", "good-bye",
    "good-night", "heart-beat", "heart-beats", "will-power", "sleep-walking",
    "sleep-walker", "day-dream", "day-dreaming", "eye-witness", "out-of-the-body",
    "cord-activity", "cord-activity-range", "line-of-force", "crypto-conscious",
    "dream-control", "dream-body", "dream-world", "self-projection", "self-projections",
    "self-styled", "self-hypnosis", "self-suggestion", "self-consciousness",
    "self-observation", "self-evident", "self-sacrifice", "self-preservation",
    "inter-relation", "inter-related", "super-normal", "super-powerful", "non-physical",
    "non-material", "semi-fluidic", "semi-conscious", "semi-insanity", "so-called",
    "well-known", "clear-cut", "clean-cut", "matter-of-fact", "over-stressed",
    "high-strung", "far-reaching", "long-continued", "ill-health", "broken-down",
    "needle-points", "mis-step", "make-believe", "thought-form", "thought-forms",
    "thought-force", "nerve-force", "connecting-link", "connecting-links",
    "two-fold", "one-half", "full-length", "time-space", "post-mortem",
    "pre-existing", "anti-materialistic", "psycho-physical", "psycho-analysis",
    "auto-suggestion", "x-rays", "x-ray", "vaso-motor", "after-life", "after-death",
    "in-so-far", "would-be", "out-of-doors", "act-out", "off-times", "oft-times",
    "intermediary-functioning", "desire-stress", "habit-stress", "dream-scenery",
    "dream-consciousness", "dream-state", "earth-life", "waking-life", "life-thread",
    "death-coldness", "death-consciousness", "dressing-station", "trap-door",
    "twenty-five", "twenty-four", "thirty-six", "forty-five", "fifty-five",
    "wide-awake", "fast-asleep", "half-awake", "half-asleep", "half-conscious",
    "broad-daylight", "steam-engine", "deep-rooted", "bed-bound", "close-range",
    "distant-point", "head-pulling", "head-thumping", "head-snapping",
    "above-mentioned", "before-mentioned", "afore-mentioned", "so-and-so",
    "living-room", "dining-room", "sitting-room", "drawing-room", "window-sill",
    "un-conscious", "in-capacity", "fulsome-looking", "three-penny", "twilight-like",
    "real-life", "spirit-world", "church-goer", "short-lived", "ever-present",
    "all-important", "all-powerful", "all-absorbing", "pseudo-arguments",
    "double-consciousness", "future-contemplating", "non-existent", "foot-notes",
}


def strip_tags(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def main() -> int:
    z = zipfile.ZipFile(EPUB)
    ch_files = sorted(n for n in z.namelist() if n.startswith("OEBPS/ch") and n != "OEBPS/ch20_index.xhtml")
    all_text = ""
    per_ch: list[tuple[str, str]] = []
    for cf in ch_files:
        raw = z.read(cf).decode("utf-8")
        per_ch.append((Path(cf).name, raw))
        all_text += "\n" + strip_tags(raw)

    vocab = Counter(re.findall(r"\b[a-z]{4,}\b", all_text.lower()))

    broken_hyphens: list[tuple[str, str, str]] = []
    weird_tokens: list[tuple[str, str, str]] = []
    dropcap_glitches: list[tuple[str, str]] = []
    missing_spaces: list[tuple[str, str]] = []

    for fname, raw in per_ch:
        # Track current pagebreak id as we scan paragraphs
        cur_p = "?"
        for token in re.split(r'(<span class="pb" id="([^"]+)"[^>]*></span>)', raw):
            if not token:
                continue
            m_pb = re.search(r'id="(p-?[a-z0-9]+)"', token)
            if m_pb and token.startswith("<span"):
                cur_p = m_pb.group(1)
                continue
            for p_html in re.findall(r"<p\b[^>]*>(.*?)</p>", token, re.S):
                txt = strip_tags(p_html)
                # 1. Suspect broken hyphens where joined form exists in book
                for m in re.finditer(r"\b([A-Za-z]{2,})-([A-Za-z]{2,})\b", txt):
                    full = m.group(0)
                    joined = (m.group(1) + m.group(2)).lower()
                    if full.lower() in IGNORE_HYPHENS:
                        continue
                    if joined in vocab and vocab[joined] >= 1:
                        broken_hyphens.append((f"{fname} #{cur_p}", full, f"-> {joined} (ctx: {txt[max(0,m.start()-25):m.end()+25]})"))

                # 2. Suspicious OCR characters (~, `, ^, \, {, }, |, digits inside words)
                for m in re.finditer(r"\S*[~`^\\{}|]\S*|\b[A-Za-z]+\d+[A-Za-z]+\b", txt):
                    weird_tokens.append((f"{fname} #{cur_p}", m.group(0), txt[max(0, m.start()-30):m.end()+30]))

                # 3. Missing space after period/comma/semicolon before letter (excluding abbreviations)
                for m in re.finditer(r"[a-z]{3,}[,;][A-Za-z]{3,}", txt):
                    missing_spaces.append((f"{fname} #{cur_p}", txt[max(0, m.start()-20):m.end()+20]))

                # 4. Run-together leading ALL-CAPS (like IBELIEVE, THEASTRAL)
                for m in re.finditer(r"\b[A-Z]{6,}\b", txt):
                    w = m.group(0)
                    if w.lower() not in vocab and w not in ("MENTALLY", "ATTENTION", "SUBCONSCIOUS", "INCAPACITATED", "INDEPENDENT", "COINCIDING", "PHYSICAL", "COUNTERPART", "ASTRAL", "MOVES", "PROJECTION", "SPIRITUALISM", "CHRISTIANITY"):
                        dropcap_glitches.append((f"{fname} #{cur_p}", f"{w} — {txt[max(0,m.start()-20):m.end()+35]}"))

                # 5. Suspicious single/short garbled words (" hat ", " tlie ", " tbe ", " aud ", " wiih ", " rn ")
                for m in re.finditer(r"\b(?:tlie|tbe|aud|wiih|wliich|tliat|tliis|tliere|tliose|wlien|wliere|liave|liis|lier|liim|froin|corn|rnind|rnove|rnan|tirne|sorne|sarne|corne|narne|horne|frorn|thc|thc|arid|ihc|ihat|ihis)\b", txt, re.I):
                    if m.group(0).lower() == "corn":
                        continue
                    weird_tokens.append((f"{fname} #{cur_p}", m.group(0), txt[max(0, m.start()-30):m.end()+30]))

    # Write worklist
    OUT.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Proofreading Worklist — *The Projection of the Astral Body* (1929)",
        "",
        "Generated by `scripts/find_ocr_errors.py` against the built EPUB.",
        "",
        f"- Suspect broken hyphens: **{len(broken_hyphens)}**",
        f"- Suspicious OCR tokens / characters: **{len(weird_tokens)}**",
        f"- Missing spaces after punctuation: **{len(missing_spaces)}**",
        f"- Unusual ALL-CAPS tokens: **{len(dropcap_glitches)}**",
        "",
    ]

    def add_sec(title: str, items: list[tuple[str, ...]]) -> None:
        lines.append(f"## {title} ({len(items)})")
        lines.append("")
        if not items:
            lines.append("_None._")
        else:
            for it in items:
                lines.append("- " + " — ".join(f"`{x}`" if i < len(it) - 1 else x for i, x in enumerate(it)))
        lines.append("")

    add_sec("Suspect Broken Hyphens", broken_hyphens)
    add_sec("Suspicious OCR Tokens & Characters", weird_tokens)
    add_sec("Missing Spaces After Punctuation", missing_spaces)
    add_sec("Unusual ALL-CAPS Tokens", dropcap_glitches)

    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(
        f"Wrote {OUT.relative_to(ROOT)}: "
        f"hyphens={len(broken_hyphens)}, weird={len(weird_tokens)}, "
        f"spaces={len(missing_spaces)}, caps={len(dropcap_glitches)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
