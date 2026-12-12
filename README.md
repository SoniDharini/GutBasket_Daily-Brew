# Daily Brew Assessment — Parts B & C

Monorepo with two **independent** projects:

| Folder | Project |
|--------|---------|
| [`part_b/`](part_b/README.md) | Brew Buddy — cheaper AI support (BM25 + order shortcuts) with measured benchmarks |
| [`part_c/`](part_c/README.md) | “Where is my order?” support desk (SQLite + Flask dashboard, **no LLM**) |

Root docs: `AGENTS.md`, `AI_NOTES.md`, `ai-logs/`.

**Rule:** `part_b` and `part_c` must never import each other.

---

## Part B (quick)

```bash
python -m pip install -e ./part_b
cd part_b
# copy .env.example → .env and set GROQ_API_KEY
python compare.py
python -m pytest -q --ignore=tests/test_live_groq.py
python run_improved.py --chat
```

**Measured (frozen files, hashes verified after move):** avg input tokens 1011.60 → 306.00 (**−69.75%**). Cost and manual quality columns remain pending until you fill pricing + `eval/manual_scores.csv`.

Details: [part_b/README.md](part_b/README.md)

---

## Part C (quick)

```bash
python -m pip install -r part_c/requirements.txt
python -m part_c.scripts.generate_data
python -m part_c.scripts.seed_database
python -m part_c.app
```

Dashboard: http://127.0.0.1:5000

```bash
python -m pytest part_c/tests -v
python -m part_c.scripts.scale_test
```

**Latest:** 28 Part C tests passed. 100k-order local search ~0.3–0.8 ms median; EXPLAIN uses indexes.

Details: [part_c/README.md](part_c/README.md)

---

## Architecture snapshot

- **Part B:** Groq `openai/gpt-oss-20b`, shared KB formatter, BM25 top-3 + rule-based order status, honest metrics.  
- **Part C:** CSV → SQLite → services → Flask JSON + single-page desk. Delay flag uses `created_at` as **shipped_at proxy**.

---

## What another week would improve

- Finish Part B manual scoring + verified ₹ pricing  
- Part C real `shipped_at`, ticket workflow, UI e2e tests  
- Shared design tokens only via copy (still no cross-imports)

---

## Port note

Both optional servers default to **5000**. Run only one at a time.
