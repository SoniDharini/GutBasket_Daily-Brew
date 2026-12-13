# Daily Brew — Parts B & C

Monorepo for the Daily Brew assessment. Two **independent** projects share this repository but **never import each other**.

| Folder | What it is | Uses LLM? |
|--------|------------|-----------|
| [`part_b/`](part_b/README.md) | **Brew Buddy** — cheaper AI support vs a full-KB baseline, with real Groq measurements | Yes (Groq) |
| [`part_c/`](part_c/README.md) | **Support desk** — order search, open tickets, template replies, delay flags | No |

Root docs that stay here: `AGENTS.md` (agent rules), `AI_NOTES.md`, `ai-logs/`.

---

## Repository structure

```
GutBasket_Daily-Brew/
├── README.md                 ← this file (overall overview)
├── AGENTS.md                 ← hard rules for agents / contributors
├── AI_NOTES.md
├── ai-logs/
├── part_b/                   ← Brew Buddy (Python package brewbuddy)
│   ├── README.md
│   ├── baseline.py           ← full-KB baseline runner / chat
│   ├── run_improved.py       ← BM25 + shortcuts optimized runner / chat
│   ├── compare.py            ← side-by-side token/latency comparison
│   ├── results_*.json        ← frozen benchmark outputs (do not overwrite casually)
│   ├── kb/                   ← knowledge base JSON
│   ├── eval/                 ← frozen questions, scores, freeze notes
│   ├── src/brewbuddy/        ← library code (retrieval, LLM, metrics, optional API)
│   └── tests/
└── part_c/                   ← Support desk (Flask + SQLite)
    ├── README.md
    ├── app.py                ← Flask entry: python -m part_c.app
    ├── config.py / database.py
    ├── services/             ← search, tickets, replies, flags, formatting
    ├── routes/               ← JSON APIs
    ├── templates/ + static/  ← dashboard HTML/CSS/JS
    ├── scripts/              ← generate_data, seed_database, scale_test
    ├── data/                 ← orders.csv, tickets.csv
    └── tests/
```

**Hard rule:** `part_b` must not import `part_c`, and `part_c` must not import `part_b` / `brewbuddy`.

---

## How the pieces work together

They solve **different** problems for the same fictional brand:

1. **Part B (Brew Buddy)** answers customer questions with Groq. The baseline stuffs the whole knowledge base into the prompt. The improved path retrieves a small BM25 slice and uses rule shortcuts for order-status style questions, then measures real token/latency savings on a frozen eval set.
2. **Part C (Support desk)** is an agent UI with **no LLM**. Agents search orders by phone / order ID / AWB, review open tickets, copy suggested replies built from **real DB status + complaint intent**, and see delay / multi-ticket flags.

Both default optional HTTP servers use **port 5000** — run only one at a time.

---

## Quick start — Part B

From the **repository root**:

```bash
python -m pip install -e ./part_b
copy part_b\.env.example part_b\.env
# Edit part_b/.env and set GROQ_API_KEY
```

```bash
cd part_b
python compare.py
python -m pytest -q --ignore=tests/test_live_groq.py
python run_improved.py --chat
```

Full commands, frozen hashes, and what each file does: **[part_b/README.md](part_b/README.md)**.

---

## Quick start — Part C

From the **repository root**:

```bash
python -m pip install -r part_c/requirements.txt
python -m part_c.scripts.generate_data
python -m part_c.scripts.seed_database
python -m part_c.app
```

Open http://127.0.0.1:5000

```bash
python -m pytest part_c/tests -v
python -m part_c.scripts.scale_test
```

**Important:** Flask does not auto-reload. After code changes, stop the old `python -m part_c.app` process and start it again (or you may see stale replies).

Full setup, API, data rules, and checks: **[part_c/README.md](part_c/README.md)**.

---

## What to check after setup

| Check | Part B | Part C |
|-------|--------|--------|
| Install works | `python -c "import brewbuddy"` from root after editable install | `python -c "import part_c"` from root |
| Automated tests | `cd part_b && python -m pytest -q --ignore=tests/test_live_groq.py` | `python -m pytest part_c/tests -v` |
| Interactive / UI | `python run_improved.py --chat` | Browser dashboard + search `9876500011` |
| Benchmarks | Frozen `results_*.json` + `compare.py` (do not overwrite without approval) | `python -m part_c.scripts.scale_test` (temp 100k DB) |
| Sample sanity | Eval questions in `part_b/eval/` | T501/T502 + Asha phone `9876500011` → DB10233, DB10231 |

---

## Measured highlights (do not invent new numbers)

**Part B (frozen files):** average input tokens **1011.60 → 306.00** (~**69.75%** reduction). Manual quality scores and ₹ pricing columns remain pending until filled in `part_b/eval/`.

**Part C (latest local runs):** pytest suite green; 100k-order search microbenchmark uses SQLite indexes (`EXPLAIN … USING INDEX`). See `part_c/README.md` for the latest table.

---

## Secrets & artifacts

- Groq key: `part_b/.env` only (gitignored). Never commit secrets.
- Part C SQLite: `part_c/daily_brew.db` is local; do not commit DB files.
- Do not overwrite Part B `results_baseline.json` / `results_improved.json` without explicit approval.

---

## Further reading

- [part_b/README.md](part_b/README.md) — Brew Buddy setup, run, test, structure  
- [part_c/README.md](part_c/README.md) — Support desk setup, run, test, API, data  
- [AGENTS.md](AGENTS.md) — contributor / agent constraints  
