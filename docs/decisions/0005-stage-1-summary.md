# 0005 — Stage 1 summary (Python heart of the product)

## Question
What was built in Stage 1, did it meet the handbook's "done when" criteria
on the locked evaluation set, and what are the known limits to revisit?

## What was built
- Reader interface for text, PDF (pypdf), DOCX (python-docx) — Issue #6
- Clause splitter for 1., 1.1, (a) numbering with titles and page tracking — #7
- Rule-based extraction: periods, amounts, dates, parties with proof — #8
- Proof check: span must match proof; value must be consistent — #9
- Definition finder for quoted and capitalised defined terms — #10
- Version comparison (added / removed / changed / moved) with difflib — #11
- Stage 1 closure: 8 templates, deterministic generator (SEED=42), answer key,
  70/30 split (SPLIT_SEED=7), hand check (10 contracts), evaluation script

## Locked evaluation (18 contracts, final run)
- Clause count accuracy: 100.00%
- Clause number accuracy: 100.00%
- Proof validity rate: 100.00%
- Comparison changed rate: 100.00%
- Field F1 (avg): amount 1.00, date 1.00, notice_days 1.00, party 1.00, term_years 1.00
- Result file: eval/results/stage1-20261230-174416-locked.json

Dev set (42 contracts) also scored 100% on all metrics.

## Known limitations (honest, not hidden)
- 100% reflects clean synthetic data generated from our own templates.
  Real contracts (irregular wording, messy numbering) are not tested yet.
- Field naming: extractor gives family names (any days -> notice_days; any years ->
  term_years; any currency number -> amount). Answer key maps payment_days,
  data_protection_days, inspection_days, renewal_years, indemnity_cap into
  those families. True per-field naming needs clause-type classification (Stage 3/4).
- Not extracted by Stage 1 rules: liability_months ("months of fees"),
  service_level, uptime_percent, confidential_scope, deliverable_count, country.
- scan_contract.pdf (needs_hand_check=True) is covered by unit tests but not
  by the evaluation script (it globs C*.txt).
- Amendment "applied" text is a marker line added to the original; real
  amendment application (replacing clause text) is a Stage 3+ concern.

## When to look again
- Stage 2 (FastAPI): upload + storage; evaluation should run through the API path.
- Stage 3 (PySpark): clause-type classification makes per-field naming possible.
- Stage 4 (GenAI): model-extracted values must pass the same proof_ok gate.
