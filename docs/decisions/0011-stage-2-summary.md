# 0011 — Stage 2 summary (FastAPI: upload, search, compare, login)

## Question
What was built in Stage 2, did the end-to-end API flow pass on the evaluation,
and what are the known limits to revisit?

## What was built
- FastAPI app skeleton + /health + Pydantic settings — #28
- SQLite + Alembic migrations + 10 core tables (plus users) — #29, #30
- JWT login (pyjwt, HS256) + argon2 password hashing + role-based
  check_permission / require_roles — #30
- Contract creation + document upload running the Stage 1 pipeline
  (reader -> splitter -> extractor -> proof_ok -> definitions), idempotent
  by sha256(file), versioning, parent clause mapping, audit log — #31
- Keyword search in one contract and across contracts (case-insensitive
  LIKE with % and _ escaped; permission checked per contract) — #32
- Compare two document versions via Stage 1 compare_versions; create review
  flags; record human decisions (decided_by from JWT; closes flag); audit log — #33

## Evaluation (Stage 2 closure)
- eval/run_stage2.py drives the full API flow via TestClient against a temp
  SQLite DB (migrations + seeded analyst user)
- Result: 12/12 checks passed
  (login, create contract, upload NDA v1 extracted with 7 clauses / 4 values /
  1 definition, upload v2 version 2, search in contract, search across
  contracts, compare changed, create flag open, record decision, scan PDF
  needs_hand_check, audit logs written, flag closed in DB)
- Result file: eval/results/stage2-20261231-150637.json

## Known limitations (honest, not hidden)
- Permissions are role-based only (admin/analyst/reviewer). No contract-level
  ACL (owner/department) yet; check_permission has the contract parameter ready.
- Search is case-insensitive substring LIKE. No relevance ranking (rank-bm25)
  and no PostgreSQL full-text search yet.
- Upload runs the Stage 1 pipeline synchronously in the request. A background
  queue would be needed for large files.
- No pagination on search results.
- No refresh tokens; JWT expiry is 60 minutes.
- No /auth/register endpoint; users are seeded (tests) or created by hand.
- Scan PDFs are flagged needs_hand_check but their clause content is not
  evaluated (no OCR yet — handbook Page 10 option).
- Review flag has a single decision that closes it; re-opening or multiple
  decisions per flag is a later change.

## When to look again
- Stage 3 (PySpark): cross-contract reports, clause-type classification,
  contract-level permissions may become relevant.
- Stage 4 (GenAI): model-extracted values must pass the same proof_ok gate
  and go through check_permission before tools run.
- Stage 5 (RAG): switch keyword search to embeddings + pgvector; Postgres
  becomes the database (handbook Page 5).
