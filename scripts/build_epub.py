#!/usr/bin/env python3
"""Build the Anamnesis Edition EPUB 3.4 of *The Projection of the Astral Body* (1929)
by Sylvan J. Muldoon & Hereward Carrington.

Reads the untouched ScanRead.AI OCR output in `original/` and the cleaned 300-DPI
illustrations in `artwork/`, applies scan-verified proofreading fixes and all 48
restored 1929 footnotes, and emits `build/The Projection of the Astral Body.epub`.

Usage:
    python3 scripts/build_epub.py
"""
from __future__ import annotations

import html
import re
import struct
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OCR_PATH = ROOT / "original" / "The Projection of the Astral Body (1929) - OCR.md"
ARTWORK_DIR = ROOT / "artwork"
ILLUST_DIR = ARTWORK_DIR / "illustrations"
BUILD_DIR = ROOT / "build"
OUT_EPUB = BUILD_DIR / "The Projection of the Astral Body.epub"

BOOK_UUID = "urn:uuid:7c4b9e2a-1929-4a8e-b3c1-6e9d5f2a8c14"
# The Anamnesis Edition: its number (raise it for each release) and who prepared it
EDITION, EDITION_YEAR, EDITOR = "1.5", "2026", "Daniel Stout II"
REPO = "https://github.com/djstout/the-projection-of-the-astral-body"
BOOK_TITLE = "The Projection of the Astral Body"

# ---------------------------------------------------------------------------
# Roman numerals <-> OCR page mapping (front matter pages 1..35, body 36..277)
# ---------------------------------------------------------------------------
ROMAN_MAP: dict[int, str] = {
    3: "v", 4: "vi", 5: "vii",
    6: "ix", 7: "x", 8: "xi",
    9: "xiii",
    10: "xv", 11: "xvi", 12: "xvii", 13: "xviii", 14: "xix", 15: "xx",
    16: "xxi", 17: "xxii", 18: "xxiii", 19: "xxiv", 20: "xxv", 21: "xxvi",
    22: "xxvii", 23: "xxviii", 24: "xxix", 25: "xxx", 26: "xxxi", 27: "xxxii",
    28: "xxxiii", 29: "xxxiv", 30: "xxxv",
    31: "xxxvii", 32: "xxxviii", 33: "xxxix", 34: "xl", 35: "xli",
}
ROMAN_TO_OCR: dict[str, int] = {v: k for k, v in ROMAN_MAP.items()}


def ocr_to_label(ocr_p: int) -> str:
    if ocr_p in ROMAN_MAP:
        return ROMAN_MAP[ocr_p]
    if ocr_p >= 36:
        return str(ocr_p - 35)
    return f"fm{ocr_p}"


def page_anchor_id(label: str) -> str:
    return f"p{label}" if label.isdigit() else f"p-{label}"


# ---------------------------------------------------------------------------
# All 12 original 1929 plates (cleaned 300-DPI renders from the Aug 1929 scan)
# ---------------------------------------------------------------------------
PLATES: list[dict[str, str | int]] = [
    {
        "id": "fig-01",
        "file": "frontispiece-sylvan-muldoon.jpg",
        "facing": "Frontispiece",
        "ocr_page": 1,
        "toc_title": "Sylvan J. Muldoon",
        "title": "Sylvan J. Muldoon",
        "caption": "Frontispiece to the 1929 first edition.",
        "alt": "Portrait photograph of Sylvan J. Muldoon, seated, wearing a dark suit and tie.",
    },
    {
        "id": "fig-02",
        "file": "pxiv-hereward-carrington.jpg",
        "facing": "p. xiv",
        "ocr_page": 10,
        "toc_title": "Hereward Carrington",
        "title": "Hereward Carrington",
        "caption": "Facing page xiv.",
        "alt": "Portrait photograph of Hereward Carrington wearing glasses and a bow tie.",
    },
    {
        "id": "fig-03",
        "file": "pxxii-ka-visiting-mummy.jpg",
        "facing": "p. xxii",
        "ocr_page": 17,
        "toc_title": "The Astral Body, or Ka, Visiting the Mummy",
        "title": "The Astral Body, or Ka, Visiting the Mummy",
        "caption": "From the Egyptian Book of the Dead (facing page xxii).",
        "alt": "Ancient Egyptian papyrus illustration showing the bird-like Ba or Ka hovering above a mummy lying on a lion-headed bier.",
    },
    {
        "id": "fig-04",
        "file": "p006-phantom-out-of-coincidence.jpg",
        "facing": "p. 6",
        "ocr_page": 41,
        "toc_title": "The Phantom, Slightly Out of Coincidence",
        "title": "The Phantom, Slightly Out of Coincidence",
        "caption": "Drawing by W. G. Watt (facing page 6).",
        "alt": "Ink illustration of a sleeping man on a bed with his luminous astral double rising slightly out of coincidence above his physical body.",
    },
    {
        "id": "fig-05",
        "file": "p032-phantom-above-physical.jpg",
        "facing": "p. 32",
        "ocr_page": 67,
        "toc_title": "The Phantom Lying in the Air Above the Physical Body",
        "title": "The Phantom Lying in the Air Above the Physical Body",
        "caption": "Phantom sometimes uprights here. Drawing by W. G. Watt (facing page 32).",
        "alt": "Ink illustration of the astral body floating horizontally in mid-air above the sleeping physical body, linked by the astral cable.",
    },
    {
        "id": "fig-06",
        "file": "p052-route-of-projection.jpg",
        "facing": "p. 52",
        "ocr_page": 87,
        "toc_title": "The Route the Phantom Takes in Projecting",
        "title": "Arrows Show the Route the Phantom Takes in Projecting",
        "caption": "This is the position which the phantom often occupies, prior to a flying dream, which is followed by a falling dream. Phantom often uprights here. Drawing by W. G. Watt (facing page 52).",
        "alt": "Diagrammatic ink illustration with arrows showing the astral phantom rising horizontally from the bed, moving outward, and uprighting to a standing posture.",
    },
    {
        "id": "fig-07",
        "file": "p064-cord-activity-range.jpg",
        "facing": "p. 64",
        "ocr_page": 99,
        "toc_title": "Phantom Projected and Upright Within Cord-Activity Range",
        "title": "Phantom Projected and Upright Within Cord-Activity-Range",
        "caption": "The push and pull in the astral line-of-force causes instability of the phantom. Drawing by W. G. Watt (facing page 64).",
        "alt": "Ink illustration of the upright astral phantom standing beside the bed while connected to the sleeping body by the luminous silver cord.",
    },
    {
        "id": "fig-08",
        "file": "p082-how-phantom-interiorizes.jpg",
        "facing": "p. 82",
        "ocr_page": 117,
        "toc_title": "How the Phantom Interiorizes",
        "title": "How the Phantom Interiorizes",
        "caption": "Sometimes the phantom can be projected and still upright within cord-activity-range, when negative factors set in (e.g. emotion or noise); the phantom will be pulled backward into the horizontal, through the air, to a position directly over the physical, and then down, into it. Drawing by W. G. Watt (facing page 82).",
        "alt": "Ink illustration with arrows showing the upright phantom being drawn backward into a horizontal position above the bed and descending back into the physical body.",
    },
    {
        "id": "fig-09",
        "file": "p104-swaying-astral-body.jpg",
        "facing": "p. 104",
        "ocr_page": 139,
        "toc_title": "The Swaying of the Astral Body",
        "title": "The Swaying of the Astral Body",
        "caption": "From a photograph published by Dr. H. Durville (facing page 104).",
        "alt": "Early psychical-research photograph published by Dr. H. Durville showing a faint luminous phantom figure beside a seated subject.",
    },
    {
        "id": "fig-10",
        "file": "p154-old-chinese-print.jpg",
        "facing": "p. 154",
        "ocr_page": 189,
        "toc_title": "Old Chinese Print, Showing the Projection of the Astral Body",
        "title": "Old Chinese Print, Showing the Projection of the Astral Body, and the Cord or Cable Binding the Astral to the Physical Body",
        "caption": "Facing page 154.",
        "alt": "Traditional Chinese woodblock print depicting a seated adept with a spirit figure emerging from the crown of the head, linked by a sinuous cord.",
    },
    {
        "id": "fig-11",
        "file": "p186-departure-at-death.jpg",
        "facing": "p. 186",
        "ocr_page": 221,
        "toc_title": "The Departure of the Astral Body at Death",
        "title": "The Departure of the Astral Body at Death",
        "caption": "According to clairvoyant vision of Andrew Jackson Davis (facing page 186).",
        "alt": "Illustration showing a luminous spirit body rising from a recumbent physical body at the moment of death, still joined by a slender cord.",
    },
    {
        "id": "fig-12",
        "file": "p208-atomic-structure.jpg",
        "facing": "p. 208",
        "ocr_page": 243,
        "toc_title": "Atomic Structure of the Astral Body",
        "title": "Atomic Structure of the Astral Body",
        "caption": "According to Drs. Matla and van Zelst. The small black dots represent the atoms of the body (facing page 208).",
        "alt": "Stippled diagram showing the silhouette of a human body composed of widely spaced black dots representing the atomic structure of the astral body.",
    },
]
PLATES_BY_PAGE: dict[int, list[dict[str, str | int]]] = {}
for _pl in PLATES:
    if _pl["ocr_page"] != 1:
        PLATES_BY_PAGE.setdefault(int(_pl["ocr_page"]), []).append(_pl)

# ---------------------------------------------------------------------------
# Chapter definitions (exact page boundaries in the 277-page OCR)
# ---------------------------------------------------------------------------
CHAPTERS: list[dict[str, object]] = [
    {
        "file": "ch01_preface.xhtml",
        "group": "front",
        "nav_title": "Preface",
        "toc_label": "Preface",
        "kicker": "Front Matter",
        "title": "Preface",
        "byline": "Sylvan J. Muldoon",
        "start": 3,
        "end": 5,
    },
    {
        "file": "ch02_introduction.xhtml",
        "group": "front",
        "nav_title": "Introduction",
        "toc_label": "Introduction — Hereward Carrington",
        "kicker": "Front Matter",
        "title": "Introduction",
        "byline": "By Hereward Carrington",
        "start": 10,
        "end": 30,
    },
    {
        "file": "ch03_letters.xhtml",
        "group": "front",
        "nav_title": "Extracts from Mr. Muldoon’s Letters",
        "toc_label": "Extracts from Mr. Muldoon’s Letters",
        "kicker": "Front Matter",
        "title": "Extracts from Mr. Muldoon’s Letters",
        "byline": "Edited by Hereward Carrington",
        "start": 31,
        "end": 35,
    },
    {
        "file": "ch04_ch01.xhtml",
        "group": "body",
        "nav_title": "I. Existence of the Astral Body Long Known",
        "toc_label": "I. Existence of the Astral Body Long Known",
        "kicker": "Chapter I",
        "title": "Existence of the Astral Body Long Known",
        "start": 36,
        "end": 44,
    },
    {
        "file": "ch05_ch02.xhtml",
        "group": "body",
        "nav_title": "II. Astral Catalepsy",
        "toc_label": "II. Astral Catalepsy",
        "kicker": "Chapter II",
        "title": "Astral Catalepsy",
        "start": 45,
        "end": 60,
    },
    {
        "file": "ch06_ch03.xhtml",
        "group": "body",
        "nav_title": "III. Route the Phantom Travels in Projection",
        "toc_label": "III. Route the Phantom Travels in Projection",
        "kicker": "Chapter III",
        "title": "Route the Phantom Travels in Projection",
        "start": 61,
        "end": 71,
    },
    {
        "file": "ch07_ch04.xhtml",
        "group": "body",
        "nav_title": "IV. Typical “Projection” Dreams",
        "toc_label": "IV. Typical “Projection” Dreams",
        "kicker": "Chapter IV",
        "title": "Typical “Projection” Dreams",
        "start": 72,
        "end": 85,
    },
    {
        "file": "ch08_ch05.xhtml",
        "group": "body",
        "nav_title": "V. Effect of Instability",
        "toc_label": "V. Effect of Instability",
        "kicker": "Chapter V",
        "title": "Effect of Instability",
        "start": 86,
        "end": 102,
    },
    {
        "file": "ch09_ch06.xhtml",
        "group": "body",
        "nav_title": "VI. The Purpose of Sleep",
        "toc_label": "VI. The Purpose of Sleep",
        "kicker": "Chapter VI",
        "title": "The Purpose of Sleep",
        "start": 103,
        "end": 116,
    },
    {
        "file": "ch10_ch07.xhtml",
        "group": "body",
        "nav_title": "VII. Where the Astral “Line of Force” Makes Contact",
        "toc_label": "VII. Where the Astral “Line of Force” Makes Contact",
        "kicker": "Chapter VII",
        "title": "Where the Astral “Line of Force” Makes Contact with the Bodies",
        "start": 117,
        "end": 129,
    },
    {
        "file": "ch11_ch08.xhtml",
        "group": "body",
        "nav_title": "VIII. Consciousness During Astral Projection",
        "toc_label": "VIII. Consciousness During Astral Projection",
        "kicker": "Chapter VIII",
        "title": "Consciousness During Astral Projection",
        "start": 130,
        "end": 144,
    },
    {
        "file": "ch12_ch09.xhtml",
        "group": "body",
        "nav_title": "IX. Factors Stimulating the Subconscious Will",
        "toc_label": "IX. Factors Stimulating the Subconscious Will",
        "kicker": "Chapter IX",
        "title": "The Factors Which Stimulate the Subconscious Will to Action",
        "start": 145,
        "end": 159,
    },
    {
        "file": "ch13_ch10.xhtml",
        "group": "body",
        "nav_title": "X. Determining the Proper “Stress”",
        "toc_label": "X. Determining the Proper “Stress”",
        "kicker": "Chapter X",
        "title": "Determining the Proper “Stress” to Use in Developing",
        "start": 160,
        "end": 179,
    },
    {
        "file": "ch14_ch11.xhtml",
        "group": "body",
        "nav_title": "XI. How to Induce “Incapacity”",
        "toc_label": "XI. How to Induce “Incapacity”",
        "kicker": "Chapter XI",
        "title": "How to Induce “Incapacity”",
        "start": 180,
        "end": 197,
    },
    {
        "file": "ch15_ch12.xhtml",
        "group": "body",
        "nav_title": "XII. Conscious Projection Is Rare",
        "toc_label": "XII. Conscious Projection Is Rare",
        "kicker": "Chapter XII",
        "title": "Conscious Projection Is Rare",
        "start": 198,
        "end": 213,
    },
    {
        "file": "ch16_ch13.xhtml",
        "group": "body",
        "nav_title": "XIII. The Crypto-Conscious Mind",
        "toc_label": "XIII. The Crypto-Conscious Mind",
        "kicker": "Chapter XIII",
        "title": "The Crypto-Conscious Mind",
        "start": 214,
        "end": 229,
    },
    {
        "file": "ch17_ch14.xhtml",
        "group": "body",
        "nav_title": "XIV. The Crypto-Conscious Mind and Telekinesis",
        "toc_label": "XIV. The Crypto-Conscious Mind and Telekinesis",
        "kicker": "Chapter XIV",
        "title": "The Crypto-Conscious Mind and Telekinesis",
        "start": 230,
        "end": 252,
    },
    {
        "file": "ch18_ch15.xhtml",
        "group": "body",
        "nav_title": "XV. Obsession",
        "toc_label": "XV. Obsession",
        "kicker": "Chapter XV",
        "title": "Obsession",
        "start": 253,
        "end": 268,
    },
    {
        "file": "ch19_ch16.xhtml",
        "group": "body",
        "nav_title": "XVI. Projection During Anæsthesia & Conclusion",
        "toc_label": "XVI. Projection During Anæsthesia & Conclusion",
        "kicker": "Chapter XVI",
        "title": "Projection During the Sleep of Anæsthesia",
        "start": 269,
        "end": 273,
    },
]


