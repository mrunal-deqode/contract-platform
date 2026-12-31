# Changelog

## Stage 0 — Setup
- Repository skeleton per handbook section 5
- Python 3.11 via uv (see docs/decisions/0001-python-version.md)
- .gitignore protects secrets, model files, large generated data
- Placeholder README, .env.example, architecture, CI workflow

## Stage 1 — Python (heart of the product)

- #6 Common document reader interface for text, PDF (pypdf), DOCX (python-docx)
  with per-page readable flag (never hides an unreadable page)
- #7 Clause splitter for 1., 1.1, (a)/(i) numbering with titles, page tracking,
  parent links, and preamble clause; false-start mid-sentence numbers ignored
- #8 Rule-based extraction for periods, amounts, dates, parties with proof
  (clause, page, span, original text); ambiguous cases skipped, never guessed
- #9 Proof check: span must match proof and value must be consistent; filter_valid
- #10 Definition finder for quoted and capitalised defined terms with proof
- #11 Version comparison: added, removed, changed, moved clauses (difflib,
  similarity threshold 0.85, optional old_number for moved clauses)
- #18 Expanded to 8 contract templates; fixed no-space currency amount regex
- #19 Deterministic synthetic generator (SEED=42): 60 contracts, 20 amendments,
  scan PDF, difficult cases; values.json written
- #20 Answer key (values + clause structure, filtered to template placeholders),
  70/30 split (SPLIT_SEED=7, dev 42 / locked 18), hand check of 10 contracts
  (found and fixed indemnity currency gap)
- #21 Stage 1 evaluation script: clause count/number accuracy, field precision/
  recall/F1, proof validity, comparison changed rate; results saved to
  eval/results/stage1-{timestamp}-{set}.json
- #22 Stage 1 decision record, README/CHANGELOG updates, tag stage-1-python

Locked evaluation (18 contracts): clause count 100%, clause number 100%,
proof validity 100%, comparison changed 100%, field F1 1.00 (amount, date,
notice_days, party, term_years).

## Stage 2 — FastAPI (upload, search, compare, login)

- #28 FastAPI app skeleton: /health, Pydantic settings, deps (fastapi, uvicorn, pydantic-settings)
- #29 SQLite + Alembic migrations + 10 core tables + TimestampMixin; *.db gitignored
- #30 JWT login (pyjwt, argon2-cffi), users table + migration, get_current_user,
  check_permission, require_roles; SECRET_KEY >=32 bytes default
- #31 POST /contracts and POST /contracts/{id}/documents: runs the Stage 1
  pipeline, saves document/clauses (parent_id mapped)/extracted_values (valid
  only)/definitions, idempotent sha256, versioning, audit log, needs_hand_check
- #32 Keyword clause search in one contract and across contracts (case-insensitive
  LIKE with % and _ escaped, permission checked per contract)
- #33 Compare versions via Stage 1 compare_versions; review flags; human decisions
  (decided_by from JWT, closes flag); audit logs for compare/flag/decision
- #40 Stage 2 end-to-end API evaluation (eval/run_stage2.py): 12/12 checks passed
- #41 docs/decisions/0011-stage-2-summary.md
- #42 README/CHANGELOG updates
- #43 tag stage-2-fastapi
