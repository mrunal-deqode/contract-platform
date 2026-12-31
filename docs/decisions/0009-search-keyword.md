# 0009 — Keyword search approach

## Question
How should clause search work in Stage 2?

## Options tried
- Case-insensitive substring match via SQL LIKE (simplest)
- rank-bm25 (handbook Page 5: keyword search option)
- PostgreSQL full-text search (needs PostgreSQL; Stage 2 is SQLite)

## Result
rank-bm25 needs a loaded corpus and an in-memory index; PostgreSQL FTS needs
PostgreSQL (we are on SQLite for Stages 1-2). Substring LIKE works on both
SQLite and Postgres, returns document-order results, and is enough for the
Stage 2 demo and tests.

## Choice
- Case-insensitive LIKE on clause text OR title (LOWER(...) LIKE ... ESCAPE)
- % and _ in the query are escaped so they match literally
- Results ordered by contract id, document version desc (latest first), clause id asc
- One-contract search: check_permission before querying (404 unknown contract, 403 denied)
- Cross-contract search: query all matches, then check_permission per contract
  before including a row (handbook Page 4: never show contracts without access)
- No pagination yet

## When to look again
- If search quality (relevance ranking) is measured as weak: try rank-bm25 or
  PostgreSQL full-text search
- If result sets grow large: add limit/offset pagination
- If contract-level ACL lands: push the permission filter into SQL
