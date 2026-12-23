# Anamnesis Edition Plan — *The Projection of the Astral Body* (1929)

**Authors:** Sylvan J. Muldoon & Hereward Carrington  
**Source Edition:** First Edition (London: Rider & Co., 1929), ~242 pp. + front matter + 12 plates/diagrams  
**Public Scan:** Internet Archive [`1929MuldoonCarringtonTheProjectionOfTheAstralBody`](https://archive.org/details/1929MuldoonCarringtonTheProjectionOfTheAstralBody) (authentic August 1929 Rider & Co. printing — includes all 12 plates and `p. xiii` List of Illustrations)

---

## 1. Copyright & Edition Verification (First Step)

- **U.S. Public Domain:** First published in 1929 → entered the U.S. public domain on **January 1, 2025** (`1929 + 95 = 2024`).
- **International Note:** Sylvan Muldoon died in 1969 (and Hereward Carrington in 1958), so in life+70 jurisdictions (UK/EU) copyright remains active through 2039. Note this explicitly in `docs/known-issues.md` and `README.md`.
- **Edition Purity:** Verify the downloaded PDF's title page, copyright/imprint page, and table of contents to confirm it is strictly the **1929 first edition** with no later (post-1930) prefaces, revisions, or publisher additions.

---

## 2. Project Layout

Mirroring the clean, reproducible pipeline proven on *Stout & Allied Families*:

```
The Projection of the Astral Body/
├── original/              # Never edited: 1929 scan PDF, IA auto-EPUB (for comparison), and AI OCR markdown
├── artwork/
│   ├── cover.jpg          # Custom Anamnesis Edition cover (classic archival/esoteric aesthetic)
│   └── illustrations/     # All 12 extracted, cleaned plates & diagrams named by printed page (pXXX-...)
├── scripts/
│   ├── build_epub.py      # Reproducible OCR -> EPUB 3.4 build; all scan-verified fixes live in PROOFREADING
│   ├── check_epub.py      # Automated XML, internal link, footnote, image, and OCR-artifact checker
│   ├── find_ocr_errors.py # Cross-checks OCR against Apple Vision second-pass OCR & internal structure
│   └── build_pdf.py       # Optional 6x9" print/desktop PDF via WeasyPrint
├── proofreading/
│   ├── worklist.md        # Generated scan-verification checklist
│   └── book-errors.md     # Genuine typos printed in the 1929 book (kept as printed)
├── docs/                  # Build docs, proofreading guide, checking guide, known issues
├── build/                 # Built EPUB (and optional PDF)
└── PLAN.md                # This plan
```

---

## 3. Build & Proofreading Phases

### Phase 1 — Acquire & Inspect the 1929 Scan *(Done)*
1. Downloaded the authentic August 1929 First Edition scan (`1929MuldoonCarringtonTheProjectionOfTheAstralBody`, 347 pp., unencrypted) into `original/The Projection of the Astral Body (1929) - scan.pdf`.
2. Verified all 12 original plates (2 portraits, 5 H. C. Watt pen-and-ink illustrations, Durville photo, Ka plate, Old Chinese woodcut, Davis engraving, Atomic Structure) + `p. xiii` List of Illustrations + all 242 body pages (`pp. 1–238` + 4-page Index `pp. 239–242`).
3. Built a clean deduplicated 277-page text PDF (`build/The Projection of the Astral Body (1929) - text for OCR.pdf`, exact offset `OCR page = printed page + 35` for body pages `1–242`) ready for ScanRead.AI without wasting pages on the 42 duplicate front pages or 28 plate/blank pages.

### Phase 2 — Dual-OCR Strategy (High Accuracy)
1. **Primary OCR:** Run the 1929 PDF through AI OCR (ScanRead.AI, or local/API VLM OCR) and save the unedited Markdown into `original/`.
2. **Secondary OCR (Verification):** Run macOS Apple Vision OCR over every page of the scan PDF to get an independent word-by-word coordinate transcript.
3. **Automated Diff:** Diff the primary OCR against Apple Vision to automatically flag dropped lines, dropped footnotes, misread italicized terms, and corrupted numbers/dates — giving us a targeted `worklist.md` right from day one.

### Phase 3 — Illustrations, Diagrams & Cover Design
1. Crop, deskew, tone-balance, and clean all 12 original plates from the highest-resolution scan pages into `artwork/illustrations/`.
2. Consider optional crisp vector redrawn overlays/cleanups for the pure line diagrams (*Route the Phantom Takes*, *Cord-Activity Range*, *Swaying*, *Atomic Structure*) — or clean high-contrast archival halftone/line extractions wrapped in responsive SVG containers so captions never split from plates on Kindle/phones.
3. Design a bespoke Anamnesis Edition cover (`artwork/cover.jpg`) fitting a 1929 esoteric/scientific treatise (deep midnight/indigo & warm gold/ivory aesthetic, crisp typography readable at thumbnail size on e-ink and phones).

### Phase 4 — Anamnesis Edition EPUB 3.4 Architecture (`scripts/build_epub.py`)
Key features tailored specifically to this book (unlike *Stout*, this is narrative/analytical prose with rich scholarly apparatus):
- **Clean Chapter Structure:** Front matter (Title Page, Publisher's Note, Preface, Carrington's Introduction, Table of Contents, List of Illustrations), every numbered chapter as its own XHTML file, and a working Index (if present in the 1929 edition).
- **Bidirectional Footnotes:** Every footnote reference in the text links to its note (`epub:type="noteref"` / `epub:type="footnote"`, enabling native pop-up footnotes in Apple Books, KOReader, and Kindle) with a return link (`↩`).
- **Tappable Cross-References & Illustration Links:** Every *"See Fig. X"*, *"Plate facing p. N"*, and *"Chapter X"* reference becomes a working internal link, plus an interactive **List of Illustrations** jumping straight to each plate.
- **1929 Print Page Markers:** Subtle `orig. p. N` anchors + EPUB `page-list` in `nav.xhtml` so readers and researchers can cite exact 1929 page numbers (and every original Index page number links straight to that page).
- **Readable Typography & E-Ink / Mobile CSS:**
  - Respects the reader's font choice and light/sepia/dark themes (no hardcoded body font or blinding white backgrounds).
  - Clean blockquotes for Muldoon's quoted dream/OBE case logs, case headings, and italicized key terminology (*cord-activity range*, *cryptesthesia*, *interiorization*, *exteriorization*).
  - Responsive SVG figure frames so illustrations scale cleanly on 6–7" Kindles and phones without splitting captions.

### Phase 5 — Proofreading & Validation
1. Work through `proofreading/worklist.md` against visual scan crops (`pdftoppm` + montage), recording all OCR fixes in `PROOFREADING` in `scripts/build_epub.py` and genuine 1929 typos in `proofreading/book-errors.md`.
2. Validate every build with:
   - `python3 scripts/check_epub.py` (0 XML errors, 0 broken internal links, 0 orphaned footnotes/illustrations)
   - `epubcheck` (0 fatals / 0 errors / 0 warnings)
   - Visual inspection on Kindle (KOReader) and phone/Apple Books (light & dark modes).

### Phase 6 — Publish & Sync
1. Initialize git repository, write `README.md` + `docs/`, build optional 6×9" print PDF (`build_pdf.py`), push to GitHub, and deploy the finished EPUB to your Kindle and `~/Documents/Books`.

---

## 4. Open Decisions Before Phase 1
1. **Primary OCR source:** Will you run the 1929 scan PDF through **ScanRead.AI** (like *Stout & Allied Families*), or should we start by downloading the scan PDF so you can upload it (or run local Apple Vision + VLM OCR)?
2. **Illustrations:** Keep strictly faithful cleaned scans of the 12 original 1929 plates, or also redraw the schematic line diagrams as crisp dark-mode-friendly SVGs?
