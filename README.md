# Contract Platform

Intelligent Contract & Document Processing Platform. Reads contracts, extracts
terms with proof, compares versions, and prepares a review for a person.

> **This is not legal advice.** The platform never approves, signs, or rejects a
> contract. A human reviewer makes every decision.

## What it does (Stage 2 — current)

- Stage 1 pipeline: reads text/PDF/DOCX, splits clauses (1., 1.1, (a), titles),
  extracts periods/amounts/dates/parties with proof, checks proof_ok, finds
  defined terms, compares versions (added/removed/changed/moved)
- Stage 2 API (FastAPI): login (JWT), create contract, upload document (runs the
  Stage 1 pipeline and saves clauses/values/definitions), keyword search in one
  contract or across contracts, compare two versions, review flags, human decisions,
  audit log

## How the system will grow (handbook stages)

| Stage | Ability |
|---|---|
| 0 | Git, repo, tests, CI (done) |
| 1 | Read contracts, split clauses, extract dates/amounts with proof (done) |
| 2 | FastAPI: upload, search, compare, login (current) |
| 3 | PySpark: renewals, missing terms, duplicates across all contracts (next) |
| 4 | GenAI: extract harder terms with source spans |
| 5 | RAG: find right clause, exception, amendment with sources |
| 6 | Agents + MCP: prepare review file, wait for human |
| 7 | Fine-tuning: better/faster clause labels |

## How to run it (under 15 minutes)

Requirements: Linux/macOS, Git, internet access. Python 3.11+ is installed
automatically by `uv` — do not install it yourself.

```bash
# 1. Clone
git clone https://github.com/mrunal-deqode/contract-platform.git
cd contract-platform

# 2. Install uv (official installer)
curl -LsSf https://astral.sh/uv/install.sh | sh
source $HOME/.local/bin/env 2>/dev/null || true

# 3. Install Python 3.11 + dependencies from uv.lock
uv python install 3.11
uv sync --locked

# 4. Run the tests
uv run pytest -v
Expected: 147 passed.

Run the API (Stage 2)
bash
# Apply database migrations (SQLite file contract_platform.db)
uv run alembic upgrade head

# Start the API locally (auto-reload on code changes)
uv run uvicorn app.main:app --reload
Health check: http://127.0.0.1:8000/health

Interactive docs: http://127.0.0.1:8000/docs

Copy .env.example to .env if you want to override settings
(APP_NAME, ENV, SECRET_KEY, DATABASE_URL).

API endpoints (Stage 2)
Auth:

POST /auth/login — JSON {email, password} -> bearer token

GET /auth/me — protected; returns current user

Contracts and documents (auth required):

POST /contracts — create a contract

POST /contracts/{id}/documents — multipart upload (.txt/.pdf/.docx); runs the
Stage 1 pipeline, saves document, clauses, extracted_values, definitions;
idempotent on same file hash; version increments on new file

Search (auth required):

GET /contracts/{id}/clauses/search?q=... — search within one contract

GET /clauses/search?q=... — search across accessible contracts

Compare and review (auth required):

GET /contracts/{id}/compare?from_version=1&to_version=2 — clause changes

POST /contracts/{id}/flags — create a review flag

POST /flags/{id}/decisions — record a human decision (decided_by from token)

Stage 1 evaluation
bash
uv run python -m data.generate
uv run python -m data.answer_key
uv run python -m eval.split
uv run python -m eval.run_stage1 --set dev     # safe: dev set (42 contracts)
uv run python -m eval.run_stage1 --set locked  # end-of-stage only (18 contracts)
Results are written to eval/results/stage1-{timestamp}-{set}.json.

Stage 2 evaluation
bash
uv run python -m eval.run_stage2
Drives the full API flow via FastAPI TestClient against a temp SQLite DB and
checks 12 steps; results in eval/results/stage2-{timestamp}.json.

Project layout
See docs/architecture.md for the diagram and what each part does.
Folder structure follows handbook section 5: app/, reader/, extract/,
versions/, search/, agents/, mcp_server/, spark_jobs/, ui/, data/,
eval/, docs/.

Data
All contracts and templates in data/ are synthetic. No real customer data is
committed. Secrets, model files, and large generated data are gitignored.
Generated contracts live in data/generated/ (gitignored; regenerate with
uv run python -m data.generate).