def chapter_for_ocr_page(ocr_p: int) -> str:
    if ocr_p >= 274:
        return "ch20_index.xhtml"
    for ch in CHAPTERS:
        if int(ch["start"]) <= ocr_p <= int(ch["end"]):
            return str(ch["file"])
    return "ch00a_title.xhtml"


# ---------------------------------------------------------------------------
# All 48 visually scan-verified footnotes from the August 1929 First Edition.
# ---------------------------------------------------------------------------
FOOTNOTES: dict[tuple[int, int], str] = {
    (11, 1): (
        'See a brief article on “The Silver Cord,” by Max Heindel, in '
        '*The Occult Digest*, May, 1928.'
    ),
    (15, 1): (
        'It need hardly be said that alleged “spirit communications” have invariably '
        'asserted this to be a fact. Thus, in Dr. Hodgson’s Second “Report on the Trance '
        'Phenomena of Mrs. Piper,” we read:\n\n'
        '“The statements of the ‘communicators’ as to what occurs on the physical side '
        'may be put in brief general terms as follows. We all have bodies composed of '
        '‘luminiferous ether’ enclosed in our flesh and blood bodies. The relation of '
        'Mrs. Piper’s etherial body to the etherial world, in which the ‘communicators’ '
        'claim to dwell, is such that a special store of peculiar energy is accumulated '
        'in connection with her organism, and this appears to them as ‘a light.’ . . .” '
        'etc. (*Proc.*, XIII, p. 400).'
    ),
    (20, 1): 'Extracts from these cases are given elsewhere.',
    (24, 1): (
        'Such as cases recorded in Owen’s *Footfalls*; *The Debatable Land*; '
        'Mrs. Crowe’s *Night Side of Nature*; certain cases in *Phantasms of the Living*; etc.'
    ),
    (26, 1): '*By observing . . .* etc.',
    (28, 1): (
        'For a discussion of this, see Steiner: *Initiation and its Results*; '
        'also my *Higher Psychical Development*.'
    ),
    (28, 2): 'See the lengthy discussion of this point later on, in the present volume.',
    (57, 1): (
        'For a detailed study of Hypnagogic Phenomena, see the article by F. E. Leaning: '
        '*Proceedings*, S.P.R., Vol. XXXV, pp. 287–411, and the Bibliography therein '
        'contained.—H.C.'
    ),
    (72, 1): (
        'The literature on *Dreams* is, of course, enormous, and it would be impossible '
        'to give even a selected Bibliography here. I may mention, however, a few books '
        'which the reader may find of especial interest—as throwing light upon the '
        'special problem of astral projection. These are:\n\n'
        '*Studies in Dreams*, by Mrs. Arnold-Forster.\n'
        '*Dreams and their Meanings*, by Horace G. Hutchinson.\n'
        '*The Dream Problem* (Ed. by Ram Narayan).\n'
        '*Dreams*, by C. W. Leadbeater.\n'
        '*The Dreams of Orlow*, by A. M. Irvine.\n'
        '*Imagination in Dreams*, by Frederick Greenwood.\n'
        '*Dreams and Premonitions*, by L. W. Rogers.\n'
        '*An Experiment With Time*, by J. W. Dunne.\n'
        '*The Nature of Dreams*, by H. Carrington.—H.C.'
    ),
    (87, 1): (
        'Regarding this question of *Insanity*, the anonymous author of *The Maniac* '
        '(that most valuable psychological document) says, in a footnote:\n\n'
        '“. . . The Ego can safely withdraw from the physical body, and the Etheric Body'
        '—which is the *link* between the physical body and the Ego—must be shuffled off '
        'as one ‘sheath’ and left together, united. Then the physical suffers no harm. '
        'The trouble in ‘madness’ is that a separation has taken place between the two '
        '‘sheaths’ (the physical and the etheric) which should never be separated during '
        'the lifetime of the physical body: and which cannot be separated, *partially*, '
        'without causing serious physical injury, or *completely*, without causing the '
        'death of the physical body. . . . Doctors having already discovered, in '
        'anæsthetics, something that acts directly upon the ‘etheric link’ and *drives it '
        'out* of the physical body, should now turn their attention to discovering some '
        'means of acting upon the etheric link in the reverse way; to drive it back, or '
        'draw it back, or attract it back into the physical body from which it has become '
        'dislocated. When they have discovered a means to accomplish that, they will have '
        'discovered the means to cure all cases of ‘madness’ caused by and due to such '
        'dislocations. . . .”—H.C.'
    ),
    (91, 1): (
        'There are times when the projected phantom can see from different parts of its '
        'body without using the eyes. Of this, more later.—S.M.'
    ),
    (94, 1): (
        'A great deal of curious material regarding “repercussion” may be found in '
        'Adolphe D’Assier’s book *Posthumous Humanity*, in which an attempt is made to '
        'connect such cases with certain phenomena of “witchcraft.” See also my '
        'discussion of the same theme, in *The Problems of Psychical Research*, Ch. '
        '“Witchcraft: its Facts and Follies.”—H.C.'
    ),
    (103, 1): (
        '“Sleep is the natural restorative, though how this is brought about is unknown '
        '. . .”—*Brain and Mind*, by R. J. A. Berry, F.R.S., p. 489.—H.C.'
    ),
    (104, 1): (
        'As to this theory—that the human body is recharged with energy during the hours '
        'of rest and sleep—this is one which I myself have defended at great length, '
        'purely from the physiological point of view, in my *Vitality, Fasting and '
        'Nutrition* (pp. 225–350) and elsewhere: (*Journal, A.S.P.R.*, April, 1908; '
        '*Annals of Psychic Science*, August, 1908, etc.) The theory then advanced was '
        'that the human body more nearly resembles the electric motor than it does the '
        'steam-engine; and that the ordinary theory (that chemical combustion of food '
        'supplies the vital energy of the body) is a mistake; rather, the nervous system '
        'is re-charged with vital energy during the hours of rest and sleep, and that '
        'food merely supplies broken-down tissue.\n\n'
        'Arguments in support of this theory were then advanced, drawn from (*a*) fasting '
        'cases, and (*b*) daily observation—which shows us that, no matter how much food '
        'we eat, there always comes a time, nevertheless, when we must rest and sleep in '
        'order to restore this energy, and that no amount of food will take the place of '
        'sleep—thus differentiating the human body from all other machines. It was also '
        'pointed out that all the accepted facts of physiology (calorimeter experiments, '
        'etc.) could be explained just as adequately on this theory as on that commonly '
        'accepted; and further that, if such a theory were true, it would enable us to '
        'accept, and account for, many psychical phenomena which would be quite '
        'inexplicable on the ordinary, materialistic theory.\n\n'
        '(The reader is referred to the argument, for the detailed defence of this theory.) '
        'Mr. Muldoon’s idea—that the astral body is the “condenser” or accumulator or '
        'vehicle of this energy, is an extension of this view, postulating the astral '
        'body as the *link* between the nervous system and the Cosmic Reservoir of Energy, '
        'from which the energy is drawn. Our theories dovetail together with the greatest '
        'nicety, and I cannot but feel that the teachings of orthodox physiology must '
        'ultimately be modified, somewhat along these lines, in order to include '
        'supernormal physical phenomena, and also the reality and intermediary-functioning '
        'of the astral body.—H.C.'
    ),
    (106, 1): (
        'Was it coincidence that put the term “falling to sleep” into use, I wonder, or '
        'was this brought into being because of the falling sensation?—S.M.'
    ),
    (108, 1): (
        'The reader must bear in mind that this quotation embodies merely a summary of '
        'the views of M. Lancelin.—H.C.'
    ),
    (116, 1): (
        '“. . . By aid of a placenta a fertilized ovum is able to form a complete '
        'separate new organism—in itself, one would think, a sufficiently extraordinary '
        'fact.” Sir Oliver Lodge. *Journal A.S.P.R.*, Jan., 1928, pp. 43–44.—H.C.'
    ),
    (119, 1): (
        'For a lengthy discussion of the functions of the medulla oblongata, see '
        '*Brain and Mind*, by Berry, pp. 158–193.—H.C.'
    ),
    (142, 1): (
        'I have a friend to whom I gave these instructions. He was quite successful in '
        'producing the proper dream, but when the suggestion (to awaken) should come '
        'forth, he would dream that he was dreaming—and dream that he could not '
        'awaken.—S.M.'
    ),
    (151, 1): (
        'To my mind, this is one of the many strong indications that an astral projection '
        'cannot be a mere dream; for in a dream it would be the easiest thing in the '
        'world for the dreamer to turn the tap, and obtain the longed-for drink. Yet '
        'Mr. Muldoon has again and again emphasized the impossibility of doing so while '
        'projected—he could never affect matter, as he easily could in a dream.—H.C.'
    ),
    (154, 1): (
        'We are here considering only the copulative desire. “Affection” will be '
        'discussed later.—S.M.'
    ),
    (156, 1): (
        'The astral plane coincides with the physical plane, just as the astral body '
        'coincides with the physical body.—S.M.'
    ),
    (158, 1): 'I am well acquainted with every person mentioned in this account.—S.M.',
    (173, 1): (
        'One is here reminded, of course, of the “head snapping,” so frequently noted in '
        'the case of Mrs. Piper, just as she emerges from trance. This has been discussed '
        'at considerable length by various researchers, in the *Proceedings* and '
        '*Journals* of the S.P.R., and elsewhere.—H.C.'
    ),
    (179, 1): (
        'This is, of course, strictly in harmony with the teachings of “New Thought,” '
        'which also emphasizes this point.—H.C.'
    ),
    (181, 1): (
        'Remember, you do not feel these pulsations with your hand. Keep your hands at '
        'your sides. You must feel the heart within you, pulsating.—S.M.'
    ),
    (182, 1): (
        'It is also possible, by proper concentration, to withdraw the blood from '
        'different parts of the body.—S.M.'
    ),
    (189, 1): (
        'The reader can rest assured that the actual projection of the astral body is '
        'anything but what the imagination believes it to be. It is the suspense in the '
        'mind which is unpleasant, not the actual projection. No doubt this is true of '
        'permanent projection (death) also.—S.M.'
    ),
    (192, 1): (
        'This would correspond, of course, to the “mental body” of the Theosophists, and '
        'might be said to afford some direct experimental evidence in favour of the '
        'reality of such a body.—H.C.'
    ),
    (218, 1): (
        '(1) This feeling often precedes an unintentional projection, as does (2) the '
        'cool wave and numbness: *i.e.* a sort of crypto-conscious induced '
        '“incapacity.”—S.M.'
    ),
    (226, 1): 'See, in this connection, *Hydesville in History*, by M. E. Cadwallader.',
    (228, 1): (
        'Here is an excellent illustration of how the different departments of the mind '
        'can work separately or in collaboration. The crypto-conscious mind, which '
        'controls the movements of the body, takes its suggestions from the strong '
        'impression (“stress”) in the memory, and works them out in good order. The '
        'department giving the suggestions to the crpyto-conscious is not the department '   # sic, as printed
        'which controls the body, making it act-out the drama.\n\n'
        'The controlling power is the crypto-conscious. As the suggestion of the mother’s '
        'death comes along, the mind goes off at a tangent, and the impression of being '
        'run over by the locomotive—another strong “stress” in the girl’s mind—starts '
        'the controlling intelligence to act this out—the girl’s death, instead of the '
        'mother’s. This is akin to the way in which the astral somnambulist will go off '
        'at a tangent, *i.e.* he might project, starting to the bakery, then cross a path '
        'leading into the bank where he had his money, and was in the habit of going, '
        'and thus walk into the bank to deposit money.—S.M.'
    ),
    (228, 2): (
        'If this were occurring in the disattached astral body, it would often project '
        'to the railroad track—to the spot, or a spot resembling, the one seen in the '
        'dream.—S.M.'
    ),
    (229, 1): (
        'When this occurs, the impressions composing part of the “stress” are stronger '
        'than the impressions composing the rest of the “stress.”—S.M.'
    ),
    (230, 1): 'See, in this connection, “Duplicate and Shifting Motivity,” [PAGE:64].',
    (232, 1): (
        'Eusapia Palladino was wont to say that she could move objects if her Will were '
        'sufficiently *solid*. This coincidence in the choice of terms is assuredly very '
        'striking.—H.C.'
    ),
    (234, 1): (
        'Jewett, *Sleep and Dreams*; chapter, “The Analogy of Insanity to Sleep and '
        'Dreams.”'
    ),
    (236, 1): (
        'In this case the determined conscious Will got into *rapport* with the '
        'determined crypto-conscious Will.—S.M.'
    ),
    (236, 2): 'This, by the way, is not at all an unusual happening.—S.M.',
    (244, 1): (
        'From the records of haunted houses and localities, it appears that hermits very '
        'often become earthbound.—S.M.'
    ),
    (245, 1): (
        'Elliott O’Donnell, in his *Ghostly Phenomena* (p. 4) describes a “ghost” he once '
        'saw, having “a huge, flat face, covered with fulsome-looking yellow spots about '
        'the size of a threepenny bit.” The nude body was covered with similar spots.—H.C.'
    ),
    (255, 1): (
        'It is to be remembered that even orthodox psychologists and the most scientific '
        'investigators have, at times, had doubts as to the sufficiency of the ordinary '
        'psychological explanations of such cases. Thus, in writing of the “Watseka '
        'Wonder” (Lurancy Vennum), Dr. Hodgson stated that, in his opinion, the case '
        'belonged to the “Spiritistic Category.” (*Journal S.P.R.*, Vol. X, p. 103). '
        'And Dr. William McDougall was similarly forced to the tentative conclusion that '
        '“Sally”—in the Beauchamp case (Morton Prince: *The Dissociation of a '
        'Personality*) was also a “Spirit.” See his discussion of “The Case of Sally '
        'Beauchamp,” *Proceedings S.P.R.*, Vol. XIX, pp. 410–31, especially p. 430.—H.C.'
    ),
    (259, 1): (
        'See, in this connection, the remarkable book by W. J. Dunne, *An Experiment '
        'with Time*, in which he not only narrates a number of cases of this character, '
        'but tells how he succeeded in obtaining prophetic dreams at will, and tells his '
        'readers how they may obtain them too!—H.C.'
    ),
    (260, 1): 'The incident is narrated in the third person.',
    (263, 1): (
        'It is interesting to know that there are persons who claim to have been '
        'conscious of their own birth. *And the present writer is one of them.* '
        'Warrington Dawson had an article in *Health and Life* magazine recently on this '
        'subject.—S.M.'
    ),
    (264, 1): (
        'Apparently Private Dowding was ‘dreaming true,’ *i.e.* dreaming of the action '
        'which was actually taking place. He realized also that he was dreaming, and '
        'believed that he would soon wake up. This is strikingly similar to dreaming true '
        'during temporary projection.—S.M.'
    ),
    (266, 1): (
        'One might get the impression from this description that Davis saw the astral '
        'body in the process of *creation*, at the time of death. What the seer observed '
        'was the etheric body becoming more and more visible to his eyes, through the '
        'aura which enveloped it.—S.M.'
    ),
    (267, 1): 'Pure Buddhism! Pure Mediæval Christianity!—H.C.',
}

