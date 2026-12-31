# 0006 — Database choice for Stage 2

## Question
Which database should Stage 2 use, and how should schema be managed?

## Options tried
- PostgreSQL (installed on machine; handbook Page 5 primary choice)
- SQLite file database (handbook Page 5: "SQLite for the first two stages")

## Result
SQLite needs zero setup, works in tests with tmp_path, and the schema is
identical through SQLAlchemy + Alembic. PostgreSQL brings full-text search
and pgvector (needed in Stage 3+ and Stage 5 RAG).

## Choice
SQLite via DATABASE_URL=sqlite:///./contract_platform.db for Stages 1-2.
Schema managed by Alembic from the first table (handbook Page 7).
Switching to PostgreSQL later is one env var change (DATABASE_URL); the
engine's check_same_thread connect_arg is applied only for sqlite URLs.

## When to look again
Stage 3 (PySpark across all contracts / full-text search) or Stage 5 (RAG
with pgvector) — switch DATABASE_URL to PostgreSQL and run alembic upgrade head.
