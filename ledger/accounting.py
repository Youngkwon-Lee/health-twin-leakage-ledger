# SPDX-License-Identifier: Apache-2.0
"""Recipient-relative leakage accounting and the release policy.

The ledger is patient-held and append-only in the proposal; here it is an
in-memory record of every accounted release. Leakage is scored relative to
each recipient's declared prior knowledge: a claim about something the
recipient already knows adds little, so it costs little against the budget.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .claims import Claim, coarsen, drop, generalise
from .twin import ATTRIBUTES


@dataclass(frozen=True)
class Recipient:
    name: str
    # Fraction of each attribute the recipient is assumed to already know
    # (0 = no prior knowledge, 1 = already knows). Demo values.
    prior_knowledge: dict[str, float]
    # Evidence the adversary starts with from that prior knowledge.
    prior_evidence: dict[str, float]
    # Patient-set cumulative leakage budget across all releases.
    budget: float


RECIPIENTS = (
    Recipient(
        name="patient",
        prior_knowledge={a: 1.0 for a in ATTRIBUTES},
        prior_evidence={a: 0.0 for a in ATTRIBUTES},  # knows own truth; see adversary
        budget=float("inf"),
    ),
    Recipient(
        name="new_clinician",
        prior_knowledge={a: 0.0 for a in ATTRIBUTES},
        prior_evidence={a: 0.0 for a in ATTRIBUTES},
        budget=6.0,
    ),
    Recipient(
        name="insurer",
        # Holds claims data: already knows much about claim behaviour and
        # some comorbidity, little about the rest.
        prior_knowledge={
            "second_surgery": 0.2,
            "diabetes": 0.5,
            "limited_work_capacity": 0.1,
            "frequent_claims": 0.8,
        },
        prior_evidence={
            "second_surgery": 0.0,
            "diabetes": 0.3,
            "limited_work_capacity": 0.0,
            "frequent_claims": 0.6,
        },
        # The patient sets a stricter budget for the insurer than for a
        # treating clinician: less trust, less cumulative leakage allowed.
        budget=3.5,
    ),
)


def incremental_leakage(claim: Claim, recipient: Recipient) -> float:
    """Leakage this claim adds beyond the recipient's prior knowledge."""
    if claim.attribute is None:
        # Unattributed claims (derived figures) are discounted by the
        # recipient's average prior knowledge; for the patient that is 1,
        # so reports to self add zero incremental leakage.
        known = (sum(recipient.prior_knowledge.values())
                 / max(len(recipient.prior_knowledge), 1))
        return claim.leakage * (1.0 - known)
    known = recipient.prior_knowledge.get(claim.attribute, 0.0)
    return claim.leakage * (1.0 - known)


@dataclass
class Ledger:
    """Append-only record of accounted releases for one recipient."""

    recipient: Recipient
    cumulative: float = 0.0
    entries: list[dict] = field(default_factory=list)

    def release(self, claims: list[Claim], week: int,
                enforce_budget: bool) -> list[Claim]:
        """Account one report release; optionally enforce the budget.

        With enforce_budget=False this is per-report review (current
        practice): everything the clinician approved goes out, and the
        ledger only records what leaked. With True, claims that would push
        cumulative leakage over the patient-set budget are redacted --
        generalised/coarsened first, dropped if that is not enough.
        """
        # Accept cheap claims first so redaction falls on the expensive,
        # revealing ones rather than on generic wording and figures.
        ordered = sorted(claims, key=lambda c: incremental_leakage(c, self.recipient))
        released: list[Claim] = []
        redactions: list[str] = []
        for claim in ordered:
            cost = incremental_leakage(claim, self.recipient)
            # Redaction targets claims that hint at an attribute (and, more
            # softly, derived figures). Generic wording is accounted but
            # never gated: generalising an already-generic line is meaningless.
            gated = claim.revealing or claim.kind == "derived_figure"
            if (enforce_budget and gated
                    and self.cumulative + cost > self.recipient.budget):
                softened = (coarsen(claim) if claim.kind == "derived_figure"
                            else generalise(claim))
                soft_cost = incremental_leakage(softened, self.recipient)
                if self.cumulative + soft_cost <= self.recipient.budget:
                    claim, cost = softened, soft_cost
                    redactions.append(f"{claim.redaction}: {claim.text}")
                else:
                    claim, cost = drop(claim), 0.0
                    redactions.append(f"dropped: {claim.attribute or claim.kind}")
            self.cumulative += cost
            released.append(claim)
        self.entries.append(
            {
                "week": week,
                "cumulative_leakage": round(self.cumulative, 3),
                "budget": self.recipient.budget,
                "redactions": redactions,
            }
        )
        return released
