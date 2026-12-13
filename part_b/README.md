# Part B — Brew Buddy (cheaper AI support)

Brew Buddy answers Daily Brew customer questions using **Groq**. This part compares:

1. **Baseline** — full knowledge base stuffed into the prompt  
2. **Improved** — BM25 retrieval (top chunks) + rule-based order-status shortcuts + a shorter prompt  

Goal: **lower input tokens / cost** with honest, measured benchmarks on a frozen question set.

Additional KB entries beyond the five PDF originals are **fictional assessment data**.

Part B **never** imports `part_c`.

---

## Requirements

- Python **3.11+**
- A Groq API key for live chat / live benchmarks  
- Dependencies from `pyproject.toml` / `requirements.txt` (Groq, rank-bm25, numpy, python-dotenv, pytest)

---

## Project structure

```
part_b/
├── README.md
├── .env.example              ← copy to .env; set GROQ_API_KEY
├── baseline.py               ← baseline runner (+ --chat)
├── run_improved.py           ← optimized runner (+ --chat)
├── compare.py                ← prints comparison from result JSONs
├── results_baseline.json     ← FROZEN benchmark (do not overwrite casually)
├── results_improved.json     ← FROZEN benchmark
├── results_baseline.LOCK.md  ← lock note
├── kb/knowledge_base.json
├── eval/                     ← questions, expected notes, manual_scores.csv, FREEZE.md
├── src/brewbuddy/            ← installable package
│   ├── config.py
│   ├── kb_loader.py
│   ├── retrieval.py          ← BM25
│   ├── intent_classifier.py
│   ├── prompts.py
│   ├── llm_service.py        ← Groq client
│   ├── improved.py / metrics.py / hinglish.py / text_utils.py
│   ├── chat_cli.py
│   └── api/                  ← optional Flask API (port 5000)
└── tests/                    ← mostly mocked Groq; live tests gated
```

---

## Setup

From the **repository root**:

```bash
cd part_b
python -m venv .venv
.\.venv\Scripts\Activate.ps1  
python -m pip install -e .
copy .env.example .env
```

Edit `part_b/.env`:

```env
GROQ_API_KEY=your_key_here
GROQ_MODEL=openai/gpt-oss-20b
```

Optional pricing fields (`PRICE_INPUT_USD_PER_M`, `PRICE_OUTPUT_USD_PER_M`, `USD_TO_INR`) are used only when you fill real vendor numbers — do not invent them.

Verify install:

```bash
python -c "import brewbuddy; print('ok')"
```

---

## How to run

All of these are run from **`part_b/`** unless noted.

### Interactive chat (improved)

```bash
cd part_b
python run_improved.py --chat
```

### Interactive chat (baseline)

```bash
cd part_b
python baseline.py --chat
```

### Compare frozen benchmarks

```bash
cd part_b
python compare.py
```

### Optional HTTP API

```bash
# from repo root, after editable install
python -m brewbuddy.api
```

Uses **port 5000**. Stop it before starting Part C’s dashboard.

---

## How to check / test

### Unit / integration tests (no live Groq by default)

```bash
cd part_b
python -m pytest -q --ignore=tests/test_live_groq.py
```

### Live Groq tests (real API calls, costs money)

```bash
cd part_b
set RUN_LIVE_TESTS=1
python -m pytest tests/test_live_groq.py -v
```

### Sanity checks

| Check | What to do |
|-------|------------|
| Env loaded | Chat starts without “missing API key” |
| KB loads | Asking a FAQ-style question returns grounded answer |
| Order shortcut | Order-status style questions stay short / rule-assisted when applicable |
| Frozen hashes | Compare SHA-256 of `results_*.json` to the table below after any move |

---

## Frozen results (do not overwrite without approval)

| File | SHA-256 |
|------|---------|
| `results_baseline.json` | `a12d410df5e390543f6108971033e26e74199f01c6cbefe9a99e0f09c2b33c58` |
| `results_improved.json` | `5f84977c1cdb17c01cf7ca61e09cee1bac549cd8ae7061dc35057a51d8297a35` |

### Comparison summary (from frozen files)

| Version | Avg input tokens | Avg output tokens | Est. cost / 1,000 (₹) | Avg latency (s) | Good answers |
|---------|------------------|-------------------|----------------------|-----------------|--------------|
| Baseline | 1011.60 | 87.60 | pending | 2.02 | pending |
| Optimized | 306.00 | ~67 | pending | ~0.58 | pending |

Input-token reduction ≈ **69.75%**. Manual scores (`eval/manual_scores.csv`) and verified pricing remain pending — fill them; do not invent numbers.

**Do not re-run** `python baseline.py` or `python run_improved.py` *without* `--chat` unless you have explicit approval to refresh locked JSON results.

---

## How it works (short)

1. Load KB from `kb/knowledge_base.json`.  
2. **Baseline** formats the full KB into the system/user prompt and calls Groq.  
3. **Improved** classifies intent, retrieves top BM25 passages, may answer order-status patterns without a long KB dump, then calls Groq with a compact prompt.  
4. Metrics (tokens, latency) are recorded for the frozen eval questions.  
5. `compare.py` reads the JSON result files and prints the table.

---

## Related docs

- Repository overview: [`../README.md`](../README.md)  
- Agent rules: [`../AGENTS.md`](../AGENTS.md)  
- Part C (separate app): [`../part_c/README.md`](../part_c/README.md)  
