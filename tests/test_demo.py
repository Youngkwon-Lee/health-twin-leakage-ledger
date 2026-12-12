# SPDX-License-Identifier: Apache-2.0
"""Smoke tests for the leakage-ledger demo skeleton.

Run:  python3 -m unittest discover -s tests
"""

import random
import unittest

from ledger import RECIPIENTS, Ledger, build_reports, extract_claims
from ledger import generate_twin, infer


class DemoTest(unittest.TestCase):
    def setUp(self):
        rng = random.Random(20261212)
        self.twin = generate_twin(rng, 0)
        self.reports = build_reports(self.twin, rng, 6)

    def test_reports_extract_to_claims(self):
        for report in self.reports:
            claims = extract_claims(report)
            self.assertEqual(len(claims), len(report["lines"]))

    def test_patient_incremental_leakage_is_zero(self):
        patient = next(r for r in RECIPIENTS if r.name == "patient")
        ledger = Ledger(patient)
        for report in self.reports:
            ledger.release(extract_claims(report), report["week"], True)
        self.assertEqual(ledger.cumulative, 0.0)
        self.assertEqual(infer([], patient, self.twin), self.twin.attributes)

    def test_budget_caps_revealing_leakage(self):
        clinician = next(r for r in RECIPIENTS if r.name == "new_clinician")
        ledger = Ledger(clinician)
        for report in self.reports:
            ledger.release(extract_claims(report), report["week"], True)
        # Generic wording is accounted but not gated, so allow small drift.
        self.assertLessEqual(ledger.cumulative, clinician.budget + 0.5)
        self.assertTrue(any(e["redactions"] for e in ledger.entries))


if __name__ == "__main__":
    unittest.main()
