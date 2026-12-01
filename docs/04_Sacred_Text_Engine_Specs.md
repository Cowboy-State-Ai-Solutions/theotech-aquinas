# Sacred Text Engine — Technical Specification
*Component C of TheoTech: the senses of Scripture according to St. Thomas Aquinas*

**Status:** implemented and tested (`src/theotech/scripture/`, 20 tests in `tests/scripture/`). Every code reference below points to code that runs. Every Thomistic citation was checked against the text of the *Summa* ([New Advent](https://www.newadvent.org/summa/1001.htm)). Each New Testament cross-reference can be checked by opening the verse.

## Contents
1. [Purpose and scope](#1-purpose-and-scope)
2. [Thomistic foundation](#2-thomistic-foundation)
3. [Architecture](#3-architecture)
4. [Data model](#4-data-model)
5. [Hermeneutical rules (enforced)](#5-hermeneutical-rules-enforced)
6. [Seed corpus and provenance policy](#6-seed-corpus-and-provenance-policy)
   - 6a. [Readings from Aquinas and the *Catena Aurea*](#6a-readings-from-aquinas-and-the-catena-aurea-v030-opt-in)
7. [Texts, translations, and versification](#7-texts-translations-and-versification)
8. [AI interpreters: proposals in quarantine](#8-ai-interpreters-proposals-in-quarantine)
9. [Other religious traditions](#9-other-religious-traditions)
10. [Integration with the Virtue and Conscience engines](#10-integration-with-the-virtue-and-conscience-engines)
11. [Usage](#11-usage)
12. [Testing](#12-testing)
13. [Limitations and roadmap](#13-limitations-and-roadmap)
14. [Sources](#14-sources)

---

## 1. Purpose and scope

The engine gives TheoTech systems structured access to Scripture as Aquinas reads it. It does three things:

1. **Assembles** the readings of a passage in each sense (literal, allegorical, moral, anagogical) from a curated store where every reading carries its source.
2. **Validates** each interpretation against rules taken directly from ST I q.1 a.10, so the system cannot, for example, argue from an allegory or present an AI's guess as Church teaching.
3. **Feeds** the other engines. Literal precepts can become premises for the Moral Anxiety System. Moral exemplars feed the Virtue Tracking Engine.

What it is **not**: a generator of new exegesis. The engine's job is to carry readings that have sources, and to stop readings that don't from passing as authoritative. Any AI model plugged in can only *propose* (§8).

## 2. Thomistic foundation

Everything below is from **ST I q.1 a.10**, "Whether in Holy Scripture a word may have several senses?" (paraphrased; short phrases quoted).

| Point | What Aquinas says | Where it shows up in the engine |
|---|---|---|
| Literal sense | The first signification, "whereby words signify things." It is what the author intends, and the author of Scripture is God. | `Sense.LITERAL` |
| Spiritual sense | Here the *things* signified by the words themselves signify other things. It is "based on the literal, and presupposes it." | `Sense.is_spiritual`; `Reading.founded_on` |
| Allegorical | So far as "the things of the Old Law signify the things of the New Law." | Rule R2 |
| Moral (tropological) | The things done in Christ, or that signify Christ, are signs of what we ought to do. | `Sense.MORAL` |
| Anagogical | Things that signify what relates to eternal glory. | `Sense.ANAGOGICAL` |
| Reply 1 | "All the senses are founded on one — the literal — from which alone can any argument be drawn." Nothing necessary to faith is held only in a spiritual sense that Scripture does not state literally somewhere else. | Rules R1, R3; `Reading.usable_as_argument` |
| Reply 3 | The parabolical (figurative) sense belongs to the literal sense. "God's arm" literally means God's operative power, not a limb. Nothing false underlies the literal sense. | Figurative speech is recorded as LITERAL |

**Moral teaching stated outright belongs to the literal sense.** When the text itself states the lesson (John 13:15, "I have given you an example"), that lesson is what the author intends by the words, so it is literal and *can* ground argument. The spiritual moral sense covers events that *signify* conduct, as when St. Paul reads the wilderness events as written "for our correction" (1 Cor 10:6, 11). The seed data follows this distinction (§6).

**Classic illustration.** John Cassian, *Conferences* XIV.8, reads "Jerusalem" in four senses: historically, the city of the Jews; allegorically, the Church of Christ; anagogically, the heavenly city of God; tropologically, the soul of man ([CCEL](https://ccel.org/ccel/schaff/npnf211.iv.v.v.viii.html)). It is included as `engine.theme("Jerusalem")`, credited to Cassian, not Aquinas.

## 3. Architecture

```
                 ┌──────────────────────── SacredTextEngine ─────────────────────────┐
 reference ──▶   │ parse_reference ─▶ curated Reading store ─▶ tradition filter (R6)  │
 "Ex 12:1-14"    │        │                     │                       │             │
                 │   TextSource (opt.)    Interpreter (opt.) ──▶ quarantine (R5)     │
                 │        │                     │                       │             │
                 │        └──────────▶ FourfoldInterpretation ◀──────────┘             │
                 │                              │                                     │
                 │                       rules.validate (R1–R8)                       │
                 └──────────────────────────────┼─────────────────────────────────────┘
                                                ▼
                     bridge.premise_candidates ──▶ Moral Anxiety System (major premises)
                     bridge.formation_exemplars ─▶ Virtue Tracking Engine (exemplars)
```

| Module | Responsibility |
|---|---|
| `canon.py` | 73-book canon (46 OT, 27 NT) with Latin and English aliases; `Reference` parsing, containment and overlap; versification tag |
| `models.py` | `Sense`, `Provenance`, `Reading`, `Passage`, `FourfoldInterpretation`, `RuleViolation` |
| `typology.py` | Seed corpus (§6) and the Cassian theme example |
| `rules.py` | Rules R1–R8 and `validate()` |
| `engine.py` | `SacredTextEngine`, `TextSource`/`InMemoryTextSource`, `Interpreter` protocol, quarantine |
| `bridge.py` | `premise_candidates()` and `formation_exemplars()` linking to the other engines |

## 4. Data model

```python
class Sense(str, Enum):           # ST I q.1 a.10
    LITERAL, ALLEGORICAL, MORAL, ANAGOGICAL

@dataclass(frozen=True)
class Provenance:
    kind: ProvenanceKind          # scripture_itself | magisterial | patristic | thomas_aquinas
                                  # | scholarly | editor | model_generated
    citation: str                 # "1 Corinthians 5:7", "ST I q.1 a.10", "Cassian, Conferences XIV.8"
    verified: bool = True
    note: str = ""
    trusted -> verified and kind != model_generated

@dataclass
class Reading:
    passage: Reference
    sense: Sense
    summary: str
    provenance: List[Provenance]
    founded_on: Optional[str]     # id of the literal Reading (required for spiritual senses)
    fulfilled_in: List[Reference] # allegory/anagogy: what is signified
    virtues: List[str]            # VirtueType values
    principles: List[str]         # MoralPrinciple ids
    usable_as_argument -> sense == LITERAL and trusted
```

A `FourfoldInterpretation` holds the passage (with text, if a source is connected), readings grouped by sense, rule violations and notes. `is_valid` is false if any rule raised an error. `argument_premises()` returns only trusted literal readings.

## 5. Hermeneutical rules (enforced)

| Rule | Severity | Check | Basis |
|---|---|---|---|
| **R1** founded on literal | error | Every spiritual reading's `founded_on` points to a literal reading of the same passage | ST I q.1 a.10 & ad 1 |
| **R2** allegory runs from Old Law to New | error | Allegorical readings must be of OT passages and point only to NT realities | ST I q.1 a.10 |
| **R3** argument only from the literal | warning + structural | Spiritual readings never return `usable_as_argument`; principles attached to them raise a warning | ST I q.1 a.10 ad 1 |
| **R4** provenance required | error | Every reading cites at least one source | Engineering policy |
| **R5** model output is a proposal | warning + structural | AI readings are re-labelled `model_generated`, unverified; excluded from premises and exemplars | Engineering policy |
| **R6** tradition scope | error / filter | Texts of non-Christian traditions are read literally; spiritual senses are withheld | §9 |
| **R7** known identifiers | error | `virtues` and `principles` must exist in the other engines' registries | Integration integrity |
| **R8** one versification | warning | References in one interpretation must not mix Vulgate and modern numbering | §7 |

Rules marked *structural* are enforced by the data types themselves (`usable_as_argument`, quarantine), so they hold even if a caller ignores `violations`.

## 6. Seed corpus and provenance policy

**Policy.** A spiritual-sense reading enters the trusted store only with a checkable source. The seed holds only readings that **Scripture makes explicit itself**: a New Testament text interpreting an Old Testament event. The one exception is the Cassian theme example. Verse text is bundled separately (section 7). Readings from Aquinas's commentaries and the *Catena Aurea* are listed in section 6a.

| Passage | Literal (summary) | Spiritual readings and their sources |
|---|---|---|
| Exodus 12:1-14 | Passover lamb; blood on doorposts | **Allegory:** Christ our Pasch (1 Cor 5:7; John 19:36; John 1:29). **Moral:** keep the feast "with sincerity and truth" (1 Cor 5:8) → justice / truthfulness. **Anagogy:** the Lamb in glory, the marriage supper (Rev 5:12; 19:9) |
| Exodus 16 | Manna in the wilderness | **Allegory:** bread of life (John 6:31-35, 48-51). **Anagogy:** hidden manna (Rev 2:17) |
| Numbers 21:4-9 | Bronze serpent | **Allegory:** the Son of Man lifted up (John 3:14-15) |
| Jonah 1:17 (2:1 Vulg.) | Three days in the fish | **Allegory:** Matt 12:40 |
| Genesis 14:18-20 | Melchizedek, bread and wine | **Allegory:** priest for ever (Heb 5:6; 7:1-3) |
| Exodus 17:1-7 | Water from the rock | **Allegory:** "the rock was Christ" (1 Cor 10:4) |
| Exodus 14:21-31 | Crossing the Red Sea | **Allegory:** baptism (1 Cor 10:1-2) |
| Genesis 7 | The flood and the ark | **Allegory:** baptism (1 Pet 3:20-21) |
| Genesis 21:1-21 | Sarah and Hagar | **Allegory:** two covenants, which Paul himself calls "an allegory" (Gal 4:22-26). **Anagogy:** the Jerusalem above (Gal 4:26) |
| Numbers 11:4-34 | Craving in the wilderness | **Moral:** "examples for us" (1 Cor 10:6, 11) → temperance |
| Genesis 2:2-3 | God's sabbath rest | **Anagogy:** the sabbath rest that remains (Heb 4:4, 9-11) |
| Genesis 12:1-9 | Abram's call and journey | **Anagogy:** the heavenly country (Heb 11:13-16) |
| Exodus 20:12, 15, 16 | Precepts | **Literal precepts** → `social_harmony`, `property_respect`, `truthfulness` (usable as premises) |
| John 13:12-15; Matt 11:29; 1 Pet 2:21-23 | Christ's stated example | **Literal moral teaching** → charity and humility (a part of temperance); meekness and humility; patience (a part of fortitude) |

The virtue mappings for humility, meekness and patience follow the parts of the virtues in ST II-II q.143 (temperance) and q.128 (fortitude), the same as `theotech.virtue.registry`.

**Extending the corpus.** Add readings with `engine.add_reading(...)`. Use provenance kinds `patristic`, `thomas_aquinas` (e.g. the *Catena Aurea* or the biblical commentaries), `magisterial`, `scholarly` or `editor`. Set `verified=True` only after a person has checked the citation against the source.

## 6a. Readings from Aquinas and the *Catena Aurea* (v0.3.0, opt-in)

`SacredTextEngine(include_sources=True)` adds seven readings from `scripture/sources.py`. Each was found in an online edition, read, and **summarised in plain words** rather than quoted. Each is attached to the curated literal reading of its passage, as rule R1 requires.

**None has yet been checked by a person against a printed edition.** Every provenance is therefore `verified=False`, with a note saying so. The readings appear in interpretations but never become premises or formation exemplars. A reviewer verifies one with `verify_source_reading(reading, reviewer="Name", edition="…")`; that records who checked it and against what, and makes it trusted.

| Passage | Sense | Source (paragraph numbers as in the online edition) |
|---|---|---|
| Numbers 21:4-9 | Allegorical | Aquinas, *Super Ioannem* c.3 lect.2 n.473: the bronze serpent had a serpent's likeness without its poison, as Christ had the likeness of sinful flesh without sin |
| Numbers 21:4-9 | Moral (→ faith) | *Super Ioannem* c.3 lect.2 n.475: whoever looks on Christ lifted up, believing in him crucified, is freed from the poison of sin |
| Numbers 21:4-9 | Allegorical | *Catena Aurea* on John 3:14-15: Augustine, Theophylact, Bede |
| Jonah 1:17 | Allegorical | *Catena Aurea* on Matthew 12:38-40: Rabanus (Jonah a sign of Christ); Chrysostom ("not in figure but in deed") |
| Exodus 16 | Allegorical | *Super Ioannem* c.6 lect.4 nn.908-910: the manna was a real miracle and a figure of the true bread, which alone gives life |
| Genesis 21:1-21 | Allegorical | *Super ad Galatas* c.4 lect.7 n.251: Ishmael and Isaac as signs of two peoples, after ruling out two misreadings of the literal account |
| Genesis 14:18-20 | Allegorical | ST III q.22 a.6 and ad 2: Christ's priesthood "according to the order of Melchisedech" |

*Super ad Galatas* c.4 lect.7 n.254 is recorded as a framework citation beside ST I q.1 a.10. There Aquinas says words signify things and those things signify further things. The first belongs to the literal sense, which includes metaphor; the second is the mystical sense: allegorical, moral and anagogical.

The online editions used are isidore.co (*Super Ioannem*), aquinas.cc (*Super ad Galatas*), ccel.org (*Summa*) and clerus.org (*Catena Aurea*; the page names no translator).

## 7. Texts, translations, and versification

- **Bundled texts (v0.3.0).** `load_bible("dra")` loads the Douay-Rheims, 1899 American Edition (Challoner revision; 35,811 verses). `load_bible("vulgate")` loads the Clementine Vulgate (35,809 verses). Both cover all 73 books, are public domain, and ship as gzipped JSON of about 1.5 MB each in `scripture/data/`. They come from the USFX files in [open-bibles](https://github.com/seven1m/open-bibles). `scripts/build_bible_json.py` rebuilds them. The parser drops Strong's-number word tags, quotation markers, headings and notes.
- **Both texts use Vulgate numbering.** Use `engine.interpret("Jonah 2:1", versification=Versification.VULGATE)`. A modern-numbered request to a Vulgate source returns no text, with a note saying which numbering to use. The engine never guesses a conversion.
- **Curated readings use modern numbering.** They match only requests in the same numbering. When a reading has the same book and chapter number under the other numbering, the interpretation notes it.
- **Edition quirks, kept visible.**
  - The Clementine file put the prologues of Sirach and Lamentations inside verse 1. They are split off into `source.prologues`.
  - The two editions differ in 14 verse divisions; for example, the Douay has Genesis 5:32 and the Clementine file does not. Each source answers for its own divisions.
- **Other sources.** `TextSource` is a protocol. `InMemoryTextSource.from_json(path)` reads `{"translation", "versification", "verses": {"John 3:16": "..."}}`.
- **Versification.** Psalm numbering and some verse divisions differ between the Vulgate/Douay and Hebrew-based translations. For example, Jonah 1:17 in modern English Bibles is Jonah 2:1 in the Vulgate. Every `Reference` carries `versification`. A source answers only for its own numbering, so mismatches return no text instead of the wrong verse (R8 warns on mixing).

## 8. AI interpreters: proposals in quarantine

An LLM or other model can be plugged in through the `Interpreter` protocol (`propose(passage, sense, literal) -> List[Reading]`). It is called only when `include_proposals=True`, and only for senses with no curated reading. Whatever it returns is **quarantined**:

- Its provenance is replaced with `model_generated`, `verified=False`.
- Any citation the model claims, such as "Augustine, Sermon …", is kept only as a note reading *claimed citations (unverified)*. A model therefore cannot launder an invented quotation into a "patristic" source.
- Quarantined readings are `trusted == False`. They never become argument premises or virtue exemplars, and they raise R5 warnings.

A human editor can promote a proposal by re-adding it with real provenance after checking it.

## 9. Other religious traditions

The fourfold sense is a Christian hermeneutic: allegory, as Aquinas defines it, is the Old Law signifying the New. Applying it to the scriptures of other traditions would impose a Christological reading those traditions reject. So when `tradition` is not Christian (`interpret(ref, tradition="jewish")`):

- Only literal readings are returned. Spiritual readings are withheld, with a note citing R6, and any interpreter is asked only for the literal sense.
- The engine supports multi-faith work at the level Aquinas himself treats as shared by all rational people: the natural law (ST I-II q.94 a.2), which lives in the Moral Anxiety System, not in typology.

The Multi-Faith Integration component (D) should build on this boundary, not override it.

## 10. Integration with the Virtue and Conscience engines

```python
from theotech.scripture import premise_candidates, formation_exemplars

premise_candidates(engine.interpret("Exodus 20:16"))
# -> [PremiseCandidate(principle_id="truthfulness",
#                      principle_text="Lying is evil in itself; truth is to be kept in speech", ...)]

formation_exemplars(engine.interpret("1 Peter 2:21"))
# -> [FormationExemplar(virtue=VirtueType.FORTITUDO, usable_as_argument=True, ...)]
```

- `premise_candidates` draws **only from trusted literal readings** (R3). Principle ids are resolved against `ThomisticMoralPrincipleRegistry`.
- `formation_exemplars` draws from trusted readings in any sense, and records whether each one could also ground argument.
- R7 ensures every virtue or principle name a reading uses actually exists in those registries.

## 11. Usage

```python
from theotech.scripture import SacredTextEngine, Sense

engine = SacredTextEngine()
interp = engine.interpret("Exodus 12:1-14")
for sense in Sense:
    for r in interp.readings[sense]:
        print(sense.value, r.summary, [p.citation for p in r.provenance], r.usable_as_argument)

engine.types_fulfilled_in("John 6:35")   # reverse lookup -> the Exodus 16 manna reading
engine.theme("Jerusalem")                # Cassian's fourfold example
```

`examples/demo.py` runs the whole chain: a fourfold reading, then a literal premise, then a conscience judgment on a customer-disclosure case, then calibrated caution signals, then virtue strength, then an exemplar.

## 12. Testing

`tests/scripture/test_scripture.py` (20 tests) covers:
- canon size (46 + 27)
- reference parsing and its errors
- every seed reading being valid and sourced
- the fourfold Passover reading
- literal-only premises
- the reverse lookup
- integration with the virtue engine
- rejection of a New Testament allegory, an unfounded spiritual reading, a reading without a source, and an unknown virtue
- quarantine of an interpreter that fabricates a citation
- tradition scope
- the versification guard

v0.3.0 adds:
- `test_bible_texts.py` (9 tests): the full canon loaded; known verses in English and Latin; Vulgate numbering kept and modern requests refused; markup stripped; prologues split off; engine integration; the USFX parser on a sample.
- `test_sources.py` (4 tests): every source reading attaches to a literal reading and validates; unverified readings are shown but never used; human verification makes a reading usable; sources are opt-in.
- A test that readings with rule errors never reach premises or exemplars.

Run `pytest tests/scripture`.

## 13. Limitations and roadmap

- **Small seed.** 18 passages cover the main explicit New Testament typologies. There are also 7 readings from Aquinas and the *Catena Aurea*, all awaiting human verification (section 6a).
- **No automatic modern↔Vulgate mapping.** Psalm and verse numbering conversions are deliberately not guessed.
- **Literal summaries are short paraphrases by the curator,** not commentary. Mark richer literal exegesis with scholarly provenance.
- **Passage matching is by overlapping reference.** It does not match a theme across books unless readings are added for each passage.
- **The engine does not judge whether a reading is true.** It enforces where readings come from and how they are structured. Doctrinal review of new readings needs a qualified human.

## 14. Sources

- [ST I q.1 a.10 — senses of Scripture (New Advent)](https://www.newadvent.org/summa/1001.htm)
- [ST I-II q.94 — natural law (New Advent)](https://www.newadvent.org/summa/2094.htm)
- [ST II-II q.128 — parts of fortitude](https://www.newadvent.org/summa/3128.htm); [q.143 — parts of temperance](https://www.newadvent.org/summa/3143.htm)
- [John Cassian, Conferences XIV.8 (CCEL, NPNF II.11)](https://ccel.org/ccel/schaff/npnf211.iv.v.v.viii.html)
- [Aquinas, Commentary on John, ch. 3 (isidore.co)](https://isidore.co/aquinas/english/John3.htm); [ch. 6](https://isidore.co/aquinas/english/John6.htm)
- [Aquinas, Commentary on Galatians, c.4 lect.7 (aquinas.cc)](https://aquinas.cc/la/en/~Gal.C4.L7)
- [ST III q.22 a.6 (CCEL)](https://www.ccel.org/ccel/aquinas/summa/summa.TP_Q22_A6.html)
- [Catena Aurea on John 3 (clerus.org)](https://www.clerus.org/bibliaclerusonline/EN/c5i.htm); [on Matthew 12](https://www.clerus.org/bibliaclerusonline/EN/c2g.htm)
- [open-bibles: Douay-Rheims and Clementine Vulgate USFX (public domain)](https://github.com/seven1m/open-bibles)
