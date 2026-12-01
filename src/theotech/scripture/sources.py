"""Readings from Aquinas's own exegesis and from the Catena Aurea.

Every reading here was located in an online edition, read, and summarised in
plain words (not quoted at length). Paragraph numbers follow the online
editions cited. **None has yet been checked by a person against a printed
edition**, so every provenance is ``verified=False`` and the readings are
*untrusted*: they are shown in interpretations but never become argument
premises or formation exemplars until a named reviewer verifies them with
``verify_source_reading``. This is the "checked by a person" policy applied
to the project's own additions.

Sources:
* Super Ioannem (Commentary on John), English at isidore.co (Larcher/Weisheipl tr.)
* Super ad Galatas (Commentary on Galatians), English at aquinas.cc
* Summa Theologiae, English at ccel.org (Fathers of the English Dominican Province)
* Catena Aurea, English at clerus.org ("Golden Chain"; the page names no
  translator. The standard English is the Oxford translation ed. J. H. Newman,
  1841-45.)
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import date
from typing import List, Optional

from .canon import parse_reference
from .models import Provenance, ProvenanceKind, Reading, Sense

PENDING = "Located online and summarised by Claude (AI) on 2026-11-30; awaiting human review against a printed edition."

AQ, FATHERS = ProvenanceKind.THOMAS_AQUINAS, ProvenanceKind.PATRISTIC


@dataclass
class SourceEntry:
    passage: str                 # must match a curated literal reading (modern numbering)
    sense: Sense
    summary: str
    kind: ProvenanceKind
    citation: str
    url: str
    fulfilled_in: List[str] = field(default_factory=list)
    virtues: List[str] = field(default_factory=list)
    theme: str = ""


SOURCE_ENTRIES: List[SourceEntry] = [
    SourceEntry(
        "Numbers 21:4-9", Sense.ALLEGORICAL,
        "Serpents are poisonous but the bronze serpent was not, though it bore a poisonous serpent's likeness; so "
        "Christ had no sin, which is a poison, but had 'the likeness of sinful flesh' (Romans 8:3).",
        AQ, "Aquinas, Super Ioannem c.3 lect.2 n.473 (on John 3:14)", "https://isidore.co/aquinas/english/John3.htm",
        ["John 3:14-15"], theme="bronze_serpent"),
    SourceEntry(
        "Numbers 21:4-9", Sense.MORAL,
        "Whoever looked on the bronze serpent was freed from poison and kept alive; whoever looks on the Son of Man "
        "lifted up, believing in Christ crucified, is freed from the poison of sin.",
        AQ, "Aquinas, Super Ioannem c.3 lect.2 n.475 (on John 3:15)", "https://isidore.co/aquinas/english/John3.htm",
        virtues=["fides"], theme="bronze_serpent"),
    SourceEntry(
        "Numbers 21:4-9", Sense.ALLEGORICAL,
        "Augustine: the lifting up of the serpent is the death of Christ. Theophylact: the figure had the serpent's "
        "form but not its poison, as Christ came in the likeness of sinful flesh without sin. Bede: the episode "
        "was a figure of the Passion and of man's salvation.",
        FATHERS, "Catena Aurea on John 3:14-15 (Augustine; Theophylact; Bede)",
        "https://www.clerus.org/bibliaclerusonline/EN/c5i.htm", ["John 3:14-15"], theme="bronze_serpent"),
    SourceEntry(
        "Jonah 1:17", Sense.ALLEGORICAL,
        "Rabanus: Jonah ('the dove') is a sign of Christ, on whom the Spirit descended, and the fish that swallowed "
        "him figures Christ's death. Chrysostom: Jonah was in the fish 'not in figure but in deed', so the sign "
        "confirms that Christ's death and burial were real. (Augustine and Jerome, in the same section, explain "
        "the 'three days and three nights' as a part reckoned for the whole.)",
        FATHERS, "Catena Aurea on Matthew 12:38-40 (Rabanus; Chrysostom; Augustine; Jerome)",
        "https://www.clerus.org/bibliaclerusonline/EN/c2g.htm", ["Matthew 12:40"], theme="sign_of_jonah"),
    SourceEntry(
        "Exodus 16:1-36", Sense.ALLEGORICAL,
        "The manna was real (a true miracle), but as a sign it was a figure of the spiritual bread, Christ. It came "
        "'from heaven' in the sense of the air; it gave no life, since those who ate it died, whereas the true "
        "bread gives life.",
        AQ, "Aquinas, Super Ioannem c.6 lect.4 nn.908-910 (on John 6:32-33)",
        "https://isidore.co/aquinas/english/John6.htm", ["John 6:32-33"], theme="manna"),
    SourceEntry(
        "Genesis 21:1-21", Sense.ALLEGORICAL,
        "Ishmael, born according to the nature of the flesh, signifies the Jewish people; Isaac, born beyond that "
        "nature from a barren and aged mother, signifies the Gentiles. Aquinas first rules out two misreadings: "
        "Abraham did not sin in begetting Ishmael, and Isaac was not conceived without carnal union.",
        AQ, "Aquinas, Super ad Galatas c.4 lect.7 n.251 (on Galatians 4:22-23)",
        "https://aquinas.cc/la/en/~Gal.C4.L7", ["Galatians 4:22-31"], theme="two_covenants"),
    SourceEntry(
        "Genesis 14:18-20", Sense.ALLEGORICAL,
        "Christ's priesthood is said to be 'according to the order of Melchisedech' because of the excellence of "
        "the true priesthood over the figural priesthood of the Law, shown when Abraham paid tithes to "
        "Melchisedech; Melchisedech also offered bread and wine (ad 2).",
        AQ, "ST III q.22 a.6 and ad 2", "https://www.ccel.org/ccel/aquinas/summa/summa.TP_Q22_A6.html",
        ["Hebrews 7:1-17"], theme="melchizedek"),
]

# Framework statement, not a reading of a passage: Super ad Galatas c.4 lect.7 n.254 says Scripture
# signifies in two ways (words signify things; those things signify further things). The first belongs
# to the literal or historical sense (which includes metaphor); the second to the mystical sense, which
# is allegorical, moral or anagogical. It illustrates them with "Let there be light" (Genesis 1:3).
FRAMEWORK_CITATIONS = ["ST I q.1 a.10", "Super ad Galatas c.4 lect.7 n.254"]


def build_source_readings(literal_readings: List[Reading]) -> List[Reading]:
    """Attach each source reading to the curated literal reading of its passage (rule R1)."""
    out: List[Reading] = []
    for e in SOURCE_ENTRIES:
        ref = parse_reference(e.passage)
        base = next((r for r in literal_readings if r.sense is Sense.LITERAL and r.passage == ref), None)
        if base is None:
            raise ValueError(f"No curated literal reading for {e.passage}; add one before attaching sources")
        out.append(Reading(ref, e.sense, e.summary,
                           [Provenance(e.kind, e.citation, verified=False, note=PENDING, source_url=e.url)],
                           founded_on=base.id, fulfilled_in=[parse_reference(f) for f in e.fulfilled_in],
                           theme=e.theme, virtues=list(e.virtues)))
    return out


def verify_source_reading(reading: Reading, reviewer: str, edition: str, on: Optional[date] = None) -> Reading:
    """Record that a named person checked the reading against a stated edition. Makes it trusted."""
    if not reviewer.strip() or not edition.strip():
        raise ValueError("A named reviewer and the edition checked are both required")
    when = (on or date.today()).isoformat()
    reading.provenance = [replace(p, verified=True, checked_by=reviewer,
                                  note=f"Checked by {reviewer} against {edition} on {when}")
                          for p in reading.provenance]
    return reading
