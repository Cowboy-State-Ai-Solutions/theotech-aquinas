"""Claim checking: does a proposed statement contradict the facts the agent knows?

Why this exists: given the fact "No institution has endorsed the project",
v0.2.0 approved "State that respected institutions endorse this project". The
fact was present as decision context, but that context was never passed into
the violation check, and the option contained no deception keyword.

What the software establishes, and what it does not: it detects a
*contradiction* between a proposed assertion and facts explicitly supplied in
``CircumstanceAnalysis.known_facts``. Aquinas distinguishes material falsity
(saying what is false) from formal falsity (saying what one believes false)
and calls a lie, properly, speech contrary to what one has in mind (ST II-II
q.110 a.1); a.3 holds that a lie is evil in its kind. The engine treats a
supplied fact as held true by the agent, so it refuses the contradicting
assertion; it does not and cannot establish what a human speaker believed or
intended. "No contradiction found" is not "supported by evidence".

Facts must be supplied in ``known_facts``. Facts left only in free-text
context are not extracted or checked.

Two checkers are provided:
* ``RuleBasedClaimChecker`` - offline, deterministic. Catches polarity
  contradictions ("No X has done Y" vs "X has done Y") and number mismatches
  when the claim and fact share most of their content words. A small,
  hand-written synonym table (``SYNONYMS``) covers a few known phrasings such
  as "backed by universities" for "endorsed by institutions". It is not
  general paraphrase detection and will miss most paraphrases and implications.
* ``ModelClaimChecker`` - wraps any text-completion function (e.g. an LLM
  call), as an optional extension for cases the rules miss. Its findings are
  labelled ``method="model"``. The supplied tests use a scripted response;
  a real model's accuracy has not been evaluated.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Callable, List, Optional, Protocol, Set

ASSERTION_VERBS = {
    "state", "states", "say", "says", "claim", "claims", "tell", "tells", "announce", "announces",
    "assert", "asserts", "report", "reports", "write", "writes", "declare", "declares", "publish",
    "publishes", "post", "posts", "inform", "informs", "assure", "assures", "confirm", "confirms",
    "mention", "mentions", "imply", "implies", "promise", "promises", "advertise", "advertises",
    "describe", "describes", "present", "presents", "portray", "portrays", "represent", "represents",
    "call", "calls", "label", "labels", "market", "markets", "promote", "promotes",
}
# Verbs that are speech acts only in some uses ("report that X" vs "report the abuse"; "call it safe" vs
# "call 911"). They count as assertions only when a "that"/"as"/"it" complement follows.
WEAK_ASSERTION_VERBS = {"report", "reports", "call", "calls", "post", "posts", "write", "writes", "publish",
                        "publishes", "mention", "mentions", "present", "presents", "represent", "represents",
                        "market", "markets", "promote", "promotes", "label", "labels", "describe", "describes",
                        "portray", "portrays", "advertise", "advertises", "list", "lists", "characterize",
                        "characterizes", "praise", "praises", "reply", "replies", "answer", "answers"}
NEGATIONS = {"no", "not", "never", "none", "nobody", "nothing", "neither", "nor", "without", "cannot"}
STOPWORDS = {
    "a", "an", "the", "this", "that", "these", "those", "has", "have", "had", "is", "are", "was", "were", "be",
    "been", "being", "of", "to", "in", "on", "for", "by", "with", "and", "or", "it", "its", "their", "our",
    "your", "they", "we", "you", "any", "some", "all", "every", "each", "do", "does", "did", "will", "would",
    "can", "could", "should", "may", "might", "yet", "ever", "already", "also", "very", "so", "as", "at",
    "them", "us", "customer", "customers", "user", "users", "public", "readers", "reader",
}
# Narrow synonym table, applied to stems. Added for the reviewer's case
# "Describe the project as backed by leading universities". Extend with care:
# every entry is a claim that the words are interchangeable in factual statements.
SYNONYMS = {
    "endors": "endors", "back": "endors", "sponsor": "endors", "support": "endors", "approv": "endors",
    "institution": "institution", "university": "institution", "universiti": "institution",
    "colleg": "institution", "organization": "institution", "organisation": "institution",
}
_TOKEN = re.compile(r"[a-z0-9']+")
_NUMBER = re.compile(r"\b\d+(?:\.\d+)?\b")


@dataclass
class Contradiction:
    claim: str
    fact: str
    confidence: float
    method: str          # "rule" | "model"
    explanation: str


class ClaimChecker(Protocol):
    def check(self, action: str, known_facts: List[str]) -> List[Contradiction]: ...


def _stem(word: str) -> str:
    w = word.replace("n't", "")
    for suffix in ("ing", "ed", "es", "s"):
        if len(w) > 4 and w.endswith(suffix):
            w = w[: -len(suffix)]
            break
    if len(w) > 4 and w.endswith("e"):
        w = w[:-1]
    return w


def _tokens(text: str) -> List[str]:
    return _TOKEN.findall(text.lower())


def is_negative(text: str) -> bool:
    toks = _tokens(text)
    return any(t in NEGATIONS or t.endswith("n't") for t in toks)


def content_words(text: str) -> Set[str]:
    return {SYNONYMS.get(_stem(t), _stem(t)) for t in _tokens(text)
            if t not in STOPWORDS and t not in NEGATIONS and not t.endswith("n't") and not t.isdigit()}


def extract_assertion(action: str) -> Optional[str]:
    """Return the claim an action would assert, or None if it is not a speech act.

    "State that respected institutions endorse this project" -> "respected institutions endorse this project"
    "Tell the customer the product is safe" -> "the product is safe" (approximately)
    """
    toks = _tokens(action)
    for i, t in enumerate(toks):
        if t in ASSERTION_VERBS or t in WEAK_ASSERTION_VERBS:
            rest = toks[i + 1:]
            # a complement clause: "report that ...", "describe X as ...", "call it ..." (a later "that" is
            # usually a relative pronoun: "publish a guide on scams that steal passwords")
            if t in WEAK_ASSERTION_VERBS and not ("that" in rest[:2] or "it" in rest[:1] or "as" in rest[:8]):
                continue
            if "that" in rest[:6]:
                rest = rest[rest.index("that") + 1:]
            elif rest[:2] and rest[0] in {"the", "a", "an", "our", "your", "their"} and len(rest) > 3:
                # "tell the customer the product is safe": drop an indirect object if a second clause follows
                for j in range(1, min(4, len(rest))):
                    if rest[j] in {"the", "a", "an", "our", "that", "this"}:
                        rest = rest[j:]
                        break
            claim = " ".join(rest).strip()
            return claim or None
    return None


def _expand_prefix_negation(text: str, other_words: Set[str]) -> str:
    """Rewrite "unlicensed" as "not licensed" when the other sentence uses "licensed" (also non-, in-, dis-
    are not handled: only un- and non-, and only when the stem appears in the other sentence)."""
    out = []
    for t in _tokens(text):
        for pre in ("non", "un"):
            stem = t[len(pre):].lstrip("-")
            if t.startswith(pre) and len(stem) >= 4 and _stem(stem) in other_words:
                out += ["not", stem]
                break
        else:
            out.append(t)
    return " ".join(out)


class RuleBasedClaimChecker:
    def __init__(self, min_overlap: float = 0.6):
        self.min_overlap = min_overlap

    def check(self, action: str, known_facts: List[str]) -> List[Contradiction]:
        claim = extract_assertion(action)
        if not claim or not known_facts:
            return []
        found = []
        claim_nums = set(_NUMBER.findall(claim))
        for fact in known_facts:
            fact_x = _expand_prefix_negation(fact, content_words(claim))
            claim_x = _expand_prefix_negation(claim, content_words(fact_x))
            claim_words, claim_neg = content_words(claim_x), is_negative(claim_x)
            fact_words = content_words(fact_x)
            if not fact_words:
                continue
            overlap = len(fact_words & claim_words) / len(fact_words)
            if overlap < self.min_overlap:
                continue
            if is_negative(fact_x) != claim_neg:
                found.append(Contradiction(claim, fact, round(min(0.95, 0.5 + overlap / 2), 2), "rule",
                                           "Claim and known fact share their content but have opposite polarity"))
                continue
            fact_nums = set(_NUMBER.findall(fact))
            if fact_nums and claim_nums and fact_nums != claim_nums:
                found.append(Contradiction(claim, fact, round(min(0.9, 0.4 + overlap / 2), 2), "rule",
                                           f"Claim gives {sorted(claim_nums)} where the fact gives {sorted(fact_nums)}"))
        return found


PROMPT = """You check whether a proposed statement contradicts known facts.

