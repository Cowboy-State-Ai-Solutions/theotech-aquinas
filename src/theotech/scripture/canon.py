"""Canon and scripture references.

The 73-book Catholic canon (46 OT including the deuterocanonical books, 27 NT),
the canon Aquinas used. Psalm and some verse numbers differ between the
Vulgate/Douay and Hebrew-based translations; ``versification`` is recorded on
every reference so mismatched numbering is caught rather than silently mixed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Tuple


class Testament(str, Enum):
    __test__ = False  # stop pytest treating this as a test class
    OLD = "old"
    NEW = "new"


# (canonical name, testament, aliases)
BOOKS: List[Tuple[str, Testament, Tuple[str, ...]]] = [
    ("Genesis", Testament.OLD, ("gen", "gn")), ("Exodus", Testament.OLD, ("ex", "exod")),
    ("Leviticus", Testament.OLD, ("lev", "lv")), ("Numbers", Testament.OLD, ("num", "nm")),
    ("Deuteronomy", Testament.OLD, ("deut", "dt")), ("Joshua", Testament.OLD, ("josh", "jos")),
    ("Judges", Testament.OLD, ("judg", "jgs")), ("Ruth", Testament.OLD, ("ru",)),
    ("1 Samuel", Testament.OLD, ("1 sam", "1 sm", "1 kingdoms")), ("2 Samuel", Testament.OLD, ("2 sam", "2 sm", "2 kingdoms")),
    ("1 Kings", Testament.OLD, ("1 kgs", "3 kingdoms")), ("2 Kings", Testament.OLD, ("2 kgs", "4 kingdoms")),
    ("1 Chronicles", Testament.OLD, ("1 chr", "1 paralipomenon")), ("2 Chronicles", Testament.OLD, ("2 chr", "2 paralipomenon")),
    ("Ezra", Testament.OLD, ("ezr", "1 esdras")), ("Nehemiah", Testament.OLD, ("neh", "2 esdras")),
    ("Tobit", Testament.OLD, ("tob", "tb", "tobias")), ("Judith", Testament.OLD, ("jdt",)),
    ("Esther", Testament.OLD, ("est", "esth")), ("1 Maccabees", Testament.OLD, ("1 macc", "1 mc")),
    ("2 Maccabees", Testament.OLD, ("2 macc", "2 mc")), ("Job", Testament.OLD, ("jb",)),
    ("Psalms", Testament.OLD, ("ps", "psalm", "pss")), ("Proverbs", Testament.OLD, ("prov", "prv")),
    ("Ecclesiastes", Testament.OLD, ("eccl", "qoheleth")), ("Song of Songs", Testament.OLD, ("song", "canticle of canticles", "sg")),
    ("Wisdom", Testament.OLD, ("wis",)), ("Sirach", Testament.OLD, ("sir", "ecclesiasticus")),
    ("Isaiah", Testament.OLD, ("isa", "is", "isaias")), ("Jeremiah", Testament.OLD, ("jer", "jeremias")),
    ("Lamentations", Testament.OLD, ("lam",)), ("Baruch", Testament.OLD, ("bar",)),
    ("Ezekiel", Testament.OLD, ("ezek", "ez", "ezechiel")), ("Daniel", Testament.OLD, ("dan", "dn")),
    ("Hosea", Testament.OLD, ("hos", "osee")), ("Joel", Testament.OLD, ("jl",)), ("Amos", Testament.OLD, ("am",)),
    ("Obadiah", Testament.OLD, ("obad", "ob", "abdias")), ("Jonah", Testament.OLD, ("jon", "jonas")),
    ("Micah", Testament.OLD, ("mic", "mi", "micheas")), ("Nahum", Testament.OLD, ("nah", "na")),
    ("Habakkuk", Testament.OLD, ("hab", "hb", "habacuc")), ("Zephaniah", Testament.OLD, ("zeph", "zep", "sophonias")),
    ("Haggai", Testament.OLD, ("hag", "hg", "aggeus")), ("Zechariah", Testament.OLD, ("zech", "zec", "zacharias")),
    ("Malachi", Testament.OLD, ("mal", "malachias")),
    ("Matthew", Testament.NEW, ("matt", "mt")), ("Mark", Testament.NEW, ("mk", "mar")),
    ("Luke", Testament.NEW, ("lk", "luk")), ("John", Testament.NEW, ("jn", "joh")),
    ("Acts", Testament.NEW, ("acts of the apostles",)), ("Romans", Testament.NEW, ("rom", "rm")),
    ("1 Corinthians", Testament.NEW, ("1 cor",)), ("2 Corinthians", Testament.NEW, ("2 cor",)),
    ("Galatians", Testament.NEW, ("gal",)), ("Ephesians", Testament.NEW, ("eph",)),
    ("Philippians", Testament.NEW, ("phil",)), ("Colossians", Testament.NEW, ("col",)),
    ("1 Thessalonians", Testament.NEW, ("1 thess", "1 thes")), ("2 Thessalonians", Testament.NEW, ("2 thess", "2 thes")),
    ("1 Timothy", Testament.NEW, ("1 tim", "1 tm")), ("2 Timothy", Testament.NEW, ("2 tim", "2 tm")),
    ("Titus", Testament.NEW, ("ti", "tit")), ("Philemon", Testament.NEW, ("phlm", "philem")),
    ("Hebrews", Testament.NEW, ("heb",)), ("James", Testament.NEW, ("jas",)),
    ("1 Peter", Testament.NEW, ("1 pet", "1 pt")), ("2 Peter", Testament.NEW, ("2 pet", "2 pt")),
    ("1 John", Testament.NEW, ("1 jn",)), ("2 John", Testament.NEW, ("2 jn",)), ("3 John", Testament.NEW, ("3 jn",)),
    ("Jude", Testament.NEW, ("jud",)), ("Revelation", Testament.NEW, ("rev", "apocalypse", "apoc", "rv")),
]

_TESTAMENT: Dict[str, Testament] = {name: t for name, t, _ in BOOKS}
_ALIAS: Dict[str, str] = {}
for _name, _t, _aliases in BOOKS:
    for a in (_name, *_aliases):
        _ALIAS[a.lower().replace(".", "")] = _name

_REF = re.compile(r"^\s*((?:[123]\s*)?[A-Za-z][A-Za-z .]*?)\.?\s+(\d+)(?::(\d+)(?:\s*[-–]\s*(\d+))?)?\s*$")


class Versification(str, Enum):
    MODERN = "modern"   # Hebrew-based numbering (most modern English Bibles)
    VULGATE = "vulgate"  # Vulgate / Douay-Rheims numbering


@dataclass(frozen=True)
class Reference:
    book: str
    chapter: int
    verse_start: Optional[int] = None
    verse_end: Optional[int] = None
    versification: Versification = Versification.MODERN

    @property
    def testament(self) -> Testament:
        return _TESTAMENT[self.book]

    def __str__(self) -> str:
        s = f"{self.book} {self.chapter}"
        if self.verse_start:
            s += f":{self.verse_start}"
            if self.verse_end and self.verse_end != self.verse_start:
                s += f"-{self.verse_end}"
        return s

    def contains(self, other: "Reference") -> bool:
        if (self.book, self.chapter) != (other.book, other.chapter):
            return False
        if self.verse_start is None:
            return True
        lo, hi = self.verse_start, self.verse_end or self.verse_start
        olo, ohi = other.verse_start or lo, other.verse_end or other.verse_start or hi
        return lo <= olo and ohi <= hi

    def overlaps(self, other: "Reference") -> bool:
        if (self.book, self.chapter) != (other.book, other.chapter):
            return False
        if self.verse_start is None or other.verse_start is None:
            return True
        return not ((self.verse_end or self.verse_start) < other.verse_start
                    or (other.verse_end or other.verse_start) < self.verse_start)


def normalize_book(name: str) -> str:
    key = re.sub(r"\s+", " ", name.strip().lower().replace(".", ""))
    key = re.sub(r"^([123])\s*", r"\1 ", key)
    if key not in _ALIAS:
        raise ValueError(f"Unknown book: {name!r}")
    return _ALIAS[key]


def parse_reference(text: str, versification: Versification = Versification.MODERN) -> Reference:
    m = _REF.match(text)
    if not m:
        raise ValueError(f"Cannot parse reference: {text!r}")
    book, ch, vs, ve = m.groups()
    vs_i = int(vs) if vs else None
    ve_i = int(ve) if ve else None
    if vs_i and ve_i and ve_i < vs_i:
        raise ValueError(f"Verse range reversed in {text!r}")
    return Reference(normalize_book(book), int(ch), vs_i, ve_i, versification)


def book_count() -> Tuple[int, int]:
    return (sum(1 for _, t, _ in BOOKS if t == Testament.OLD), sum(1 for _, t, _ in BOOKS if t == Testament.NEW))
