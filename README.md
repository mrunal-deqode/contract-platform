# Contract Platform

Intelligent Contract & Document Processing Platform. Reads contracts, extracts
terms with proof, compares versions, and prepares a review for a person.

> **This is not legal advice.** The platform never approves, signs, or rejects a
> contract. A human reviewer makes every decision.

## What it does (Stage 1 — current)

- Reads contracts from text, PDF, and DOCX behind one common interface
- Splits clauses for `1.`, `1.1`, `(a)` numbering, with titles and page tracking
- Extracts periods, amounts, dates, and parties with proof (exact text + span + page)
- Checks every extracted value against the source text (`proof_ok`)
- Finds defined terms (`"Term" means ...`)
- Compares two versions: added, removed, changed, and moved clauses
- Synthetic evaluation pipeline: deterministic generator, answer key, 70/30 split,
  evaluation script (locked set: 18 contracts, 100% clause / proof / field F1 / comparison)

## How the system will grow (handbook stages)

| Stage | Ability |
|---|---|
| 0 | Git, repo, tests, CI (done) |
| 1 | Read contracts, split clauses, extract dates/amounts with proof (done) |
| 2 | FastAPI: upload, search, compare, login (current) |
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
Expected: 98 passed.

Stage 1 evaluation
Generate the synthetic dataset (deterministic, SEED=42), build the answer key
and the 70/30 split, then run the evaluation:

bash
uv run python -m data.generate
uv run python -m data.answer_key
uv run python -m eval.split
uv run python -m eval.run_stage1 --set dev     # safe: dev set (42 contracts)
uv run python -m eval.run_stage1 --set locked  # end-of-stage only (18 contracts)
Results are written to eval/results/stage1-{timestamp}-{set}.json.
Do not tune on the locked set (handbook Page 8).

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
