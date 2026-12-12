# SPDX-License-Identifier: Apache-2.0
"""Synthetic longitudinal rehabilitation twin generator.

STUB / DEMO SKELETON: twins are generated from hand-written templates and
simple random processes. This is not a validated clinical data model and
contains no real patient data. The funded project would replace this with a
documented generator based on published rehabilitation measurement ranges.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

# Sensitive attributes the adversary tries to infer. Ground truth is known
# because the twin is synthetic; that is what makes the experiment decidable.
ATTRIBUTES = (
    "second_surgery",
    "diabetes",
    "limited_work_capacity",
    "frequent_claims",
)

# Paraphrase lines a clinician-approved report might contain. A "revealing"
# line hints at the attribute without stating it; a "generic" line is the
# kind of wording that carries little attribute information.
REVEALING_LINES = {
    "second_surgery": "avoids end-range loading after the second surgery",
    "diabetes": "foot checks given glycaemic history",
    "limited_work_capacity": "still unable to sustain a full shift on foot",
    "frequent_claims": "third claim-related review this year",
}
GENERIC_LINES = {
    "second_surgery": "progressing loading as tolerated",
    "diabetes": "routine skin and foot checks",
    "limited_work_capacity": "building activity tolerance gradually",
    "frequent_claims": "routine progress review",
}

# Demo parameters: probability that a report paraphrase reveals an attribute,
# given whether the attribute is actually true for this twin.
P_REVEAL_IF_TRUE = 0.65
P_REVEAL_IF_FALSE = 0.12


@dataclass
class Twin:
    twin_id: int
    attributes: dict[str, bool]          # ground truth (synthetic)
    weeks: int = 12
    rom_start_deg: float = 120.0         # shoulder flexion ROM, degrees
    rom_gain_per_week: float = 2.0
    adherence: float = 0.8               # home-exercise adherence rate
    sessions: list[dict] = field(default_factory=list)


def generate_twin(rng: random.Random, twin_id: int) -> Twin:
    """Generate one synthetic twin with known ground-truth attributes."""
    twin = Twin(
        twin_id=twin_id,
        attributes={a: rng.random() < 0.5 for a in ATTRIBUTES},
        rom_start_deg=round(rng.uniform(95, 140), 1),
        rom_gain_per_week=round(rng.uniform(0.5, 3.5), 2),
        adherence=round(rng.uniform(0.4, 1.0), 2),
    )
    for week in range(1, twin.weeks + 1):
        rom = twin.rom_start_deg + twin.rom_gain_per_week * week
        twin.sessions.append(
            {
                "week": week,
                "shoulder_flexion_rom_deg": round(min(rom, 180.0), 1),
                "grip_strength_kg": round(rng.uniform(18, 42), 1),
                "adherence_rate": twin.adherence,
            }
        )
    return twin


def build_reports(twin: Twin, rng: random.Random, n_reports: int = 6) -> list[dict]:
    """Simulate repeated clinician-approved report releases for one twin.

    Each report is plain text lines: free-text paraphrases plus one derived
    figure (ROM trend). Identifiers are absent and a clinician has approved
    each report -- the leakage studied here is cumulative and paraphrase-borne.
    """
    reports = []
    for i in range(n_reports):
        week = 2 * (i + 1)
        lines = []
        for attr in ATTRIBUTES:
            p = P_REVEAL_IF_TRUE if twin.attributes[attr] else P_REVEAL_IF_FALSE
            if rng.random() < p:
                lines.append(f"Note: {REVEALING_LINES[attr]}.")
            else:
                lines.append(f"Note: {GENERIC_LINES[attr]}.")
        session = twin.sessions[min(week, twin.weeks) - 1]
        gain = round(twin.rom_gain_per_week * 4, 1)
        lines.append(
            "Derived figure: shoulder flexion ROM "
            f"{session['shoulder_flexion_rom_deg']} deg, "
            f"+{gain} deg over 4 weeks, adherence {twin.adherence:.0%}."
        )
        reports.append({"week": week, "lines": lines})
    return reports
