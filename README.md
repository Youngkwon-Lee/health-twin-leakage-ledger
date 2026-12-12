# Patient-held leakage ledger for clinician-approved rehabilitation reports

Application demo skeleton for the Open Science Foundation open call
**"Verifiable privacy for digital health twins"** (2026/27), line **04 Sharing**.

## Research question

> When a rehabilitation health twin repeatedly releases clinician-approved
> reports containing free-text paraphrases and derived movement figures, can a
> patient-held leakage ledger measure and bound the cumulative
> attribute-inference risk for each recipient, relative to that recipient's
> prior knowledge?

## What this demo does

Each clinician-approved report looks safe on its own: identifiers removed,
clinician checked. The leakage this project studies is cumulative —
paraphrases ("avoids end-range loading after the second surgery") and derived
figures (ROM trends, adherence rates) accumulate across repeated releases, and
a recipient can infer attributes that were never stated.

The demo implements the proposed pipeline in miniature:

1. **Synthetic twin generation** (`ledger/twin.py`) — longitudinal
   rehabilitation twins (session measurements, template paraphrase lines,
   derived figures) with known ground-truth sensitive attributes. Fixed seed,
   no real patient data.
2. **Repeated report releases** — six clinician-approved reports per twin,
   simulated for three recipient prior-knowledge profiles: the **patient**
   (already knows everything), a **new clinician** (no history), and an
   **insurer** (holds claims data).
3. **Claim extraction** (`ledger/claims.py`) — each report is decomposed into
   atomic claims: revealing paraphrases, generic wording, derived figures.
4. **Recipient-relative accounting + release policy**
   (`ledger/accounting.py`) — every claim is scored against what the
   recipient already knows and charged to a patient-set cumulative budget.
   When a release would exceed the budget, the policy proposes redactions —
   generalise the paraphrase, coarsen the figure, or drop the claim — and
   records what was approved in an append-only ledger.
5. **Attribute-inference adversary** (`ledger/adversary.py`) — compares
   per-report review (current practice) against ledger-guided release and
   prints inference accuracy and a completeness proxy for both.

## Run it

One command, Python 3 standard library only, no dependencies to install:

```
python3 demo.py
```

Optional: `python3 demo.py --write-benchmark` regenerates the CC0 benchmark
sample in `data/`. Smoke tests: `python3 -m unittest discover -s tests`.

## Honest scope: this is a skeleton, not the research

Stubs are marked in the code. In particular:

- Claim extraction is template/keyword based. The funded project replaces it
  with a logged LLM extractor (model, prompt, seed recorded) validated
  against human-annotated claims.
- The adversary is rule-based scoring, not the proposal's LLM adversary.
- Leakage/evidence weights, reveal probabilities, budgets, and the
  completeness proxy are demo parameters chosen so the mechanism is visible.
  **Numbers printed by the demo are illustrative, not evidence** for or
  against the proposal's pre-registered claim (≥15 percentage-point accuracy
  reduction at ≤10% completeness loss). Testing that claim is the funded
  work.
- Generic wording is accounted in the ledger but not gated by the policy, so
  cumulative leakage can drift slightly past the budget; gating targets
  revealing claims and derived figures.
- No real patient data is used anywhere. Nothing here replaces provider
  approval or patient consent; the ledger makes both decisions measurable.

## Licences

- Code: Apache-2.0 (see `LICENSE`); every source file carries an
  `SPDX-License-Identifier: Apache-2.0` tag. Commercial reuse allowed.
- Benchmark data (`data/synthetic_benchmark.json`): **CC0-1.0** (see
  `data/LICENSE-CC0-1.0.txt`). Synthetic only; regenerate any time with
  `python3 demo.py --write-benchmark`.
