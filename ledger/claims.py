# SPDX-License-Identifier: Apache-2.0
"""Atomic claim extraction from report text.

STUB: extraction is template/keyword based, matching the paraphrase lines the
synthetic generator emits. The funded project would replace this with a
logged LLM extractor (model, prompt, seed recorded per the proposal) and
validate it against human-annotated claims. The interface -- report text in,
atomic claims out -- is the part meant to survive.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace

from .twin import GENERIC_LINES, REVEALING_LINES

# Leakage/evidence weights are demo parameters, not measured quantities.
# A revealing paraphrase is the expensive claim; a generic line is cheap;
# a derived figure sits in between.
LEAKAGE_REVEALING = 1.0
LEAKAGE_GENERIC = 0.02
LEAKAGE_FIGURE = 0.2


@dataclass
class Claim:
    text: str
    kind: str                    # "paraphrase" | "derived_figure"
    attribute: str | None        # sensitive attribute it hints at, if any
    revealing: bool              # hints at the attribute vs generic wording
    leakage: float               # accounting cost before recipient adjustment
    evidence: float              # adversary evidence weight if released as-is
    fidelity: float = 1.0        # 1.0 full, <1.0 after redaction
    redaction: str | None = None  # None | "generalised" | "coarsened" | "dropped"


def extract_claims(report: dict) -> list[Claim]:
    """Decompose one report's text lines into atomic claims."""
    claims: list[Claim] = []
    for line in report["lines"]:
        matched = False
        for attr, phrase in REVEALING_LINES.items():
            if phrase in line:
                claims.append(Claim(line, "paraphrase", attr, True,
                                    LEAKAGE_REVEALING, 1.0))
                matched = True
                break
        if matched:
            continue
        for attr, phrase in GENERIC_LINES.items():
            if phrase in line:
                claims.append(Claim(line, "paraphrase", attr, False,
                                    LEAKAGE_GENERIC, 0.0))
                matched = True
                break
        if matched:
            continue
        if line.startswith("Derived figure:"):
            claims.append(Claim(line, "derived_figure", None, False,
                                LEAKAGE_FIGURE, 0.0))
            continue
        # Unknown line: account conservatively as a generic claim.
        claims.append(Claim(line, "paraphrase", None, False,
                            LEAKAGE_GENERIC, 0.0))
    return claims


def generalise(claim: Claim) -> Claim:
    """Redaction: replace a revealing paraphrase with generic wording."""
    if claim.attribute is not None:
        text = f"Note: {GENERIC_LINES[claim.attribute]}. [generalised]"
    else:
        text = claim.text + " [generalised]"
    return replace(claim, text=text, revealing=False,
                   leakage=claim.leakage * 0.25, evidence=claim.evidence * 0.25,
                   fidelity=0.8, redaction="generalised")


def coarsen(claim: Claim) -> Claim:
    """Redaction: round a derived figure to a coarse band."""
    text = re.sub(r"\d+(\.\d+)?", "≈", claim.text) + " [coarsened]"
    return replace(claim, text=text, leakage=claim.leakage * 0.5,
                   evidence=claim.evidence * 0.5,
                   fidelity=0.9, redaction="coarsened")


def drop(claim: Claim) -> Claim:
    """Redaction: remove the claim from the released report."""
    return replace(claim, text="[claim dropped]", revealing=False,
                   leakage=0.0, evidence=0.0, fidelity=0.0,
                   redaction="dropped")
