"""When the engine may decide on its own, and when it must ask a human.

Thomistic basis: docility - being taught by others - is an integral part of
prudence (ST II-II q.48), and good counsel (eubulia) is one of its potential
parts. A prudent agent seeks counsel when it cannot judge well alone; the
policy below is that disposition made explicit.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import FrozenSet, List

from theotech.conscience.models import MoralDoubtLevel


@dataclass
class EscalationPolicy:
    escalate_on_tie: bool = True
    escalate_on_doubt: FrozenSet[MoralDoubtLevel] = field(
        default_factory=lambda: frozenset({MoralDoubtLevel.SERIOUS_DOUBT, MoralDoubtLevel.PERPLEXITY}))
    min_moral_certainty: float = 0.5
    max_caution_intensity: float = 0.75       # strongest caution signal on the chosen option
    high_stakes: float = 0.8
    low_certainty: float = 0.4
    escalate_unchecked_assertions_at_high_stakes: bool = True
    # v0.3.0: an assertion checked against no facts is never "chosen" on the engine's own authority.
    # Facts left only in the situation text are not extracted, so this catches that case too.
    escalate_unchecked_assertions: bool = True
    # v0.6.0, off by default: with a single option there is nothing to compare it with, so an undetected
    # wrong cannot be caught by a tie. Turning this on sends every single-option decision to a person.
    escalate_sole_option: bool = False

    def reasons(self, *, tie: bool, doubt: MoralDoubtLevel, moral_certainty: float, max_caution: float,
                stakes: float, circumstance_certainty: float, unchecked_assertion: bool,
                option_count: int = 2) -> List[str]:
        out = []
        if tie and self.escalate_on_tie:
            out.append("Two or more options are morally indistinguishable to the engine")
        if doubt in self.escalate_on_doubt:
            out.append(f"Moral doubt is {doubt.value}; counsel is required (docility, ST II-II q.48)")
        if moral_certainty < self.min_moral_certainty:
            out.append(f"Moral certainty {moral_certainty:.2f} is below the policy minimum {self.min_moral_certainty:.2f}")
        if max_caution > self.max_caution_intensity:
            out.append(f"Caution signal {max_caution:.2f} on the chosen option exceeds {self.max_caution_intensity:.2f}")
        if stakes >= self.high_stakes and circumstance_certainty < self.low_certainty:
            out.append("High stakes with low certainty about the circumstances")
        if unchecked_assertion and (self.escalate_unchecked_assertions or
                                    (stakes >= self.high_stakes and self.escalate_unchecked_assertions_at_high_stakes)):
            prefix = "High-stakes assertion" if stakes >= self.high_stakes else "Assertion"
            out.append(f"{prefix} with no known facts supplied to check it against (facts in the situation "
                       "text are not read; supply them in known_facts)")
        if self.escalate_sole_option and option_count == 1:
            out.append("Only one option was offered, so the engine had nothing to compare it with")
        return out