# ---------------------------------------------------------------------------
# Scan-verified proofreading corrections applied exact-once to original OCR.
# ---------------------------------------------------------------------------
PROOFREADING: list[tuple[int, str, str]] = [
    # Found by comparing the edition with the scan's text layer and Apple Vision (scripts/compare_scan.py)
    (38, "in Psychomatic phenomena", "in Psychomantic phenomena"),
    (42, "I was upright from", "I was uprighted from"),                  # Muldoon's word, as on pp. 26 and 104
    (139, "astral body uprightly directly", "astral body uprighted directly"),
    (107, "turn toward physical culture rather than psychological culture.",
     "turn toward physical culture rather than psychical culture."),
    (160, "thirst must be appeared;", "thirst must be appeased;"),
    (226, "my children are, den", "my chilren are, den"),               # the speaker's accent, as printed
    (267, "an ali-absorbing", "an all-absorbing"),
    (2, "Printed in Great Britain at",
     "Printed in Great Britain at\nThe Mayflower Press, Plymouth. William Brendon & Son, Ltd."),
    (12, "docu-ment", "document"),
    (18, "concent-\n\ntrated", "concentrated"),
    (20, "pp. 179-185.1 ", "pp. 179-185.[FN:20:1] "),
    (20, "\n\n $ ^{1} $ Extracts from these cases are given elsewhere.", ""),
    (21, "crept over me untill every muscle", "crept over me until every muscle"),
    (26, "con-sciousness", "consciousness"),
    (28, "'Dweller on the Threshold.' \"1 ", "'Dweller on the Threshold.' \"[FN:28:1] "),
    (31, "### H. C\n", "H. C.\n"),

    # Drop-cap, hyphen-space, & scan-verified OCR typo fixes
    (39, "thoughout", "throughout"),
    (41, "pande-monium", "pandemonium"),
    (43, "experi-enced", "experienced"),
    (45, "catalegically", "cataleptically"),
    (45, "catalptic", "cataleptic"),
    (55, "## In The Psychology of Dreams, Walsh says :", "In *The Psychology of Dreams*, Walsh says:"),
    (61, "IBELIEVE", "I BELIEVE"),
    (61, "uprightting force", "uprighting force"),
    (65, "beause", "because"),
    (67, "conscibus", "conscious"),
    (70, "thoughout", "throughout"),
    (78, "before uprightting.", "before uprighting."),
    (86, "pha-tom", "phantom"),
    (88, "Off-times the phantom", "Oft-times the phantom"),
    (91, "simultaneously.1", "simultaneously.[FN:91:1]"),
    (94, "reper- cussion", "repercussion"),
    (100, "sensi- bility", "sensibility"),
    (100, 'A " RAP " PRODUCED', 'A "RAP" PRODUCED'),
    (103, "\n\n $ ^{1} $ Sleep is the natural restorative, though how this is brought about is unknown . . . \"—Brain and Mind, by R. J. A. Berry, F.R.S., p. 489.—H.C.", ""),
    (105, "experi-ences", "experiences"),
    (106, "into the dream state. ' If you conduct", "into the dream state.[FN:106:1] If you conduct"),
    (108, "human body.1", "human body.[FN:108:1]"),
    (114, "say unto thee, arise l'", "say unto thee, arise!'"),
    (136, "reper-cussion", "repercussion"),
    (136, "instru-ctions", "instructions"),
    (139, "up-righting", "uprighting"),
    (141, "con-sciousness", "consciousness"),
    (151, "getting up and appealing the desire", "getting up and appeasing the desire"),
    (156, "continual appearing of desire", "continual appeasing of desire"),
    (158, '## AN EARLY MORNING "HAUNTER"1', '## AN EARLY MORNING "HAUNTER"[FN:158:1]'),
    (158, "\n\n1 I am well acquainted with every person mentioned in this account.—S.M.", ""),
    (160, "dream of appealing frequently", "dream of appeasing frequently"),
    (169, "sensa-tion", "sensation"),
    (179, '\n\n $ ^{1} $ This is, of course, strictly in harmony with the teachings of "New Thought," which also emphasizes this point.—H.C.', ""),
    (181, "\n\n $ ^{1} $ Remember, you do not feel these pulsations with your hand. Keep your hands at your sides. You must feel the heart within you, pulsating.—S.M.", ""),
    (191, "with-drawal", "withdrawal"),
    (198, "ARELY does", "RARELY does"),
    (198, "under-stand", "understand"),
    (206, "DYNAMICATION OF PROJECTION", "DYNAMIZATION OF PROJECTION"),
    (208, "occa-sion", "occasion"),
    (211, "with the whole force of my being  hat I would", "with the whole force of my being that I would"),
    (211, "### DEAR MR. GURNEY,", "DEAR MR. GURNEY,"),
    (226, "\n\n $ ^{1} $ See, in this connection, Hydesville in History, by M. E. Cadwallader.", ""),
    (229, '\n\n $ ^{1} $ When this occurs, the impressions composing part of the "stress" are stronger than the impressions composing the rest of the "stress."—S.M.', ""),
    (230, '\n\n $ ^{1} $ See, in this connection, “Duplicate and Shifting Motivity,” page 64.', ""),
    (236, '## " RAPS " PRODUCED DURING A DREAM', '## "RAPS" PRODUCED DURING A DREAM'),
    (243, "$ 2\\frac{1}{4} $", "2¼"),
    (243, "$ 2\\frac{1}{2} $", "2½"),
    (255, "anything but plausible.", "anything but plausible.[FN:255:1]"),
    (260, '"One morning in December, 18—, he had', '"One morning in December, 18—, he[FN:260:1] had'),
    (260, "\n\n $ ^{1} $ The incident is narrated in the third person.", ""),
    (263, "experi-ence", "experience"),
    (264, "waiting to go on guard.' \"1", "waiting to go on guard.' \"[FN:264:1]"),
    (266, "all its details. . . .1", "all its details. . . .[FN:266:1]"),
    (267, "\n\n $ ^{1} $ Pure Buddhism | Pure Mediæval Christianity |—H,C,", ""),
    (270, "clotheline", "clothesline"),

    # Index fixes
    (274, "Clairvoyant Dreams versus Astral\n\nProjection, 225-27",
     "Clairvoyant Dreams *versus* Astral Projection, 225–27"),
    (277, "Walsh, Dr. William S., 20, 22, 37-39,",
     "Walsh, Dr. William S., 20, 22, 37–39, 40, 41, 43, 69, 128, 130"),
    (277, "\nZ\n", "\n## Z\n"),
]

# The book's own misprints, kept as printed (the edition's policy): (OCR page, the word as the OCR corrected it, the
# word as printed). Each is listed in proofreading/book-errors.md. Set KEEP_MISPRINTS to False to correct them all.
KEEP_MISPRINTS = True
MISPRINTS: list[tuple[int, str, str]] = [
    (39, "now and throughout eternity", "now and thoughout eternity"),
    (42, "staring straight ahead", "staring stright ahead"),
    (65, "I eventually discovered", "I eventally discovered"),
    (65, "died because he", "died beause he"),
    (102, "materializes, constituting", "materializes, constituing"),
    (123, "its derivatives,", "its derivitives,"),
    (124, "his assertion that", "his asserton that"),
    (129, "for consciousness uses up", "for consciouness uses up"),         # "consciou-/ness"
    (134, "your consciousness grows dim", "your consciouness grows dim"),
    (167, "after unconsciousness has", "after unconsciouness has"),
]

PROOFREADING_MULTI: list[tuple[int, str, str, int]] = [
    (44, "con-scious", "conscious", 2),
]

