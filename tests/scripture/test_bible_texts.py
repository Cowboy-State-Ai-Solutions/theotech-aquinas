"""Bundled public-domain texts: Douay-Rheims (1899) and Clementine Vulgate, both in Vulgate numbering."""

import pytest

from theotech.scripture import SacredTextEngine, Versification, load_bible, parse_reference, usfx_to_verses

V = Versification.VULGATE


@pytest.fixture(scope="module")
def dra():
    return load_bible("dra")


@pytest.fixture(scope="module")
def vulgate():
    return load_bible("vulgate")


def test_full_canon_loaded(dra, vulgate):
    assert dra.verse_count() == 35811 and vulgate.verse_count() == 35809
    assert len({r.book for r in dra.verses}) == 73 == len({r.book for r in vulgate.verses})


@pytest.mark.parametrize("ref,english,latin", [
    ("Exodus 20:16", "Thou shalt not bear false witness against thy neighbour.",
     "Non loqueris contra proximum tuum falsum testimonium."),
    ("Matthew 5:37", "But let your speech be yea, yea: no, no: and that which is over and above these, is of evil.",
     "Sit autem sermo vester, est, est: non, non: quod autem his abundantius est, a malo est."),
])
def test_known_verses(dra, vulgate, ref, english, latin):
    r = parse_reference(ref, V)
    assert dra.get_text(r) == english and vulgate.get_text(r) == latin


def test_vulgate_numbering_is_kept(dra, vulgate):
    # Jonah 2:1 in the Vulgate/Douay is Jonah 1:17 in modern Bibles; Douay Psalm 22 is modern Psalm 23.
    assert dra.get_text(parse_reference("Jonah 2:1", V)).startswith("Now the Lord prepared a great fish")
    assert dra.get_text(parse_reference("Jonah 1:17", V)) is None
    assert "The Lord ruleth me" in dra.get_text(parse_reference("Psalms 22:1", V))
    assert vulgate.get_text(parse_reference("Psalms 22:1", V)).startswith("Psalmus David. Dominus regit me")
    # a modern-numbered request is refused rather than silently mapped
    assert dra.get_text(parse_reference("Jonah 2:1")) is None


def test_markup_is_stripped_and_ranges_join(dra):
    text = dra.get_text(parse_reference("Genesis 1:1-3", V))
    assert text.startswith("In the beginning God created heaven, and earth.") and "<" not in text
    assert text.endswith("And light was made.")


def test_prologues_are_not_verse_text(vulgate):
    assert vulgate.get_text(parse_reference("Sirach 1:1", V)).startswith("Omnis sapientia a Domino Deo est")
    assert vulgate.prologues["Sirach"].startswith("Multorum nobis et magnorum")
    assert vulgate.get_text(parse_reference("Lamentations 1:1", V)).startswith("Aleph Quomodo sedet")


def test_engine_with_bundled_text(dra):
    eng = SacredTextEngine(text_source=dra)
    i = eng.interpret("Exodus 20:16", versification=V)
    assert i.passage.text == "Thou shalt not bear false witness against thy neighbour."
    assert i.passage.translation.startswith("Douay-Rheims")
    miss = eng.interpret("Exodus 20:16")
    assert miss.passage.text is None and any("versification='vulgate'" in n for n in miss.notes)


def test_usfx_parser_on_a_small_sample():
    xml = ('<usfx><book id="JHN"><h>John</h><c id="1"/><p><v id="1" bcv="JHN.1.1"/><w s="G1">In</w> the '
           'beginning was the Word<f>note</f>.<ve/><v id="2"/>The same was in the beginning with God.<ve/></p>'
           '</book></usfx>')
    verses, prologues = usfx_to_verses(xml)
    assert verses == {"John 1:1": "In the beginning was the Word.", "John 1:2": "The same was in the beginning with God."}
    assert prologues == {}
