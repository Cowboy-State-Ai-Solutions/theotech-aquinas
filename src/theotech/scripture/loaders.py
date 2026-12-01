"""Load public-domain Bible texts into a TextSource.

Two texts are bundled as compact gzipped JSON (``theotech/scripture/data``):

* ``dra``: Douay-Rheims, 1899 American Edition (Challoner revision). Public domain.
* ``vulgate``: Clementine Vulgate (Latin). Public domain.

Both come from the USFX files in https://github.com/seven1m/open-bibles
(``eng-dra.usfx.xml``, ``lat-clementine.usfx.xml``), which list both as public
domain. Both use **Vulgate numbering** (e.g. Psalm 22 "The Lord ruleth me" in the
Douay is Psalm 23 in modern Bibles; Jonah 2:1 is the great fish, modern 1:17), so
references must be made with ``Versification.VULGATE``. The engine does not
guess a modern-to-Vulgate mapping; a mismatched request returns no text.

``parse_usfx`` rebuilds the JSON from the original XML (see
``scripts/build_bible_json.py``). It keeps only verse text: Strong's-number
``<w>`` wrappers, quotation ``<q>`` markers and footnote/cross-reference
elements (``<f>``, ``<x>``) are stripped.
"""

from __future__ import annotations

import gzip
import html
import json
import re
from pathlib import Path
from typing import Dict, Iterator, Optional, Tuple, Union

from .canon import Reference, Versification
from .engine import InMemoryTextSource

DATA_DIR = Path(__file__).parent / "data"

# USFX/Paratext book codes -> canonical names in canon.BOOKS
USFX_BOOKS: Dict[str, str] = {
    "GEN": "Genesis", "EXO": "Exodus", "LEV": "Leviticus", "NUM": "Numbers", "DEU": "Deuteronomy",
    "JOS": "Joshua", "JDG": "Judges", "RUT": "Ruth", "1SA": "1 Samuel", "2SA": "2 Samuel",
    "1KI": "1 Kings", "2KI": "2 Kings", "1CH": "1 Chronicles", "2CH": "2 Chronicles", "EZR": "Ezra",
    "NEH": "Nehemiah", "TOB": "Tobit", "JDT": "Judith", "EST": "Esther", "1MA": "1 Maccabees",
    "2MA": "2 Maccabees", "JOB": "Job", "PSA": "Psalms", "PRO": "Proverbs", "ECC": "Ecclesiastes",
    "SNG": "Song of Songs", "WIS": "Wisdom", "SIR": "Sirach", "ISA": "Isaiah", "JER": "Jeremiah",
    "LAM": "Lamentations", "BAR": "Baruch", "EZK": "Ezekiel", "DAN": "Daniel", "HOS": "Hosea",
    "JOL": "Joel", "AMO": "Amos", "OBA": "Obadiah", "JON": "Jonah", "MIC": "Micah", "NAM": "Nahum",
    "HAB": "Habakkuk", "ZEP": "Zephaniah", "HAG": "Haggai", "ZEC": "Zechariah", "MAL": "Malachi",
    "MAT": "Matthew", "MRK": "Mark", "LUK": "Luke", "JHN": "John", "ACT": "Acts", "ROM": "Romans",
    "1CO": "1 Corinthians", "2CO": "2 Corinthians", "GAL": "Galatians", "EPH": "Ephesians",
    "PHP": "Philippians", "COL": "Colossians", "1TH": "1 Thessalonians", "2TH": "2 Thessalonians",
    "1TI": "1 Timothy", "2TI": "2 Timothy", "TIT": "Titus", "PHM": "Philemon", "HEB": "Hebrews",
    "JAS": "James", "1PE": "1 Peter", "2PE": "2 Peter", "1JN": "1 John", "2JN": "2 John",
    "3JN": "3 John", "JUD": "Jude", "REV": "Revelation",
}

BUNDLED = {
    "dra": ("dra.json.gz", "Douay-Rheims (1899 American Edition)"),
    "vulgate": ("vulgate.json.gz", "Clementine Vulgate"),
}

_TOKEN = re.compile(r"<(/?)([A-Za-z]+)([^>]*?)(/?)>|([^<]+)")
_ATTR_ID = re.compile(r'\bid="([^"]*)"')
_SKIP = {"f", "x", "h", "toc", "id", "cl", "rem", "languageCode"}  # content never part of verse text