KEEP_HYPHEN_PREFIXES = {
    "sub", "crypto", "co", "re", "non", "semi", "self", "out", "cord", "line",
    "dream", "astral", "well", "clear", "two", "one", "full", "anti", "inter",
    "pre", "post", "mid", "eye", "bed", "heart", "head", "needle", "mis",
    "matter", "up", "far", "high", "long", "short", "ever", "all", "ill",
    "blood", "nerve", "thought", "will", "time", "space", "sleep", "day",
    "over", "under", "pseudo", "connecting", "living", "dining", "sitting",
    "drawing", "down", "side", "foot", "door", "window", "half", "wide",
    "fast", "broad", "double", "after", "before", "above", "afore", "would",
    "sooner", "super", "extra", "ultra", "infra", "psycho", "electro", "physico",
    "auto", "para", "quasi", "twenty", "thirty", "forty", "fifty", "sixty",
    "seventy", "eighty", "ninety", "good", "make", "to", "so", "x", "in",
    "near", "close", "deep", "hard", "soft", "clean", "open", "single",
    "multi", "cross", "back", "front", "left", "right", "first", "second",
    "third", "fourth", "five", "six", "seven", "eight", "nine", "ten",
    "spirit", "soul", "mind", "body", "brain", "earth", "world", "life", "death",
    "sense", "sight", "touch", "sound", "light", "dark", "night", "morning",
    "water", "fire", "air", "wind", "sun", "moon", "star", "cloud",
    "fellow", "counter", "by", "off", "on", "no", "un",
    "ex", "vice", "pro", "pan", "neo", "proto", "arch", "micro", "macro",
    "tele", "hyper", "hypo", "mono", "bi", "tri", "quad", "poly",
    "desire", "habit", "fear", "hate", "love", "pain", "joy", "peace",
    "force", "power", "energy", "motion", "action", "motor",
    "gas", "steam", "electric", "magnetic", "radio", "photo",
    "man", "woman", "child", "boy", "girl", "dog", "cat", "bird",
    "hand", "arm", "leg", "knee", "neck", "face", "ear", "nose", "mouth",
    "table", "chair", "floor", "wall", "roof", "stair", "room", "house", "home",
    "street", "road", "rail", "train", "car", "ship", "boat", "bridge",
    "book", "page", "word", "letter", "note", "print", "type",
    "year", "month", "week", "hour", "minute", "moment", "age", "old", "new",
    "broken", "flat", "fulsome", "three", "four", "zero",
}


# ---------------------------------------------------------------------------
# Parse OCR.md into pages 1..277 and apply PROOFREADING
# ---------------------------------------------------------------------------
ITALICS = ROOT / "proofreading" / "italics.md"


def apply_italics(pages: dict[int, str]) -> int:
    """Set the phrases listed in proofreading/italics.md (made by find_italics.py) in italics, as *…*."""
    if not ITALICS.exists():
        return 0
    text = ITALICS.read_text(encoding="utf-8")
    rows = re.findall(r"^\| (\d+) \| (\d+) \| (.+?) \| (?:keep)? ?\|$", text, re.M)
    # (rows marked `drop` do not match, and so are skipped)
    done = 0
    spans: dict[int, set[tuple[int, int]]] = {}     # every phrase is found in the text as it was, then all are set
    for pg, n, phrase in rows:
        pg, n = int(pg), int(n)
        rx = re.compile(r"(?<!\w)" + r"\s+".join(re.escape(w) for w in phrase.split(" ")) + r"(?!\w)")
        found = list(rx.finditer(pages.get(pg, "")))
        if len(found) < n:
            raise ValueError(f"italics.md: {phrase!r} occurs {len(found)} times on OCR page {pg}, not {n} or more")
        spans.setdefault(pg, set()).add(found[n - 1].span())
    for pg, sp in spans.items():
        t, last = pages[pg], None
        for a, b in sorted(sp, reverse=True):
            if (last is not None and b > last) or t[a - 1:a] == "*" == t[b:b + 1]:
                continue                                 # overlaps a phrase already set, or is in italics already
            t = t[:a] + "*" + t[a:b] + "*" + t[b:]
            last, done = a, done + 1
        pages[pg] = t
    paras = re.findall(r"^\| (\d+) \| ([^|]+?) \|$", text.split("## Whole paragraphs")[-1], re.M)
    for pg, begins in paras:
        pg = int(pg)
        rx = re.compile(r"(^\s*|\n\s*\n)(" + r"\s+".join(re.escape(w) for w in begins.split()) + r"(?:.|\n(?!\n))*)")
        m = rx.search(pages[pg])
        if not m:
            raise ValueError(f"italics.md: no paragraph on OCR page {pg} begins {begins!r}")
        body = m.group(2).rstrip()
        pages[pg] = pages[pg][:m.start(2)] + "*" + body + "*" + pages[pg][m.start(2) + len(body):]
        done += 1
    return done


def load_pages(italics: bool = True) -> dict[int, str]:
    raw = OCR_PATH.read_text(encoding="utf-8")
    chunks = re.split(r"\n*---\n+<!-- Page (\d+) -->\n*", raw)
    pages: dict[int, str] = {1: chunks[0]}
    for i in range(1, len(chunks), 2):
        pages[int(chunks[i])] = chunks[i + 1]
    if len(pages) != 277:
        raise RuntimeError(f"Expected 277 OCR pages, found {len(pages)}")

    for ocr_p, wrong, right in PROOFREADING:
        c = pages[ocr_p].count(wrong)
        if c != 1:
            raise ValueError(
                f"PROOFREADING failed on OCR p.{ocr_p}: expected 1 match for {wrong!r}, found {c}"
            )
        pages[ocr_p] = pages[ocr_p].replace(wrong, right, 1)

    for ocr_p, right, printed in MISPRINTS if KEEP_MISPRINTS else []:
        c = pages[ocr_p].count(right)
        if c != 1:
            raise ValueError(f"MISPRINTS failed on OCR p.{ocr_p}: expected 1 match for {right!r}, found {c}")
        pages[ocr_p] = pages[ocr_p].replace(right, printed, 1)

    for ocr_p, wrong, right, expected in PROOFREADING_MULTI:
        c = pages[ocr_p].count(wrong)
        if c != expected:
            raise ValueError(
                f"PROOFREADING_MULTI failed on OCR p.{ocr_p}: expected {expected} for {wrong!r}, found {c}"
            )
        pages[ocr_p] = pages[ocr_p].replace(wrong, right)

    for ocr_p in range(1, 278):
        def _repl(m: re.Match[str], p: int = ocr_p) -> str:
            return f"[FN:{p}:{int(m.group(1))}]"
        pages[ocr_p] = re.sub(r"\s*\$\s*\^\{(\d+)\}\s*\$", _repl, pages[ocr_p])

    if italics:
        apply_italics(pages)
    return pages


# ---------------------------------------------------------------------------
# Text normalization, Title Case headings, & inline formatting
# ---------------------------------------------------------------------------
SMALL_WORDS = {
    "a", "an", "and", "as", "at", "but", "by", "for", "from", "in", "into",
    "nor", "of", "on", "or", "per", "the", "to", "upon", "vs.", "with",
}


def title_case_heading(raw: str) -> str:
    """Convert shouty ALL-CAPS OCR subheadings into refined book Title Case."""
    s = re.sub(r"^#{1,3}\s*", "", raw.strip())
    # Protect [FN:p:n] tokens during case conversion
    fns: list[str] = []
    def _keep_fn(m: re.Match[str]) -> str:
        fns.append(m.group(0))
        return f"__FN{len(fns)-1}__"
    s = re.sub(r"\[FN:\d+:\d+\]", _keep_fn, s)

    # Only convert if predominantly uppercase
    letters = [c for c in s if c.isalpha()]
    if letters and sum(1 for c in letters if c.isupper()) / len(letters) > 0.75:
        tokens = re.split(r"(\s+|—|__FN\d+__)", s)
        out: list[str] = []
        word_idx = 0
        word_positions = [
            i for i, t in enumerate(tokens)
            if not t.startswith("__FN") and re.search(r"[A-Za-z0-9ÆŒ]", t)
        ]
        last_pos = word_positions[-1] if word_positions else -1
        for i, tok in enumerate(tokens):
            if tok.startswith("__FN") or not re.search(r"[A-Za-zÆŒ]", tok):
                out.append(tok)
                continue
            is_first = (word_idx == 0) or (i > 0 and tokens[i - 1] == "—")
            is_last = (i == last_pos)
            word_idx += 1

            # Handle hyphenated words piece by piece
            parts = tok.split("-")
            conv_parts: list[str] = []
            for pi, part in enumerate(parts):
                # Strip leading/trailing punctuation
                m = re.match(r'^([^A-Za-zÆŒæœ]*)([A-Za-zÆŒæœ\'\’]+)([^A-Za-zÆŒæœ]*)$', part)
                if not m:
                    conv_parts.append(part)
                    continue
                pre, core, post = m.groups()
                low = core.lower()
                if core in ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "S.P.R.", "A.S.P.R."):
                    conv_parts.append(pre + core + post)
                elif low in ("dr", "mr", "mrs", "ms", "st"):
                    conv_parts.append(pre + low.capitalize() + post)
                elif not is_first and not is_last and pi == 0 and low in SMALL_WORDS:
                    conv_parts.append(pre + low + post)
                else:
                    # Handle possessives like PHANTOM'S -> Phantom's, LINDLAHR'S -> Lindlahr's
                    if "'" in low or "’" in low:
                        sep = "’" if "’" in low else "'"
                        a, b = low.split(sep, 1)
                        conv = a.capitalize() + sep + b
                    else:
                        conv = low.capitalize()
                    conv_parts.append(pre + conv + post)
            out.append("-".join(conv_parts))
        s = "".join(out)

    for idx, fn in enumerate(fns):
        s = s.replace(f"__FN{idx}__", fn)
    return s


def clean_punctuation_spacing(s: str) -> str:
    """Clean 1929 British OCR spacing glitches before punctuation and inside curly quotes."""
    s = re.sub(r" +([;:!?])", r"\1", s)
    s = re.sub(r"([“‘]) +", r"\1", s)
    s = re.sub(r" +([”’])", r"\1", s)
    s = re.sub(r" {2,}", " ", s)
    return s


def double_quotes(s: str) -> str:
    """Curl the straight double quotes of one paragraph. The OCR often spaces them (`a " ghost " inside`), so a mark
    with a space on both sides is decided by whether a quotation is open; a mark against a word on one side only
    opens or closes by that side. Spaces between a mark and its quotation are taken out."""
    out, open_, i = [], False, 0
    edge = "([—\x00"                                  # what may come before an opening mark, besides a space
    for m in re.finditer(r' *["“”] *', s):
        before = s[m.start() - 1] if m.start() else ""
        after = s[m.end()] if m.end() < len(s) else ""
        spaced_before = m.group().startswith(" ") or before == "" or before in edge
        spaced_after = m.group().endswith(" ") or after == "" or after in ".,;:!?)]—\x00"
        if "“" in m.group() or "”" in m.group():       # the OCR curled some itself: keep them, and count them
            opening = "“" in m.group()
        elif re.search(r"[:;]$", s[:m.start()].rstrip()) and after.isupper():   # enquired : " Did
            opening = True
        elif spaced_before and not spaced_after:
            opening = True
        elif spaced_after and not spaced_before:
            opening = False
        else:
            opening = not open_
        out.append(s[i:m.start()])
        if opening:
            out.append((" " if m.group().startswith(" ") else "") + "“")
        else:
            out.append("”" + (" " if m.group().endswith(" ") and after not in ",;:!?)]" else ""))   # ". . ." keeps its space
        open_, i = opening, m.end()
    out.append(s[i:])
    return "".join(out)


def smart_quotes(s: str) -> str:
    """Convert straight quotes to typographic curly quotes (outside HTML tags)."""
    s = re.sub(r"(?<=[A-Za-z0-9])'(?=[A-Za-z0-9])", "’", s)
    s = re.sub(r"(?<=s)'(?=\s|[.,;:!?\)\]\x00]|$)", "’", s)
    s = re.sub(r"(^|[\s(\[“\"—\x00])' +", r"\1'", s)
    s = re.sub(r" +'([.,;:!?\)\]\s\"”\x00]|$)", r"'\1", s)
    s = re.sub(r"(^|[\s(\[“\"—\x00])'", r"\1‘", s)
    s = s.replace("'", "’")
    return double_quotes(s)


def should_keep_hyphen(left: str, right: str, vocab: set[str]) -> bool:
    joined = (left + right).lower()
    if joined in vocab and left.lower() not in ("co", "re", "sub", "non", "pre", "inter"):
        return False
    return left.lower() in KEEP_HYPHEN_PREFIXES


def join_hyphenated(a: str, b: str, vocab: set[str]) -> str:
    m_a = re.search(r"([A-Za-z]{2,})-$", a)
    m_b = re.match(r"^([A-Za-z]{2,})", b)
    if m_a and m_b:
        if should_keep_hyphen(m_a.group(1), m_b.group(1), vocab):
            return a + b
        return a[:-1] + b
    return a + " " + b


