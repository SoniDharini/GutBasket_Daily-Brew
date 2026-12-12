# AGENTS.md — Brew Buddy / Daily Brew (Part B)

Instructions for AI coding assistants and human contributors working on this repository.

## Project goal

Optimize **Brew Buddy**, Daily Brew’s AI customer support assistant, to reduce token use and operational cost **without compromising answer quality**, and prove it with real measurements.

- **In scope now:** Part B (backend optimization + benchmark)
- **Later:** Part C (~4 hours reserved; do not implement in this phase)
- **Out of scope now:** Part A, frontend, Docker, auth, LangChain, vector DBs, embeddings, Redis, app-level caching, model routing

## Technology stack

- Python 3.11+
- Groq SDK, model **`openai/gpt-oss-20b`**
- BM25 via `rank-bm25`
- JSON knowledge base
- `python-dotenv`, Pytest
- Flask optional (Stage 10 only if approved)

### Frozen generation settings (baseline = optimized)

| Setting | Value |
|---------|-------|
| Model | `openai/gpt-oss-20b` |
| Reasoning effort | `low` |
| Temperature | `0.2` |
| Max completion tokens | `1024` |

## Repository layout

```
daily-brew/
├── AGENTS.md, README.md, AI_NOTES.md
├── .env.example, .gitignore, requirements.txt, pyproject.toml
├── ai-logs/                  # real exported transcripts only
├── kb/knowledge_base.json    # exactly 20 entries; sole KB source
├── eval/                     # frozen questions, expected, scores
├── src/brewbuddy/            # shared package
├── baseline.py, run_improved.py, compare.py
├── results_baseline.json, results_improved.json
└── tests/
```

Editable install is required so root scripts import `brewbuddy` without `sys.path` hacks:

```bash
python -m pip install -e .
```

## Architecture conventions

| Module | Responsibility |
|--------|----------------|
| `config.py` | Paths, env, generation/pricing settings |
| `kb_loader.py` | Load/validate **only** `kb/knowledge_base.json`; shared `format_entries()` |
| `llm_service.py` | Shared Groq client, retries, usage/finish_reason |
| `prompts.py` | Baseline (PDF) + compact optimized prompts |
| `hinglish.py` / `text_utils.py` | Retrieval normalization (not LLM translation) |
| `intent_classifier.py` | Medical priority; order-status shortcuts |
| `retrieval.py` | BM25 top-3 + documented full-KB fallback |
| `improved.py` | Optimized pipeline |
| `metrics.py` | Aggregates, cost formula, manual-score summary |

### Baseline rules

- Preserve starter `baseline.py` architecture and original system prompt.
- Send **all 20** KB entries every question.
- No retrieval, intent shortcuts, caching, or model routing in baseline.
- Necessary changes only: Groq, JSON KB loader, shared formatter, UTF-8 paths, measurement.

### Optimized rules (exactly two techniques)

1. **BM25 retrieval** — up to 3 entries; full-KB fallback when weak/uncertain.
2. **Rule-based order-status** — clear standalone tracking only; **0 LLM tokens/calls**.

Medical intent always uses the LLM with **kb-003** included when possible. Mixed intents must not use the order shortcut. Preserve the **original** customer question for the LLM.

## Security

- Keep API keys in `.env` only (never commit).
- Never expose reasoning traces, prompts-as-secrets, or credentials in logs/README/results.
- Redact secrets from `ai-logs/` exports.
- Disable duplicate SDK retries (`max_retries=0`); use bounded app-level retries.

## Metrics honesty (non-negotiable)

- Use provider-reported token counts only.
- Do not fabricate results, prices, exchange rates, or AI logs.
- Do not auto-mark answers good; manual scores start as `pending`.
- Pending scores ≠ successful quality evaluation.
- If pricing missing → cost = **pending**.
- Do not treat failed/missing usage as zero-cost.
- Do not overwrite `results_baseline.json` without explicit approval (see `results_baseline.LOCK.md`).
- Report real numbers even if reductions are small, negative, or disappointing.

## How to run

```bash
python -m pip install -e .
copy .env.example .env   # set GROQ_API_KEY
python baseline.py       # DO NOT re-run after freeze without approval
python run_improved.py
python compare.py
python -m pytest -q
```

Live Groq tests:

```bash
set RUN_LIVE_TESTS=1
python -m pytest tests/test_live_groq.py -v
```

## Testing expectations

- Mock Groq in unit tests.
- Live tests only with `RUN_LIVE_TESTS=1`.
- Cover KB validation, formatter parity, Hinglish, BM25/fallback, medical priority, order shortcuts, false positives, mixed intents, retries, missing usage, pending scores, missing pricing.

## What not to do

- Do not implement Part C or frontend here.
- Flask API is optional and must not be required to import core `brewbuddy` modules.
- Do not use `glob("kb/*")` for KB loading.
- Do not send raw JSON KB to one version and formatted text to the other.
- Do not invent Groq prices or USD→INR rates.
- Do not invent AI_NOTES incidents or ai-logs transcripts.
- Do not silently retry truncated answers with different generation settings during the final benchmark.
