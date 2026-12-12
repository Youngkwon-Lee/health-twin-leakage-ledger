# SPDX-License-Identifier: Apache-2.0
"""Attribute-inference adversary.

STUB: rule-based scoring over released claims, no external API calls. The
proposal's deciding experiment uses an LLM adversary given only the released
reports and the recipient's declared prior knowledge, with model/prompt/seed
logged. This stub keeps the same interface (released claims + prior in,
attribute predictions out) so the harness shape can be reviewed now.
"""

from __future__ import annotations

from .accounting import Recipient
from .claims import Claim
from .twin import ATTRIBUTES, Twin

# Predict the attribute present when accumulated evidence reaches this.
EVIDENCE_THRESHOLD = 1.5


def infer(released: list[Claim], recipient: Recipient,
          twin: Twin | None = None) -> dict[str, bool]:
    """Predict each sensitive attribute from released claims plus prior."""
    if recipient.name == "patient" and twin is not None:
        # The patient already knows their own attributes; reports to self
        # add no incremental inference risk. This is the accounting point,
        # not a modelling trick.
        return dict(twin.attributes)
    evidence = {a: recipient.prior_evidence.get(a, 0.0) for a in ATTRIBUTES}
    for claim in released:
        if claim.attribute is not None:
            evidence[claim.attribute] += claim.evidence
    return {a: evidence[a] >= EVIDENCE_THRESHOLD for a in ATTRIBUTES}


def accuracy(predictions: list[dict[str, bool]],
             truths: list[dict[str, bool]]) -> float:
    """Fraction of attribute predictions matching ground truth."""
    total = correct = 0
    for pred, truth in zip(predictions, truths):
        for attr in ATTRIBUTES:
            total += 1
            correct += int(pred[attr] == truth[attr])
    return correct / total if total else 0.0