def parse_usfx(xml: str) -> Iterator[Tuple[str, int, int, str]]:
    """Yield ``(book, chapter, verse, text)`` from a USFX document."""
    book: Optional[str] = None
    chapter = 0
    verse: Optional[int] = None
    buf: list = []
    skip_depth = 0

    def flush():
        nonlocal verse, buf
        if book and verse is not None:
            text = re.sub(r"\s+", " ", html.unescape("".join(buf))).strip()
            text = re.sub(r"\s+([,;:.?!])", r"\1", text) if text else text
            if text:
                yield book, chapter, verse, text
        verse, buf = None, []

    for m in _TOKEN.finditer(xml):
        closing, tag, attrs, selfclose, text = m.groups()
        if text is not None:
            if verse is not None and not skip_depth:
                buf.append(text)
            continue
        if tag in _SKIP:
            if not selfclose:
                skip_depth += -1 if closing else 1
            continue
        if closing:
            if tag == "book":
                yield from flush()
                book = None
            continue
        if tag == "book":
            yield from flush()
            code = _ATTR_ID.search(attrs).group(1)
            book, chapter = USFX_BOOKS.get(code), 0
        elif tag == "c":
            yield from flush()
            chapter = int(_ATTR_ID.search(attrs).group(1))
        elif tag == "v":
            yield from flush()
            vid = _ATTR_ID.search(attrs).group(1)
            verse = int(re.match(r"\d+", vid).group(0))
        elif tag == "ve":
            yield from flush()
    yield from flush()


# The Clementine USFX puts two book prologues inside verse 1. They are not verse text,
# so they are split off and kept separately. Marker = where verse 1 proper begins.
_PROLOGUE_SPLIT = {"Sirach 1:1": "Omnis sapientia", "Lamentations 1:1": "Aleph "}


def usfx_to_verses(xml: str) -> Tuple[Dict[str, str], Dict[str, str]]:
    """Return ``(verses, prologues)``; ``verses`` is keyed like ``"John 3:16"``."""
    out: Dict[str, str] = {}
    prologues: Dict[str, str] = {}
    for book, ch, v, text in parse_usfx(xml):
        key = f"{book} {ch}:{v}"
        out[key] = f"{out[key]} {text}" if key in out else text
    for key, marker in _PROLOGUE_SPLIT.items():
        text = out.get(key, "")
        if text.startswith("Prologus ") and marker in text:
            i = text.index(marker)
            prologues[key.split(" 1:1")[0]] = text[len("Prologus "):i].strip()
            out[key] = text[i:].strip()
    return out, prologues


class BibleTextSource(InMemoryTextSource):
    """Indexed by (book, chapter) so lookups do not scan 35,000 verses."""

    def __init__(self, verses: Dict[str, str], translation: str, versification: Versification,
                 prologues: Optional[Dict[str, str]] = None):
        super().__init__(verses, translation, versification)
        self.prologues = dict(prologues or {})
        self._index: Dict[Tuple[str, int], Dict[int, str]] = {}
        for r, t in self.verses.items():
            self._index.setdefault((r.book, r.chapter), {})[r.verse_start or 0] = t

    def get_text(self, ref: Reference) -> Optional[str]:
        if ref.versification is not self.versification:
            return None
        chapter = self._index.get((ref.book, ref.chapter))
        if not chapter:
            return None
        if ref.verse_start is None:
            keys = sorted(chapter)
        else:
            keys = [v for v in sorted(chapter) if ref.verse_start <= v <= (ref.verse_end or ref.verse_start)]
        return " ".join(chapter[v] for v in keys) or None

    def verse_count(self) -> int:
        return len(self.verses)


def load_bible(name: str = "dra", path: Optional[Union[str, Path]] = None) -> BibleTextSource:
    """Load a bundled text (``"dra"`` or ``"vulgate"``), or a JSON/JSON.gz file of the same shape."""
    if path is None:
        if name not in BUNDLED:
            raise ValueError(f"Unknown bundled text {name!r}; choose from {sorted(BUNDLED)}")
        path = DATA_DIR / BUNDLED[name][0]
    path = Path(path)
    raw = gzip.decompress(path.read_bytes()) if path.suffix == ".gz" else path.read_bytes()
    data = json.loads(raw.decode("utf-8"))
    return BibleTextSource(data["verses"], data["translation"], Versification(data["versification"]),
                           data.get("prologues"))