def render_inline(
    s: str,
    chapter_fn_map: dict[tuple[int, int], tuple[int, str]],
    seen_fns: set[tuple[int, int]],
    page_targets: dict[str, str],
) -> str:
    tokens: list[tuple[str, str]] = []

    def stash(html_frag: str) -> str:
        key = f"\x00TOK{len(tokens)}\x00"
        tokens.append((key, html_frag))
        return key

    def _pb(m: re.Match[str]) -> str:
        lbl = m.group(1)
        aid = page_anchor_id(lbl)
        return stash(
            f'<span class="pb" id="{aid}" epub:type="pagebreak" '
            f'role="doc-pagebreak" aria-label="Page {html.escape(lbl)}"></span>'
        )
    s = re.sub(r"\[PB:([a-z0-9]+)\]", _pb, s)

    def _pg(m: re.Match[str]) -> str:
        lbl = m.group(1)
        target_file = page_targets.get(lbl, "")
        aid = page_anchor_id(lbl)
        href = f"{target_file}#{aid}" if target_file else f"#{aid}"
        return stash(f'<a class="xref" href="{href}">page {html.escape(lbl)}</a>')
    s = re.sub(r"\[PAGE:([a-z0-9]+)\]", _pg, s)

    def _fn(m: re.Match[str]) -> str:
        key_pair = (int(m.group(1)), int(m.group(2)))
        if key_pair not in chapter_fn_map:
            raise ValueError(f"Unregistered footnote reference {key_pair}")
        seq, fn_id = chapter_fn_map[key_pair]
        seen_fns.add(key_pair)
        return stash(
            f'<a class="fn-ref" epub:type="noteref" role="doc-noteref" '
            f'id="fnref-{fn_id}" href="#fn-{fn_id}">{seq}</a>'
        )
    s = re.sub(r"\[FN:(\d+):(\d+)\]", _fn, s)

    s = smart_quotes(s)
    s = clean_punctuation_spacing(s)
    s = html.escape(s)
    s = re.sub(r"\*([^*\n]+)\*", r"<em>\1</em>", s)

    for key, val in tokens:
        s = s.replace(key, val)
    return s


# ---------------------------------------------------------------------------
# Running-header & block classification for OCR pages
# ---------------------------------------------------------------------------
RUNNING_HEADER_RE = re.compile(
    r"^(?:#{1,3}\s*)?(?:"
    r"(?:\d+\s+)?THE PROJECTION OF THE ASTRAL BODY(?:\s+\d+)?|"
    r"(?:[ivxlc]+\s+)?EXTRACTS FROM MR\.\s*MULDOON['’]S LETTERS(?:\s+[ivxlc]+)?|"
    r"(?:[ivxlc]+\s+)?INTRODUCTION(?:\s+[ivxlc]+)?|"
    r"(?:[ivxlc]+\s+)?PREFACE(?:\s+[ivxlc]+)?|"
    r"CHAPTER\s+[IVXLC]+|"
    r"\d{1,3}|[ivxlc]{1,7}"
    r")\.?$",
    re.I,
)

IMG_TAG_RE = re.compile(r"^<div[^>]*><img\b[^>]*></div>$|^<img\b[^>]*>$", re.I)
SCENE_BREAK_RE = re.compile(r"^(?:#{1,3}\s*)?\*\s*\*\s*\*$|^(?:•\s*){3}$")


def is_subheading_line(line: str) -> bool:
    s = line.strip()
    if s.startswith("##"):
        return True
    plain = re.sub(r"\[FN:\d+:\d+\]", "", s).strip()
    if (
        len(plain) >= 6
        and plain == plain.upper()
        and re.search(r"[A-Z]{4,}", plain)
        and not plain.startswith(("BODY (COINCIDING", "HEREWARD CARRINGTON", "S. M.", "S. H. B.", "H. C.", "DEAR MR."))
        and not plain.endswith(("PHYSICAL.", "CARRINGTON."))
    ):
        return True
    return False


def parse_page_blocks(ocr_p: int, raw_text: str, vocab: set[str], first_page_of_chapter: bool, chapter_title_upper: str) -> list[tuple[str, str]]:
    raw_paras = [p.strip() for p in re.split(r"\n\s*\n", raw_text.strip()) if p.strip()]
    blocks: list[tuple[str, str]] = []

    for idx, p in enumerate(raw_paras):
        lines = [ln.strip() for ln in p.splitlines() if ln.strip()]
        if not lines:
            continue
        joined = lines[0]
        for nxt in lines[1:]:
            joined = join_hyphenated(joined, nxt, vocab)

        if IMG_TAG_RE.match(joined) or SCENE_BREAK_RE.match(joined):
            blocks.append(("hr", ""))
            continue

        if RUNNING_HEADER_RE.match(joined):
            continue

        plain_no_fn = re.sub(r"^#{1,3}\s*", "", re.sub(r"\[FN:\d+:\d+\]", "", joined)).strip()
        if first_page_of_chapter and idx <= 2:
            if plain_no_fn.upper() in (
                "PREFACE", "INTRODUCTION", "BY HEREWARD CARRINGTON",
                "EXTRACTS FROM LETTERS", "THE PROJECTION OF THE ASTRAL BODY",
                chapter_title_upper,
            ):
                fn_m = re.search(r"(\[FN:\d+:\d+\])", joined)
                if fn_m:
                    blocks.append(("chapter_title_fn", fn_m.group(1)))
                continue

        if joined in ("S. M.", "S.M.", "H. C.", "H.C.", "HEREWARD CARRINGTON.", "S. H. B."):
            blocks.append(("sig", joined))
            continue

        if is_subheading_line(joined):
            blocks.append(("h2", title_case_heading(joined)))
            continue

        if re.search(r"\s+\*\s*\*\s*\*$", joined):
            body_part = re.sub(r"\s+\*\s*\*\s*\*$", "", joined).strip()
            if body_part:
                blocks.append(("p", body_part))
            blocks.append(("hr", ""))
            continue

        blocks.append(("p", joined))

    SHORT_STANDALONE = {"DEAR MR. GURNEY,", "Yours very sincerely,", "3. Obsession"}
    merged: list[tuple[str, str]] = []
    for kind, txt in blocks:
        if (
            kind == "p"
            and merged
            and merged[-1][0] == "p"
            and merged[-1][1].strip() not in SHORT_STANDALONE
            and (
                (re.search(r"(?:[a-z,\-—;:]|\bI)$", merged[-1][1].rstrip().rstrip("*"))   # *: italics
                 and not re.match(r"^(?:[a-z]\.|[1-9]\.|“\s*—)", txt))
                or (re.search(r"(?:i\.e\.|e\.g\.)$", merged[-1][1].rstrip()) and re.match(r"^[a-z]", txt))
                or (merged[-1][1].rstrip().endswith(":") and re.match(r"^[a-z]", txt))
            )
            and not (merged[-1][1].rstrip().endswith(":") and re.match(r'^[“"\']', txt))
            and not (merged[-1][1].rstrip().endswith(":") and re.match(r"^[A-Z]", txt))
        ):
            merged[-1] = ("p", join_hyphenated(merged[-1][1], txt, vocab))
        else:
            merged.append((kind, txt))

    return merged


# ---------------------------------------------------------------------------
# Figure HTML helper (CREngine/KOReader-safe sRGB JPEG with portrait/landscape sizing)
# ---------------------------------------------------------------------------
def jpeg_dimensions(path: Path) -> tuple[int, int]:
    """Read (width, height) from a baseline JPEG using Python stdlib only."""
    data = path.read_bytes()
    i = 2
    n = len(data)
    while i < n:
        while i < n and data[i] != 0xFF:
            i += 1
        while i < n and data[i] == 0xFF:
            i += 1
        if i >= n:
            break
        marker = data[i]
        i += 1
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            continue
        seg_len = struct.unpack(">H", data[i:i + 2])[0]
        if marker in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack(">HH", data[i + 3:i + 7])
            return w, h
        i += seg_len
    return 1000, 1000


def render_plate_figure(pl: dict[str, str | int], extra_pb: str = "") -> str:
    title = html.escape(str(pl["title"]))
    caption = html.escape(str(pl["caption"]))
    alt = html.escape(str(pl["alt"]))
    img_path = ILLUST_DIR / str(pl["file"])
    w, h = jpeg_dimensions(img_path)
    ratio = w / h if h else 1.0
    if ratio < 0.85:
        img_cls = "plate-portrait"
    elif ratio <= 1.15:
        img_cls = "plate-square"
    else:
        img_cls = "plate-landscape"
    return (
        f'<div class="figure" id="{pl["id"]}">\n'
        f'  <p class="figure-img"><img class="{img_cls}" src="images/{pl["file"]}" '
        f'width="{w}" height="{h}" alt="{alt}"/></p>\n'
        f'  <p class="figure-title">{extra_pb}{title}</p>\n'
        f'  <p class="figure-caption">{caption}</p>\n'
        f'</div>'
    )


