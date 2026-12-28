# 0002 — Where tests live

## Question
Where should pytest tests live, given handbook section 5 has no tests/ folder?

## Options tried
- (a) Co-located next to code (reader/test_clause_counter.py)
- (b) Top-level tests/ folder

## Result
Handbook Page 4 requires pytest; Page 6 requires CI to run tests. The section 5
folder list does not include tests/. Top-level tests/ keeps code folders clean and
is the common Python default.

## Choice
Top-level tests/ folder. pytest is configured via pyproject.toml (testpaths = ["tests"]).

