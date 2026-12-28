# 0001 — Python version for the project

## Question
Which Python version should the project use?

## Options tried
- System Python (Ubuntu 22.04 ships 3.10.12)
- Python 3.11+ installed in isolation via `uv`

## Result
PDF Page 4 (Tools table) requires "Python 3.11 or newer". System Python is 3.10.12.
`uv` installs an isolated cpython-3.11.18 without touching system Python.

## Choice
Use `uv`-managed Python 3.11.18 for the project. Never invoke `python3` directly;
always use `uv run ...` so the project is pinned to 3.11.

## When to look again
If a later stage dependency requires a newer Python, or if the company standardises
on a different version.