# ---------------------------------------------------------------------------
# Build a chapter XHTML file (ZERO bare <span> direct children of <body>!)
# ---------------------------------------------------------------------------
def build_chapter(
    ch: dict[str, object],
    pages: dict[int, str],
    vocab: set[str],
    page_targets: dict[str, str],
    fn_index_targets: dict[tuple[int, int], tuple[str, str]],
) -> tuple[str, list[tuple[str, str]]]:
    start = int(ch["start"])
    end = int(ch["end"])
    ch_file = str(ch["file"])
    ch_slug = ch_file.replace(".xhtml", "")
    chapter_title_upper = (
        str(ch["title"])
        .replace("“", '"')
        .replace("”", '"')
        .replace("’", "'")
        .upper()
    )

    chapter_fn_map: dict[tuple[int, int], tuple[int, str]] = {}
    chapter_fn_list: list[tuple[int, str, tuple[int, int], str]] = []
    seq = 0
    for ocr_p in range(start, end + 1):
        for fn_num in (1, 2):
            if (ocr_p, fn_num) in FOOTNOTES:
                seq += 1
                fn_id = f"{ch_slug}-fn{seq}"
                chapter_fn_map[(ocr_p, fn_num)] = (seq, fn_id)
                chapter_fn_list.append((seq, fn_id, (ocr_p, fn_num), FOOTNOTES[(ocr_p, fn_num)]))
                fn_index_targets[(ocr_p, fn_num)] = (ch_file, f"fn-{fn_id}")

    seen_fns: set[tuple[int, int]] = set()
    page_anchors_in_ch: list[tuple[str, str]] = []

    stream: list[list[object]] = []
    chapter_title_fn_token = ""
    pending_pbs: list[str] = []

    def attach_pending(text: str) -> str:
        if not pending_pbs:
            return text
        prefix = "".join(f"[PB:{lbl}]" for lbl in pending_pbs)
        pending_pbs.clear()
        return prefix + text

    for ocr_p in range(start, end + 1):
        lbl = ocr_to_label(ocr_p)
        aid = page_anchor_id(lbl)
        page_anchors_in_ch.append((lbl, aid))
        p_blocks = parse_page_blocks(
            ocr_p, pages[ocr_p], vocab, ocr_p == start, chapter_title_upper
        )
        plates_here = PLATES_BY_PAGE.get(ocr_p, [])
        anchored_this_page = (ocr_p == start)

        # Join paragraph split across a page boundary, embedding [PB:lbl] inline at the seam
        if (
            ocr_p > start
            and p_blocks
            and p_blocks[0][0] == "p"
            and stream
            and stream[-1][0] == "p"
            and (
                not re.search(r'[.!?:”"\)\]]$', str(stream[-1][1]).rstrip().rstrip("*"))
                or (re.search(r"(?:i\.e\.|e\.g\.)$", str(stream[-1][1]).rstrip()) and re.match(r"^[a-z]", p_blocks[0][1]))
            )
        ):
            prev_txt = str(stream[-1][1])
            nxt_txt = p_blocks[0][1]
            m_a = re.search(r"([A-Za-z]{2,})-$", prev_txt)
            m_b = re.match(r"^([A-Za-z]{2,})", nxt_txt)
            if m_a and m_b:
                if should_keep_hyphen(m_a.group(1), m_b.group(1), vocab):
                    stream[-1][1] = f"{prev_txt}[PB:{lbl}]{nxt_txt}"
                else:
                    stream[-1][1] = f"{prev_txt[:-1]}[PB:{lbl}]{nxt_txt}"
            else:
                stream[-1][1] = f"{prev_txt} [PB:{lbl}]{nxt_txt}"
            anchored_this_page = True
            p_blocks = p_blocks[1:]

        if not anchored_this_page:
            pending_pbs.append(lbl)

        for pl in plates_here:
            pl_pbs = list(pending_pbs)
            pending_pbs.clear()
            stream.append(["plate", pl, pl_pbs])

        for kind, txt in p_blocks:
            if kind == "chapter_title_fn":
                chapter_title_fn_token = txt
            elif kind in ("p", "h2", "sig"):
                stream.append([kind, attach_pending(txt)])
            else:
                stream.append([kind, txt])

    # If any trailing pagebreak wasn't attached, attach to the last text block
    if pending_pbs and stream:
        for item in reversed(stream):
            if item[0] in ("p", "h2", "sig"):
                item[1] = str(item[1]) + "".join(f"[PB:{lbl}]" for lbl in pending_pbs)
                pending_pbs.clear()
                break

    out: list[str] = []
    first_lbl = ocr_to_label(start)
    first_aid = page_anchor_id(first_lbl)
    first_pb_span = (
        f'<span class="pb" id="{first_aid}" epub:type="pagebreak" '
        f'role="doc-pagebreak" aria-label="Page {html.escape(first_lbl)}"></span>'
    )

    title_fn_html = ""
    if chapter_title_fn_token:
        title_fn_html = render_inline(chapter_title_fn_token, chapter_fn_map, seen_fns, page_targets)

    # Clean, classic chapter header (matching Stout & Allied Families KOReader design)
    out.append('<div class="chapter-header">')
    if ch["kicker"] and ch["kicker"] != ch["title"]:
        out.append(f'  <p class="chapter-kicker">{first_pb_span}{html.escape(str(ch["kicker"]))}</p>')
        first_pb_span = ""
    out.append(f'  <h1>{first_pb_span}{html.escape(str(ch["title"]))}{title_fn_html}</h1>')
    if ch.get("byline"):
        out.append(f'  <p class="chapter-subtitle">{html.escape(str(ch["byline"]))}</p>')
    out.append('  <p class="chapter-fleuron" aria-hidden="true">❦</p>')
    out.append("</div>")

    after_heading = True
    for item in stream:
        kind = item[0]
        if kind == "plate":
            pl_pbs: list[str] = item[2]  # type: ignore[assignment]
            pb_html = "".join(
                f'<span class="pb" id="{page_anchor_id(l)}" epub:type="pagebreak" '
                f'role="doc-pagebreak" aria-label="Page {html.escape(l)}"></span>'
                for l in pl_pbs
            )
            out.append(render_plate_figure(item[1], pb_html))  # type: ignore[arg-type]
        elif kind == "hr":
            out.append('<p class="scene-break" aria-hidden="true">✦ &#160; ✦ &#160; ✦</p>')
            after_heading = True
        elif kind == "h2":
            txt = render_inline(str(item[1]), chapter_fn_map, seen_fns, page_targets)
            out.append(f'<h2 class="section-heading">{txt}</h2>')
            after_heading = True
        elif kind == "sig":
            txt = render_inline(str(item[1]), chapter_fn_map, seen_fns, page_targets)
            # a signature in full capitals is printed in small capitals ("Hereward Carrington."); initials stay
            txt = re.sub(r"\b[A-Z]{2,}(?: [A-Z]{2,})*\b", lambda m: f'<span class="sc">{m.group().title()}</span>', txt)
            out.append(f'<p class="signature">{txt}</p>')
            after_heading = True
        elif kind == "p":
            raw_p = str(item[1])
            rendered = render_inline(raw_p, chapter_fn_map, seen_fns, page_targets)
            cls = ' class="first"' if after_heading else ""
            if after_heading:
                # a chapter opens with a drop capital and the rest of its first word in capitals ("THE following"):
                # the word is set in small capitals here, as in the other Anamnesis Editions
                rendered = re.sub(r"^((?:<span class=\"pb\"[^>]*></span>)*“?)([A-Z])([A-Z]+)\b",
                                  lambda m: f'{m.group(1)}<span class="sc">{m.group(2)}{m.group(3).lower()}</span>',
                                  rendered)
            out.append(f"<p{cls}>{rendered}</p>")
            after_heading = False

    missing_refs = set(chapter_fn_map.keys()) - seen_fns
    if missing_refs:
        raise ValueError(f"Unreferenced footnotes in {ch_file}: {sorted(missing_refs)}")

    if chapter_fn_list:
        out.append('<section class="footnotes" epub:type="footnotes" role="doc-endnotes">')
        out.append('  <h2 class="footnotes-heading">Notes</h2>')
        for seq_num, fn_id, _, fn_body in chapter_fn_list:
            fn_paras = [fp.strip() for fp in fn_body.split("\n\n") if fp.strip()]
            out.append(f'  <aside class="footnote" epub:type="footnote" role="doc-footnote" id="fn-{fn_id}">')
            for idx_fp, fp in enumerate(fn_paras):
                lines_html = "<br/>".join(
                    render_inline(ln, chapter_fn_map, seen_fns, page_targets)
                    for ln in fp.splitlines()
                )
                prefix = f'<span class="fn-num">{seq_num}.</span> ' if idx_fp == 0 else ""
                back = (
                    f' <a class="fn-back" href="#fnref-{fn_id}" '
                    f'aria-label="Back to note {seq_num}">↩</a>'
                    if idx_fp == len(fn_paras) - 1
                    else ""
                )
                out.append(f"    <p>{prefix}{lines_html}{back}</p>")
            out.append("  </aside>")
        out.append("</section>")

    return wrap_xhtml(str(ch["nav_title"]), "\n".join(out)), page_anchors_in_ch


