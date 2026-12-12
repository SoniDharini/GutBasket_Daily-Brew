# AGENTS.md — Daily Brew (Parts B & C)

## Hard rules

1. **`part_b` and `part_c` never import each other.**
2. Do not overwrite Part B `results_*.json` without explicit approval.
3. Do not invent prices, timings, test results, AI logs, or AI_NOTES incidents.
4. Part C must not call Groq / any LLM.
5. Keep secrets in `part_b/.env` (gitignored). Never commit `.db` files for Part C.

## Part B (`part_b/`)

- Goal: cheaper Brew Buddy vs full-KB baseline with real measurements.
- Stack: Python, Groq, BM25, pytest.
- Install: `python -m pip install -e ./part_b`
- Run from `part_b/`: `compare.py`, `baseline.py --chat`, `run_improved.py --chat`, pytest (mock Groq).
- Live Groq only with `RUN_LIVE_TESTS=1`.

## Part C (`part_c/`)

- Goal: support desk — search, tickets, template replies, flags.
- Stack: Flask, sqlite3, HTML/CSS/JS, pytest.
- Commands from **repo root**:
  - `python -m part_c.scripts.generate_data`
  - `python -m part_c.scripts.seed_database`
  - `python -m part_c.app`
  - `python -m pytest part_c/tests -v`
  - `python -m part_c.scripts.scale_test`
- Delay flag: age from `created_at` proxy; threshold **>** 7 days.

## Root

- `README.md`, `AGENTS.md`, `AI_NOTES.md`, `ai-logs/` stay at repository root.
- Prefer simple, interview-explainable modules over frameworks.