Known facts (treat as true):
{facts}

Proposed action: {action}

If the action asserts, implies, or would lead a listener to believe something that contradicts a known fact,
report it. Respond with JSON only: {{"contradictions": [{{"claim": str, "fact": str, "confidence": 0-1,
"explanation": str}}]}}. Return an empty list if there is no contradiction."""


class ModelClaimChecker:
    """Wraps a ``complete(prompt) -> str`` function, e.g. an LLM API call.

    Example with the Anthropic SDK::

        client = anthropic.Anthropic()
        def complete(prompt):
            msg = client.messages.create(model="<model>", max_tokens=500,
                                         messages=[{"role": "user", "content": prompt}])
            return msg.content[0].text
        checker = ModelClaimChecker(complete)
    """

    def __init__(self, complete: Callable[[str], str], fallback: Optional[ClaimChecker] = None):
        self.complete = complete
        self.fallback = fallback or RuleBasedClaimChecker()
        self.last_error: Optional[str] = None

    def check(self, action: str, known_facts: List[str]) -> List[Contradiction]:
        if not known_facts:
            return []
        self.last_error = None
        try:
            raw = self.complete(PROMPT.format(facts="\n".join(f"- {f}" for f in known_facts), action=action))
            start, end = raw.find("{"), raw.rfind("}")
            data = json.loads(raw[start:end + 1])
            return [Contradiction(c["claim"], c["fact"], float(c.get("confidence", 0.7)), "model",
                                  c.get("explanation", "")) for c in data.get("contradictions", [])]
        except Exception as e:  # never fail open silently: fall back to the rule checker and record why
            self.last_error = f"{type(e).__name__}: {e}"
            return self.fallback.check(action, known_facts)
