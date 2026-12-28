# Contract Platform

Intelligent Contract & Document Processing Platform. Reads contracts, extracts
terms with proof, compares versions, and prepares a review for a person.

> **This is not legal advice.** The platform never approves, signs, or rejects a
> contract. A human reviewer makes every decision.

## What it does (Stage 0)

- Counts numbered clauses in a contract text
- Fills a supply agreement template with values
- Runs a pytest suite on every pull request via GitHub Actions

## How the system will grow (handbook stages)

| Stage | Ability |
|---|---|
| 0 | Git, repo, tests, CI (current) |
| 1 | Read contracts, split clauses, extract dates/amounts with proof |
| 2 | FastAPI: upload, search, compare, login |
| 3 | PySpark: renewals, missing terms, duplicates across all contracts |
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
```

Expected: `7 passed`.

## Project layout

See `docs/architecture.md` for the diagram and what each part does.
Folder structure follows handbook section 5: `app/`, `reader/`, `extract/`,
`versions/`, `search/`, `agents/`, `mcp_server/`, `spark_jobs/`, `ui/`, `data/`,
`eval/`, `docs/`.

## Data

All contracts and templates in `data/` are synthetic. No real customer data is
committed. Secrets, model files, and large generated data are gitignored.