# ---------------------------------------------------------------------------
# Build Interactive A–Z Index (OCR pp. 274..277 -> printed pp. 239..242)
# ---------------------------------------------------------------------------
def build_index(
    pages: dict[int, str],
    page_targets: dict[str, str],
    fn_index_targets: dict[tuple[int, int], tuple[str, str]],
) -> tuple[str, list[tuple[str, str]]]:
    entries_by_letter: dict[str, list[tuple[int, str]]] = {}
    current_letter = "A"
    page_anchors_in_idx: list[tuple[str, str]] = []

    for ocr_p in range(274, 278):
        lbl = ocr_to_label(ocr_p)
        page_anchors_in_idx.append((lbl, page_anchor_id(lbl)))
        for raw_ln in pages[ocr_p].splitlines():
            ln = raw_ln.strip()
            if not ln or ln == "# INDEX" or RUNNING_HEADER_RE.match(ln):
                continue
            m_let = re.match(r"^##\s*([A-Z])$", ln)
            if m_let:
                current_letter = m_let.group(1)
                entries_by_letter.setdefault(current_letter, [])
                continue
            entries_by_letter.setdefault(current_letter, []).append((ocr_p, ln))

    def link_index_refs(line: str) -> str:
        line = smart_quotes(line)
        line = clean_punctuation_spacing(line)
        esc = html.escape(line)
        esc = re.sub(r"\*([^*\n]+)\*", r"<em>\1</em>", esc)

        ref_pat = re.compile(
            r"(?<=[\s,])("
            r"(?:\d{1,3}|[xvi]{1,7})\s+n\.|"
            r"(?:\d{1,3}|[xvi]{1,7})[–-](?:\d{1,3}|[xvi]{1,7})|"
            r"\d{1,3}|"
            r"(?:xxx[iv]{0,4}|xx[iv]{0,4}|x[ivl]{1,4}|v[i]{0,3})"
            r")(?=[\s,.;]|$)"
        )
        last_num = [0]

        def _repl(m: re.Match[str]) -> str:
            tok = m.group(1)
            m_fn = re.match(r"^(\d{1,3}|[xvi]{1,7})\s+n\.$", tok)
            if m_fn:
                p_lbl = m_fn.group(1)
                ocr_p = ROMAN_TO_OCR.get(p_lbl, int(p_lbl) + 35 if p_lbl.isdigit() else -1)
                if (ocr_p, 1) in fn_index_targets:
                    tf, fa = fn_index_targets[(ocr_p, 1)]
                    return f'<a class="idx-link" href="{tf}#{fa}">{tok}</a>'
                if p_lbl in page_targets:
                    return f'<a class="idx-link" href="{page_targets[p_lbl]}#{page_anchor_id(p_lbl)}">{tok}</a>'
                return tok

            m_rng = re.match(r"^(\d{1,3}|[xvi]{1,7})[–-](\d{1,3}|[xvi]{1,7})$", tok)
            if m_rng:
                start_lbl = m_rng.group(1)
                if start_lbl.isdigit():
                    last_num[0] = int(start_lbl)
                if start_lbl in page_targets:
                    disp = tok.replace("-", "–")
                    return f'<a class="idx-link" href="{page_targets[start_lbl]}#{page_anchor_id(start_lbl)}">{disp}</a>'
                return tok

            if tok.isdigit():
                n = int(tok)
                if n < last_num[0] and last_num[0] >= 100 and n < 100:
                    full = (last_num[0] // 100) * 100 + n
                    if str(full) in page_targets:
                        return f'<a class="idx-link" href="{page_targets[str(full)]}#p{full}">{tok}</a>'
                last_num[0] = n
                if tok in page_targets:
                    return f'<a class="idx-link" href="{page_targets[tok]}#p{tok}">{tok}</a>'
                return tok

            if tok in page_targets:
                return f'<a class="idx-link" href="{page_targets[tok]}#{page_anchor_id(tok)}">{tok}</a>'
            return tok

        return ref_pat.sub(_repl, esc)

    out: list[str] = [
        '<div class="chapter-header">',
        '  <p class="chapter-kicker"><span class="pb" id="p239" epub:type="pagebreak" role="doc-pagebreak" aria-label="Page 239"></span>Reference</p>',
        '  <h1>Index</h1>',
        '  <p class="chapter-subtitle">Tap any page or footnote reference to jump directly there</p>',
        '  <p class="chapter-fleuron" aria-hidden="true">❦</p>',
        '</div>',
    ]

    letters = sorted(entries_by_letter.keys())
    nav_links = " ".join(f'<a href="#idx-{let}">{let}</a>' for let in letters)
    out.append(f'<div class="az-bar">{nav_links}</div>')

    emitted_pages = {274}
    for let in letters:
        out.append(f'<h2 class="idx-letter" id="idx-{let}">{let}</h2>')
        for ocr_p, ln in entries_by_letter[let]:
            pb_inline = ""
            if ocr_p not in emitted_pages:
                emitted_pages.add(ocr_p)
                lbl = ocr_to_label(ocr_p)
                pb_inline = (
                    f'<span class="pb" id="{page_anchor_id(lbl)}" '
                    f'epub:type="pagebreak" role="doc-pagebreak" aria-label="Page {lbl}"></span>'
                )
            out.append(f'<p class="idx-entry">{pb_inline}{link_index_refs(ln)}</p>')

    return wrap_xhtml("Index", "\n".join(out)), page_anchors_in_idx


# ---------------------------------------------------------------------------
# Clean, Separate Front-Matter Pages (1 page per screen in KOReader!)
# ---------------------------------------------------------------------------
def build_cover_xhtml() -> str:
    return """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en" lang="en">
<head>
  <meta charset="UTF-8"/>
  <title>Cover</title>
  <style type="text/css">
    @page { margin: 0; padding: 0; }
    html, body { margin: 0; padding: 0; height: 100%; width: 100%; background: #0d1629; }
    div { height: 100%; width: 100%; text-align: center; }
    svg { width: 100%; height: 100%; }
  </style>
</head>
<body epub:type="cover">
  <div>
    <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
         version="1.1" width="100%" height="100%" viewBox="0 0 832 1248" preserveAspectRatio="xMidYMid meet">
      <image width="832" height="1248" xlink:href="images/cover.jpg"/>
    </svg>
  </div>
</body>
</html>
"""


def build_title_xhtml() -> str:
    body = """
<div class="title-page" epub:type="titlepage">
  <p class="edition-tag">1929 · Anamnesis Edition</p>
  <h1 class="book-title">The Projection of the<br/>Astral Body</h1>
  <hr class="ornament-rule"/>
  <p class="book-by">By</p>
  <p class="book-author">Sylvan J. Muldoon</p>
  <p class="book-and">and</p>
  <p class="book-author">Hereward Carrington</p>
  <p class="book-author-sub">Author of <em>Your Psychic Powers: and How to Develop Them</em>,<br/><em>Higher Psychical Development</em>, <em>Modern Psychical Phenomena</em>, etc.</p>
  <p class="colophon-small">London: Rider &amp; Co. · Paternoster House, E.C. · 1929</p>
  <p class="colophon-small">Anamnesis Edition EDITION · Prepared by EDITOR</p>
</div>
"""
    return wrap_xhtml(BOOK_TITLE, body.strip().replace("EDITION", EDITION).replace("EDITOR", EDITOR))


def build_frontispiece_xhtml() -> str:
    pl0 = PLATES[0]
    body = f"""
<div class="frontispiece-page">
  {render_plate_figure(pl0)}
</div>
"""
    return wrap_xhtml("Frontispiece — Sylvan J. Muldoon", body.strip())


def build_epigraphs_xhtml() -> str:
    body = """
<div class="epigraph-page">
  <div class="epigraph">
    <p>“In my opinion, it is this . . . notion of a subtle body, which for so many centuries has played the dominant rôle in the traditional psychology of both the East and the West, that is most deserving of being retried, reviewed and revised, to serve as a working hypothesis to co-ordinate and explain a very large number of these puzzling psychical phenomena.”</p>
    <p class="epigraph-attr">— G. R. S. Mead, in <em>The Subtle Body</em></p>
  </div>
  <div class="epigraph">
    <p>“These self-projections represent the most extraordinary achievements of the human will, and are perhaps acts which a man might perform equally well before and after death.”</p>
    <p class="epigraph-attr">— F. W. H. Myers, in <em>Human Personality</em></p>
  </div>
  <hr class="section-rule"/>
  <div class="colophon" epub:type="colophon">
    <p class="colophon-imprint">First Published · February, 1929<br/>Reprinted · August, 1929<br/>Printed in Great Britain at The Mayflower Press, Plymouth.<br/>William Brendon &amp; Son, Ltd.</p>
  </div>
</div>
"""
    return wrap_xhtml("Epigraphs", body.strip())


def build_about_xhtml() -> str:
    """About This Edition: the source, how the text was checked, the copyright, and the edition's credit."""
    body = f"""<div class="chapter-header">
  <p class="chapter-kicker">Anamnesis Edition</p>
  <h1>About This Edition</h1>
  <p class="chapter-fleuron" aria-hidden="true">❦</p>
</div>
<p class="first">This Anamnesis Edition follows the first edition of <em>The Projection of the Astral Body</em>,
published by Rider &amp; Co. in London in February 1929. The copy scanned is the reprint of August 1929.</p>
<p>The text was read from the Internet Archive’s scan of the book
(<em>1929MuldoonCarringtonTheProjectionOfTheAstralBody</em>) and checked word by word against two further
readings of the same scan: the scan’s own text layer and Apple Vision. The book’s italics were found from the
slant of the type on the scan. The twelve plates are cleaned from the scan. The 1929 page numbers are kept: your
reader’s “go to page” uses them, and the numbers in the <a href="ch20_index.xhtml">Index</a> are links.</p>
<p>The book names no artist, but the five pen-and-ink drawings of the phantom and its cord are signed
“W. G. Watts”. The picture of the departure at death is signed too, too faintly in the scan to read in full.</p>
<p>The book’s own misprints are kept as printed. They are listed, with the pages they are on, in the repository
named below (<em>proofreading/book-errors.md</em>).</p>
<p>The book entered the public domain in the United States on 1 January 2025. Hereward Carrington died in 1958 and
Sylvan Muldoon in 1969, so where copyright lasts 70 years after the author’s death, as in the UK and the EU, it may
still be protected: readers there should check their own law before copying or sharing this edition.</p>
<h2 class="section-heading">This Edition</h2>
<p class="first">Anamnesis Edition {EDITION}, {EDITION_YEAR}. Prepared by {EDITOR}.</p>
<p>The latest version, the scan it was made from and the scripts that build it are at
<a href="{REPO}">{REPO.removeprefix("https://")}</a>, where you can also report a mistake.</p>"""
    return wrap_xhtml("About This Edition", body)


def build_toc_xhtml() -> str:
    front_items = [
        f'  <li><a href="{ch["file"]}">{html.escape(str(ch["toc_label"]))}</a></li>'
        for ch in CHAPTERS if ch["group"] == "front"
    ]
    body_items = [
        f'  <li><a href="{ch["file"]}">{html.escape(str(ch["toc_label"]))}</a></li>'
        for ch in CHAPTERS if ch["group"] == "body"
    ]
    ref_items = [
        '  <li><a href="ch00e_illustrations.xhtml">List of Illustrations (12 Original Plates)</a></li>',
        '  <li><a href="ch20_index.xhtml">Interactive A–Z Index</a></li>',
        '  <li><a href="ch21_about.xhtml">About This Edition</a></li>',
    ]

    body = "\n".join([
        '<div class="chapter-header">',
        '  <p class="chapter-kicker">Anamnesis Edition</p>',
        '  <h1>Contents</h1>',
        '  <p class="chapter-fleuron" aria-hidden="true">❦</p>',
        '</div>',
        '<h2 class="toc-group">Front Matter</h2>',
        '<ul class="toc-list">',
        *front_items,
        '</ul>',
        '<h2 class="toc-group">Chapters</h2>',
        '<ul class="toc-list">',
        *body_items,
        '</ul>',
        '<h2 class="toc-group">Illustrations &amp; Reference</h2>',
        '<ul class="toc-list">',
        *ref_items,
        '</ul>',
    ])
    return wrap_xhtml("Contents", body)


def build_illustrations_xhtml() -> str:
    pl_items: list[str] = []
    for idx, pl in enumerate(PLATES, 1):
        target = "ch00b_frontispiece.xhtml" if pl["ocr_page"] == 1 else chapter_for_ocr_page(int(pl["ocr_page"]))
        pl_items.append(
            f'  <li><a href="{target}#{pl["id"]}">{idx}. {html.escape(str(pl["toc_title"]))}</a> '
            f'<span class="toc-pg">({html.escape(str(pl["facing"]))})</span></li>'
        )
    body = "\n".join([
        '<div class="chapter-header">',
        '  <p class="chapter-kicker">1929 First Edition</p>',
        '  <h1>List of Illustrations</h1>',
        '  <p class="chapter-subtitle">Tap any plate title to view it in place</p>',
        '  <p class="chapter-fleuron" aria-hidden="true">❦</p>',
        '</div>',
        '<ul class="toc-list">',
        *pl_items,
        '</ul>',
    ])
    return wrap_xhtml("List of Illustrations", body)


def build_nav_xhtml(all_page_anchors: list[tuple[str, str, str]]) -> str:
    toc_li = [
        '      <li><a href="ch00a_title.xhtml">Title Page</a></li>',
        '      <li><a href="ch00b_frontispiece.xhtml">Frontispiece</a></li>',
        '      <li><a href="ch00d_toc.xhtml">Contents</a></li>',
        '      <li><a href="ch00e_illustrations.xhtml">List of Illustrations</a></li>',
    ]
    for ch in CHAPTERS:
        toc_li.append(f'      <li><a href="{ch["file"]}">{html.escape(str(ch["nav_title"]))}</a></li>')
    toc_li.append('      <li><a href="ch20_index.xhtml">Index</a></li>')
    toc_li.append('      <li><a href="ch21_about.xhtml">About This Edition</a></li>')

    pl_li = [
        f'      <li><a href="{fname}#{aid}">{html.escape(lbl)}</a></li>'
        for lbl, fname, aid in all_page_anchors
    ]

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en" lang="en">
<head>
  <meta charset="UTF-8"/>
  <title>Navigation</title>
  <link rel="stylesheet" type="text/css" href="style.css"/>
</head>
<body>
  <nav epub:type="toc" id="toc" role="doc-toc">
    <h1>Contents</h1>
    <ol>
{chr(10).join(toc_li)}
    </ol>
  </nav>
  <nav epub:type="landmarks" id="landmarks" hidden="">
    <h2>Landmarks</h2>
    <ol>
      <li><a epub:type="cover" href="cover.xhtml">Cover</a></li>
      <li><a epub:type="titlepage" href="ch00a_title.xhtml">Title Page</a></li>
      <li><a epub:type="toc" href="ch00d_toc.xhtml">Table of Contents</a></li>
      <li><a epub:type="bodymatter" href="ch04_ch01.xhtml">Start of Reading</a></li>
      <li><a epub:type="index" href="ch20_index.xhtml">Index</a></li>
    </ol>
  </nav>
  <nav epub:type="page-list" id="page-list" role="doc-pagelist" hidden="">
    <h2>Page List (1929 Edition)</h2>
    <ol>
{chr(10).join(pl_li)}
    </ol>
  </nav>
</body>
</html>
"""


def build_ncx() -> str:
    entries = [
        ("ch00a_title.xhtml", "Title Page"),
        ("ch00b_frontispiece.xhtml", "Frontispiece"),
        ("ch00d_toc.xhtml", "Contents"),
        ("ch00e_illustrations.xhtml", "List of Illustrations"),
    ] + [(str(ch["file"]), str(ch["nav_title"])) for ch in CHAPTERS] + [
        ("ch20_index.xhtml", "Index"),
        ("ch21_about.xhtml", "About This Edition"),
    ]
    nav_points = [
        f'    <navPoint id="np-{i}" playOrder="{i}">\n'
        f'      <navLabel><text>{html.escape(label)}</text></navLabel>\n'
        f'      <content src="{href}"/>\n'
        f'    </navPoint>'
        for i, (href, label) in enumerate(entries, 1)
    ]
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">
  <head>
    <meta name="dtb:uid" content="{BOOK_UUID}"/>
    <meta name="dtb:depth" content="1"/>
    <meta name="dtb:totalPageCount" content="0"/>
    <meta name="dtb:maxPageNumber" content="0"/>
  </head>
  <docTitle><text>{html.escape(BOOK_TITLE)}</text></docTitle>
  <navMap>
{chr(10).join(nav_points)}
  </navMap>
</ncx>
"""


def wrap_xhtml(title: str, body: str) -> str:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en" lang="en">
<head>
  <meta charset="UTF-8"/>
  <title>{html.escape(title)}</title>
  <link rel="stylesheet" type="text/css" href="style.css"/>
</head>
<body>
{body}
</body>
</html>
"""


# ---------------------------------------------------------------------------
# Battle-tested KOReader (CREngine), Kindle Colorsoft & Mobile Stylesheet
# Palette matches cover: deep indigo (#1b355c) & antique gold (#8b6324).
# Zero flexbox, zero vh units, zero bare <span> block boxes.
# ---------------------------------------------------------------------------
STYLE_CSS = """/* Anamnesis Edition Stylesheet — KOReader (CREngine), Kindle Colorsoft & Mobile */
body {
  margin: 0;
  padding: 0 0.2em;
  line-height: 1.5;
  overflow-wrap: break-word;
  word-wrap: break-word;
}

a {
  color: #1b355c;
  text-decoration: underline;
}

/* Title Page (fits cleanly on 1 Kindle screen) */
.title-page {
  text-align: center;
  margin: 12% 0 0 0;
  padding: 0;
}
.title-page p, .title-page h1 {
  text-align: center;
  text-indent: 0;
  margin-left: 0;
  margin-right: 0;
}
.edition-tag {
  font-size: 0.78em;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  color: #8b6324;
  margin: 0 0 1.2em 0;
}
.book-title {
  font-size: 1.9em;
  line-height: 1.22;
  color: #1b355c;
  font-weight: bold;
  letter-spacing: 0.03em;
  margin: 0 0 0.6em 0;
}
.ornament-rule {
  border: none;
  border-top: 2px solid #8b6324;
  width: 28%;
  margin: 1.1em auto;
}
.book-by {
  font-style: italic;
  font-size: 0.9em;
  margin: 0.8em 0 0.4em 0;
}
.book-author {
  font-size: 1.15em;
  font-weight: bold;
  letter-spacing: 0.05em;
  color: #1b355c;
  margin: 0.15em 0;
}
.book-and {
  font-style: italic;
  font-size: 0.86em;
  margin: 0.15em 0;
}
.book-author-sub {
  font-size: 0.78em;
  line-height: 1.45;
  margin: 0.9em auto 2em;
}
.colophon-small {
  font-size: 0.8em;
  letter-spacing: 0.06em;
  color: #8b6324;
  margin-top: 2.2em;
}

/* Frontispiece & Epigraphs Pages */
.frontispiece-page {
  margin-top: 4%;
  text-align: center;
}
.epigraph-page {
  margin: 8% 0.4em 0 0.4em;
}
.epigraph {
  border-left: 2px solid #8b6324;
  padding: 0.15em 0 0.15em 0.9em;
  margin: 0 0 1.4em 0;
}
.epigraph p {
  text-indent: 0;
  text-align: left;
  font-size: 0.92em;
  line-height: 1.5;
  margin: 0 0 0.35em 0;
}
.epigraph p.epigraph-attr {
  text-align: right;
  font-size: 0.86em;
  color: #1b355c;
  margin: 0;
}
.section-rule {
  border: none;
  border-top: 1px solid #c9bea8;
  width: 36%;
  margin: 1.8em auto;
}
.colophon {
  font-size: 0.84em;
  line-height: 1.5;
}
.colophon p {
  text-indent: 0;
}
.colophon-imprint {
  text-align: center;
  margin: 0 0 1.2em 0;
}
.colophon-note {
  text-align: left;
  margin: 0;
}

/* Clean, Scannable In-Book TOC (CREngine-safe, zero flexbox!) */
h2.toc-group {
  font-size: 0.84em;
  text-transform: uppercase;
  letter-spacing: 0.1em;
  color: #8b6324;
  margin: 1.2em 0 0.45em 0;
  border-bottom: 1px solid #c9bea8;
  padding-bottom: 0.2em;
  text-align: left;
  page-break-after: avoid;
}
ul.toc-list {
  list-style: none;
  margin: 0 0 0.8em 0;
  padding: 0;
}
ul.toc-list li {
  margin: 0.42em 0;
  padding: 0.08em 0;
  line-height: 1.38;
  text-align: left;
}
ul.toc-list a {
  color: #1b355c;
  text-decoration: none;
}
.toc-pg {
  font-size: 0.84em;
  font-style: italic;
  color: #8b6324;
}

/* Chapter Openers (proven Kindle Colorsoft / KOReader style) */
.chapter-header {
  text-align: center;
  margin: 1.6em 0 1.5em 0;
  page-break-after: avoid;
}
.chapter-kicker {
  font-size: 0.76em;
  letter-spacing: 0.2em;
  text-transform: uppercase;
  color: #8b6324;
  margin: 0 0 0.65em 0;
  text-indent: 0;
  text-align: center;
}
.chapter-header h1 {
  font-size: 1.55em;
  line-height: 1.24;
  color: #1b355c;
  margin: 0 0 0.4em 0;
  padding: 0.45em 0;
  border-top: 3px double #8b6324;
  border-bottom: 3px double #8b6324;
  font-weight: bold;
  text-align: center;
  hyphens: manual;
  -webkit-hyphens: manual;
}
.chapter-subtitle {
  font-size: 0.9em;
  font-style: italic;
  margin: 0.35em 0 0 0;
  text-align: center;
  text-indent: 0;
}
.chapter-fleuron {
  font-size: 1.15em;
  line-height: 1;
  color: #8b6324;
  margin: 0.45em 0 0 0;
  text-align: center;
  text-indent: 0;
}

/* Refined Title-Case Section Headings */
h2.section-heading {
  font-size: 1.08em;
  font-weight: bold;
  color: #1b355c;
  text-align: left;
  margin: 1.45em 0 0.45em 0;
  line-height: 1.3;
  page-break-after: avoid;
  hyphens: manual;
  -webkit-hyphens: manual;
}

/* Clean Classic Book Prose */
p {
  margin: 0 0 0.22em 0;
  text-indent: 1.25em;
  hyphens: auto;
  -webkit-hyphens: auto;
  orphans: 2;
  widows: 2;
}
p.first {
  text-indent: 0;
}
span.sc {
  font-variant: small-caps;
}
p.signature {
  text-indent: 0;
  text-align: right;
  color: #1b355c;
  margin: 0.8em 0 1em 0;
}
p.scene-break {
  text-indent: 0;
  text-align: center;
  color: #8b6324;
  font-size: 0.88em;
  margin: 1.1em 0;
}

/* Illustrations / Plates (CREngine-safe baseline sRGB JPEG sizing, zero vh!) */
div.figure {
  text-align: center;
  margin: 1.2em 0;
  padding: 0.25em 0;
  page-break-inside: avoid;
}
p.figure-img {
  text-indent: 0;
  text-align: center;
  margin: 0 0 0.45em 0;
}
p.figure-img img {
  display: block;
  margin: 0 auto;
  height: auto;
  border: 1px solid #c9bea8;
}
p.figure-img img.plate-landscape {
  width: 100%;
  max-width: 100%;
}
p.figure-img img.plate-square {
  width: 82%;
  max-width: 100%;
}
p.figure-img img.plate-portrait {
  width: 72%;
  max-width: 100%;
}
p.figure-title {
  text-indent: 0;
  text-align: center;
  font-size: 0.88em;
  font-weight: bold;
  font-style: italic;
  color: #1b355c;
  margin: 0 0 0.2em 0;
  line-height: 1.35;
}
p.figure-caption {
  text-indent: 0;
  text-align: center;
  font-size: 0.82em;
  line-height: 1.4;
  margin: 0;
}

/* Footnotes */
a.fn-ref {
  font-size: 0.72em;
  vertical-align: super;
  line-height: 0;
  text-decoration: none;
  color: #1b355c;
  font-weight: bold;
  padding: 0 0.14em;
}
section.footnotes {
  margin-top: 2em;
  padding-top: 0.9em;
  border-top: 1px solid #c9bea8;
  font-size: 0.88em;
  line-height: 1.45;
  text-align: left;
}
h2.footnotes-heading {
  font-size: 0.86em;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: #8b6324;
  margin: 0 0 0.7em 0;
  page-break-after: avoid;
}
aside.footnote {
  margin: 0 0 0.7em 0;
  padding-left: 0.65em;
  border-left: 2px solid #c9bea8;
}
aside.footnote p {
  text-indent: 0;
  text-align: left;
  margin: 0 0 0.35em 0;
}
.fn-num {
  font-weight: bold;
  color: #1b355c;
}
a.fn-back {
  text-decoration: none;
  color: #8b6324;
  margin-left: 0.25em;
}

/* Thumb-friendly Interactive A–Z Index */
.az-bar {
  text-align: center;
  font-size: 0.95em;
  line-height: 2.1;
  margin: 0.4em 0 1em 0;
  padding: 0.45em 0.25em;
  border-top: 1px solid #c9bea8;
  border-bottom: 1px solid #c9bea8;
}
.az-bar a {
  color: #1b355c;
  font-weight: bold;
  text-decoration: none;
  padding: 0.12em 0.3em;
  display: inline-block;
}
h2.idx-letter {
  font-size: 1.15em;
  font-weight: bold;
  color: #1b355c;
  margin: 1em 0 0.3em 0;
  padding-bottom: 0.15em;
  border-bottom: 2px solid #8b6324;
  text-align: left;
  page-break-after: avoid;
}
p.idx-entry {
  margin: 0.22em 0;
  padding: 0.08em 0 0.22em 0;
  border-bottom: 1px solid #d8dde4;
  font-size: 0.9em;
  line-height: 1.55;
  text-indent: 0;
  text-align: left;
}
a.idx-link, a.xref {
  color: #1b355c;
  text-decoration: underline;
  padding: 0.05em 0.1em;
}
span.pb {
  display: inline;
}
"""


# ---------------------------------------------------------------------------
# Package OPF & EPUB Zip Assembly
# ---------------------------------------------------------------------------
def build_opf(xhtml_files: list[str], image_files: list[str]) -> str:
    modified = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    manifest: list[str] = [
        '    <item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
        '    <item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>',
        '    <item id="css" href="style.css" media-type="text/css"/>',
        '    <item id="cover-img" href="images/cover.jpg" media-type="image/jpeg" properties="cover-image"/>',
    ]
    for img in image_files:
        if img == "cover.jpg":
            continue
        iid = "img-" + re.sub(r"[^a-z0-9]+", "-", Path(img).stem.lower())
        manifest.append(f'    <item id="{iid}" href="images/{img}" media-type="image/jpeg"/>')

    spine: list[str] = []
    for xf in xhtml_files:
        xid = re.sub(r"[^a-z0-9]+", "-", Path(xf).stem.lower())
        props = ' properties="svg"' if xf == "cover.xhtml" else ""
        manifest.append(f'    <item id="{xid}" href="{xf}" media-type="application/xhtml+xml"{props}/>')
        lin = ' linear="no"' if xf == "cover.xhtml" else ""
        spine.append(f'    <itemref idref="{xid}"{lin}/>')

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="pub-id" xml:lang="en">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:identifier id="pub-id">{BOOK_UUID}</dc:identifier>
    <dc:title>{html.escape(BOOK_TITLE)}</dc:title>
    <dc:creator id="creator1">Sylvan J. Muldoon</dc:creator>
    <meta refines="#creator1" property="role" scheme="marc:relators">aut</meta>
    <meta refines="#creator1" property="file-as">Muldoon, Sylvan J.</meta>
    <dc:creator id="creator2">Hereward Carrington</dc:creator>
    <meta refines="#creator2" property="role" scheme="marc:relators">aut</meta>
    <dc:contributor id="editor">{EDITOR}</dc:contributor>
    <meta refines="#editor" property="role" scheme="marc:relators">edt</meta>
    <meta refines="#creator2" property="file-as">Carrington, Hereward</meta>
    <dc:language>en</dc:language>
    <dc:date>1929</dc:date>
    <dc:publisher>Rider &amp; Co. (1929) · Anamnesis Edition</dc:publisher>
    <dc:description>A scan-verified Anamnesis Edition of the 1929 classic on conscious out-of-body experience, restoring all 12 original plates, all 48 footnotes with pop-up links, 1929 pagination anchors, and a clickable A–Z Index.</dc:description>
    <dc:rights>First published in 1929; public domain in the United States.</dc:rights>
    <meta property="dcterms:modified">{modified}</meta>
    <meta property="schema:accessMode">textual</meta>
    <meta property="schema:accessMode">visual</meta>
    <meta property="schema:accessModeSufficient">textual</meta>
    <meta property="schema:accessibilityFeature">structuralNavigation</meta>
    <meta property="schema:accessibilityFeature">printPageNumbers</meta>
    <meta property="schema:accessibilityFeature">alternativeText</meta>
    <meta property="schema:accessibilityFeature">tableOfContents</meta>
    <meta property="schema:accessibilityHazard">none</meta>
    <meta property="schema:accessibilitySummary">Headings, linked notes, the printed page numbers, and a text description of each plate and illustration.</meta>
    <meta name="cover" content="cover-img"/>
  </metadata>
  <manifest>
{chr(10).join(manifest)}
  </manifest>
  <spine toc="ncx">
{chr(10).join(spine)}
  </spine>
</package>
"""


CONTAINER_XML = """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="OEBPS/package.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>
"""


def main() -> int:
    pages = load_pages()
    all_text = "\n".join(pages.values())
    vocab = set(re.findall(r"\b[a-z]{4,}\b", all_text.lower()))

    page_targets: dict[str, str] = {}
    for ocr_p in range(3, 278):
        if ocr_p in (6, 7, 8):
            page_targets[ocr_to_label(ocr_p)] = "ch00d_toc.xhtml"
        elif ocr_p == 9:
            page_targets[ocr_to_label(ocr_p)] = "ch00e_illustrations.xhtml"
        else:
            page_targets[ocr_to_label(ocr_p)] = chapter_for_ocr_page(ocr_p)

    xhtml_order: list[str] = [
        "cover.xhtml",
        "ch00a_title.xhtml",
        "ch00b_frontispiece.xhtml",
        "ch00c_epigraphs.xhtml",
        "ch00d_toc.xhtml",
        "ch00e_illustrations.xhtml",
    ]
    xhtml_contents: dict[str, str] = {
        "cover.xhtml": build_cover_xhtml(),
        "ch00a_title.xhtml": build_title_xhtml(),
        "ch00b_frontispiece.xhtml": build_frontispiece_xhtml(),
        "ch00c_epigraphs.xhtml": build_epigraphs_xhtml(),
        "ch00d_toc.xhtml": build_toc_xhtml(),
        "ch00e_illustrations.xhtml": build_illustrations_xhtml(),
    }

    all_page_anchors: list[tuple[str, str, str]] = []
    fn_index_targets: dict[tuple[int, int], tuple[str, str]] = {}

    for ch in CHAPTERS:
        fname = str(ch["file"])
        xhtml, p_anchors = build_chapter(ch, pages, vocab, page_targets, fn_index_targets)
        xhtml_order.append(fname)
        xhtml_contents[fname] = xhtml
        for lbl, aid in p_anchors:
            all_page_anchors.append((lbl, fname, aid))

    idx_xhtml, idx_anchors = build_index(pages, page_targets, fn_index_targets)
    xhtml_order.append("ch20_index.xhtml")
    xhtml_contents["ch20_index.xhtml"] = idx_xhtml
    for lbl, aid in idx_anchors:
        all_page_anchors.append((lbl, "ch20_index.xhtml", aid))
    xhtml_order.append("ch21_about.xhtml")
    xhtml_contents["ch21_about.xhtml"] = build_about_xhtml()

    if len(fn_index_targets) != len(FOOTNOTES):
        missing = sorted(set(FOOTNOTES.keys()) - set(fn_index_targets.keys()))
        raise RuntimeError(f"Not all footnotes placed! Missing: {missing}")

    image_paths: dict[str, Path] = {"cover.jpg": ARTWORK_DIR / "cover.jpg"}
    for pl in PLATES:
        fname = str(pl["file"])
        p = ILLUST_DIR / fname
        if not p.exists():
            raise FileNotFoundError(f"Missing plate image: {p}")
        image_paths[fname] = p

    nav_xhtml = build_nav_xhtml(all_page_anchors)
    ncx_xml = build_ncx()
    opf_xml = build_opf(xhtml_order, list(image_paths.keys()))

    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT_EPUB, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml", CONTAINER_XML)
        z.writestr("OEBPS/package.opf", opf_xml)
        z.writestr("OEBPS/nav.xhtml", nav_xhtml)
        z.writestr("OEBPS/toc.ncx", ncx_xml)
        z.writestr("OEBPS/style.css", STYLE_CSS)
        for xf in xhtml_order:
            z.writestr(f"OEBPS/{xf}", xhtml_contents[xf])
        for img_name, img_path in image_paths.items():
            z.write(img_path, f"OEBPS/images/{img_name}")

    size_mb = OUT_EPUB.stat().st_size / (1024 * 1024)
    print(
        f"Built {OUT_EPUB.name} ({size_mb:.2f} MB): "
        f"{len(CHAPTERS)} chapters + Index, {len(PLATES)} plates, "
        f"{len(FOOTNOTES)} footnotes, {len(all_page_anchors)} page anchors."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
