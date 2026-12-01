"""Seed index of readings with verifiable provenance.

Design rule: the seed contains only spiritual-sense readings that Scripture
itself makes explicit (the New Testament reading an Old Testament event), plus
one classic patristic example. Every entry can be checked by opening the cited
verse. No verse *text* is bundled - load a public-domain translation through
a ``TextSource``.

Note on the moral sense: when Scripture *states* a moral lesson (e.g. John
13:15, "I have given you an example"), that lesson belongs to the literal
sense, because it is what the author intends by the words (ST I q.1 a.10).
Such passages are recorded as LITERAL readings carrying virtues, and can
ground argument. The *spiritual* moral sense is reserved for events that
signify what we ought to do (e.g. 1 Cor 10:6-11 reading the wilderness events).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .canon import Reference, Versification, parse_reference
from .models import Provenance, ProvenanceKind, Reading, Sense

SCRIPT = ProvenanceKind.SCRIPTURE_ITSELF
FRAME = Provenance(ProvenanceKind.THOMAS_AQUINAS, "ST I q.1 a.10")


def _src(*citations: str) -> List[Provenance]:
    return [Provenance(SCRIPT, c) for c in citations] + [FRAME]


@dataclass
class SeedEntry:
    passage: str
    literal: str
    literal_sources: List[str] = field(default_factory=list)
    allegorical: List[tuple] = field(default_factory=list)   # (summary, [fulfilled_in], [citations])
    moral: List[tuple] = field(default_factory=list)         # (summary, [virtues], [principles], [citations])
    anagogical: List[tuple] = field(default_factory=list)    # (summary, [citations])
    theme: str = ""
    versification: Versification = Versification.MODERN


SEED: List[SeedEntry] = [
    SeedEntry(
        "Exodus 12:1-14", theme="passover",
        literal="The LORD institutes the Passover: an unblemished lamb is slain, its blood is put on the doorposts, "
                "and the houses so marked are passed over.",
        allegorical=[("Christ is the true Paschal Lamb, sacrificed for us.",
                      ["1 Corinthians 5:7", "John 1:29", "John 19:36"], ["1 Corinthians 5:7", "John 19:36"])],
        moral=[("As the old leaven was purged for the feast, so we are to put away malice and keep the feast "
                "with sincerity and truth.", ["iustitia"], ["truthfulness"], ["1 Corinthians 5:8"])],
        anagogical=[("The Lamb who was slain is worshipped in glory; the blessed are called to the marriage "
                     "supper of the Lamb.", ["Revelation 5:12", "Revelation 19:9"])],
    ),
    SeedEntry(
        "Exodus 16:1-36", theme="manna",
        literal="God feeds Israel in the wilderness with bread from heaven, gathered daily.",
        allegorical=[("Christ is the true bread come down from heaven.", ["John 6:32-35", "John 6:48-51"],
                      ["John 6:31-35"])],
        anagogical=[("To him who overcomes will be given the hidden manna.", ["Revelation 2:17"])],
    ),
    SeedEntry(
        "Numbers 21:4-9", theme="bronze_serpent",
        literal="Moses sets up a bronze serpent on a pole; those bitten who look upon it live.",
        allegorical=[("As the serpent was lifted up, so must the Son of Man be lifted up, that believers may "
                      "have eternal life.", ["John 3:14-15"], ["John 3:14-15"])],
    ),
    SeedEntry(
        "Jonah 1:17", theme="sign_of_jonah",
        literal="Jonah is in the belly of the fish three days and three nights (Jonah 2:1 in Vulgate/Hebrew numbering).",
        allegorical=[("As Jonah was three days in the fish, so the Son of Man will be three days in the heart "
                      "of the earth.", ["Matthew 12:40"], ["Matthew 12:40"])],
    ),
    SeedEntry(
        "Genesis 14:18-20", theme="melchizedek",
        literal="Melchizedek, king of Salem and priest of God Most High, brings out bread and wine and blesses Abram.",
        allegorical=[("Christ is priest for ever according to the order of Melchizedek.",
                      ["Hebrews 5:6", "Hebrews 7:1-3"], ["Hebrews 7:1-3"])],
    ),
    SeedEntry(
        "Exodus 17:1-7", theme="rock",
        literal="At Horeb Moses strikes the rock and water flows for the people to drink.",
        allegorical=[("The spiritual rock that followed them was Christ.", ["1 Corinthians 10:4"],
                      ["1 Corinthians 10:4"])],
    ),
    SeedEntry(
        "Exodus 14:21-31", theme="red_sea",
        literal="Israel passes through the Red Sea on dry ground and is delivered from Egypt.",
        allegorical=[("Our fathers were baptized into Moses in the cloud and in the sea: a figure of baptism.",
                      ["1 Corinthians 10:1-2"], ["1 Corinthians 10:1-2"])],
    ),
    SeedEntry(
        "Genesis 7:1-24", theme="flood",
        literal="Noah and his household are saved in the ark through the waters of the flood.",
        allegorical=[("The few saved through water in the ark prefigure baptism, which now saves.",
                      ["1 Peter 3:20-21"], ["1 Peter 3:20-21"])],
    ),
    SeedEntry(
        "Genesis 21:1-21", theme="two_covenants",
        literal="Sarah bears Isaac, the son of promise; Hagar and Ishmael are sent away.",
        allegorical=[("These things are an allegory: the two women are two covenants, the free woman "
                      "corresponding to the Jerusalem above.", ["Galatians 4:22-26"], ["Galatians 4:24"])],
        anagogical=[("The Jerusalem above is free, and she is our mother.", ["Galatians 4:26"])],
    ),
    SeedEntry(
        "Numbers 11:4-34", theme="craving_in_the_wilderness",
        literal="The people crave meat in the wilderness; quail are given and a plague follows.",
        moral=[("These things happened as examples for us, that we should not desire evil things as they did.",
                ["temperantia"], [], ["1 Corinthians 10:6", "1 Corinthians 10:11"])],
    ),
    SeedEntry(
        "Genesis 2:2-3", theme="sabbath_rest",
        literal="God rests on the seventh day from all his work and blesses and hallows it.",
        anagogical=[("There remains a sabbath rest for the people of God; let us strive to enter that rest.",
                     ["Hebrews 4:4", "Hebrews 4:9-11"])],
    ),
    SeedEntry(
        "Genesis 12:1-9", theme="promised_land",
        literal="Abram leaves his country at God's call and journeys toward the land of Canaan.",
        anagogical=[("The patriarchs confessed themselves strangers on earth, seeking a better, heavenly country.",
                     ["Hebrews 11:13-16"])],
    ),
    # Precepts: moral teaching in the literal sense, usable as argument
    SeedEntry("Exodus 20:12", theme="decalogue", literal="Honour your father and your mother.",
              literal_sources=["Exodus 20:12"]),
    SeedEntry("Exodus 20:15", theme="decalogue", literal="You shall not steal.", literal_sources=["Exodus 20:15"]),
    SeedEntry("Exodus 20:16", theme="decalogue", literal="You shall not bear false witness against your neighbour.",
              literal_sources=["Exodus 20:16"]),
    # Moral lessons stated by the text itself -> literal sense, usable as argument
    SeedEntry(
        "John 13:12-15", theme="washing_of_feet",
        literal="Jesus washes the disciples' feet and says he has given them an example, that they should do as he has done.",
        literal_sources=["John 13:15"],
    ),
    SeedEntry(
        "Matthew 11:29", theme="meek_and_humble",
        literal="Jesus bids his hearers learn from him, for he is meek and humble of heart.",
        literal_sources=["Matthew 11:29"],
    ),
    SeedEntry(
        "1 Peter 2:21-23", theme="patience_in_suffering",
        literal="Christ suffered, leaving an example; when reviled he did not revile in return.",
        literal_sources=["1 Peter 2:21"],
    ),
]

# Virtues and principles stated by literal-sense passages
LITERAL_ANNOTATIONS: Dict[str, Dict[str, List[str]]] = {
    "John 13:12-15": {"virtues": ["caritas", "temperantia"], "principles": []},  # humility is a part of temperance
    "Matthew 11:29": {"virtues": ["temperantia"], "principles": []},           # meekness, humility
    "1 Peter 2:21-23": {"virtues": ["fortitudo"], "principles": []},           # patience is a part of fortitude
    "Exodus 12:1-14": {"virtues": [], "principles": []},
    "Exodus 20:12": {"virtues": ["iustitia"], "principles": ["social_harmony"]},     # piety, a part of justice
    "Exodus 20:15": {"virtues": ["iustitia"], "principles": ["property_respect"]},
    "Exodus 20:16": {"virtues": ["iustitia"], "principles": ["truthfulness"]},
}


@dataclass
class ThemeExample:
    theme: str
    readings: Dict[Sense, str]
    provenance: Provenance


# The classic fourfold example, not tied to one verse.
JERUSALEM = ThemeExample(
    theme="Jerusalem",
    readings={Sense.LITERAL: "the city of the Jews", Sense.ALLEGORICAL: "the Church of Christ",
              Sense.MORAL: "the soul of man", Sense.ANAGOGICAL: "the heavenly city of God"},
    provenance=Provenance(ProvenanceKind.PATRISTIC, "John Cassian, Conferences XIV.8"),
)


def build_seed_readings() -> List[Reading]:
    readings: List[Reading] = []
    for e in SEED:
        ref = parse_reference(e.passage, e.versification)
        ann = LITERAL_ANNOTATIONS.get(e.passage, {})
        lit_prov = [Provenance(SCRIPT, c) for c in (e.literal_sources or [e.passage])]
        lit = Reading(ref, Sense.LITERAL, e.literal, lit_prov, theme=e.theme,
                      virtues=list(ann.get("virtues", [])), principles=list(ann.get("principles", [])))
        readings.append(lit)
        for summary, fulfilled, cites in e.allegorical:
            readings.append(Reading(ref, Sense.ALLEGORICAL, summary, _src(*cites), founded_on=lit.id,
                                    fulfilled_in=[parse_reference(f) for f in fulfilled], theme=e.theme))
        for summary, virtues, principles, cites in e.moral:
            readings.append(Reading(ref, Sense.MORAL, summary, _src(*cites), founded_on=lit.id, theme=e.theme,
                                    virtues=list(virtues), principles=list(principles)))
        for summary, cites in e.anagogical:
            readings.append(Reading(ref, Sense.ANAGOGICAL, summary, _src(*cites), founded_on=lit.id,
                                    fulfilled_in=[parse_reference(c) for c in cites], theme=e.theme))
    return readings
