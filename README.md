# Daily Brew — Brew Buddy (Part B)

Token/cost optimization for Daily Brew’s AI customer support assistant, with honest measurements against a frozen evaluation set.

**Selected assignment parts:** **B** (this repo phase) and **C** (next phase, ~4h reserved).  
**Not in this phase:** Part A, frontend. Optional Flask API is included under `src/brewbuddy/api/` (core logic does not depend on Flask).

Additional KB entries beyond the five PDF originals are **fictional assessment data** — not real Daily Brew policies.

---

## Setup (&lt; 5 minutes)

```bash
# 1. Clone / open the repo
cd GutBasket_Daily-Brew

# 2. Create venv (recommended)
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

# 3. Editable install (enables `import brewbuddy` for root scripts)
python -m pip install -e .

# 4. Environment
copy .env.example .env
# Set GROQ_API_KEY=... in .env
# Leave PRICE_* and USD_TO_INR empty until you verify values from https://groq.com/pricing
```

**Runtime model:** `openai/gpt-oss-20b`  
**Generation (both versions):** reasoning `low`, temperature `0.2`, max completion tokens `1024`

---

## Commands

```bash
# Baseline — DO NOT re-run after freeze without approval
python baseline.py

# Optimized
python run_improved.py

# Interactive chat (does NOT write results_*.json)
python baseline.py --chat
python run_improved.py --chat
# Type questions; type exit to quit

#Enter input to get output
python run_improved.py --chat
# Dynamic comparison table + comparison_latest.json
python compare.py

# Tests (Groq mocked)
python -m pytest -q

# Live Groq smoke (optional; spends quota)
# Windows PowerShell:
$env:RUN_LIVE_TESTS='1'; python -m pytest tests/test_live_groq.py -v -s

# Optional Flask API
python -m pip install -e ".[api]"
python -m brewbuddy.api
# Open http://127.0.0.1:5000/ for endpoint list
# GET  /api/health
# POST /api/chat              {"question":"...","mode":"baseline"|"optimized"}
# GET  /api/evaluation/results   (reads saved files only; never re-runs benchmark)
```

---

## Part B architecture

```
Question
   │
   ├─ baseline.py ──► full KB (20) + PDF system prompt ──► Groq ──► metrics
   │
   └─ improved.py ──► validate → medical/order intent → Hinglish normalize
                         → BM25 top-3 (or full-KB fallback) → compact prompt
                         → Groq (unless clear order-status shortcut) → metrics
```

Shared pieces: `kb_loader` (single JSON + identical formatter), `llm_service`, `config`, `metrics`.

### Optimizations (exactly two)

1. **BM25 retrieval** — index `topic + text` once; send ≤3 entries; documented full-KB fallback when scores are weak/uncertain (scores are ranks, not probabilities).
2. **Rule-based order-status** — clear standalone tracking only (`Where is my order?`, angry “hasn’t arrived”, Hinglish `kab aayega`, etc.) → polite handoff asking for order number; **0 LLM calls / 0 tokens**.  
   Medical intent always wins and uses the LLM with **kb-003**. False positives like “How long does delivery take?” go through the LLM.

---

## Baseline modifications (vs PDF starter)

| Change | Why |
|--------|-----|
| Groq via `brewbuddy.llm_service` | Shared provider path for fair comparison |
| Load only `kb/knowledge_base.json` | Avoid `glob("kb/*")` picking up unrelated files |
| Shared `format_entries()` | Identical context representation |
| Root-relative UTF-8 paths | Reliable after editable install |
| Extra measurement fields | finish_reason, retries, status, cached_tokens |

Baseline still sends the **entire** KB every time and keeps the original PDF system prompt.

---

## Evaluation results

Frozen artifacts: `eval/FREEZE.md`, `eval/questions.txt` (15), `kb/knowledge_base.json` (20).

Each version was benchmarked **once**. Tokens, latency, and answer wording can vary between runs.

### Comparison table

| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) | Avg latency (s) | Good answers (out of 15) |
|---------|------------------|-------------------|----------------------------------|-----------------|--------------------------|
| Baseline | 1011.60 | 87.60 | pending | 2.02 | pending (manual scoring) |
| Optimized | 306.00 | 63.53 | pending | 0.66 | pending (manual scoring) |

- **Input-token reduction:** **69.75%** (measured)
- **Estimated cost reduction:** **pending** (set verified prices in `.env`, then `python compare.py`)
- **Answer quality:** **not claimed maintained** until you finish `eval/manual_scores.csv` against `eval/expected.md` (worksheet: `eval/ANSWER_REVIEW.md`)

### Strategy mix (optimized)

| Strategy | Count |
|----------|-------|
| retrieval | 12 |
| rule_based (0 tokens) | 2 (Q09, Q13) |
| full_kb_fallback | 1 (Q08 off-topic IPL) |

LLM calls: baseline **19** (incl. retries) vs optimized **13**.

---

## Cost formula & pricing

```text
cost_per_1000_INR = (
    (
        avg_input_tokens * input_price_per_million
        + avg_output_tokens * output_price_per_million
    ) / 1_000_000
) * 1000 * USD_TO_INR
```

- **Official pricing source:** https://groq.com/pricing  
- **Pricing date / USD→INR:** leave empty in `.env` until **you** verify; do not guess.  
- Zero-token rule-based answers are included in averages.  
- **Cached tokens:** recorded when Groq usage metadata includes them (observed on some baseline rows). Published prompt-cache discounts are **not** applied in the estimate unless you explicitly configure that later.  
- **Retries:** retry waits are inside per-question latency; token totals use provider usage on successful attempts as reported.  
- **Free-tier vs production:** free-tier cash spend may be ~₹0 under Groq free limits; the ₹ / 1,000 figure is a **production pricing projection** only.  
- Failed / missing-usage rows are **not** treated as zero-cost; comparison stays incomplete until measurements + scores + pricing are ready.

---

## Prompt differences (short)

| | Baseline | Optimized |
|-|----------|-----------|
| Source | Assignment PDF | Compact safety-focused rewrite |
| KB body | All 20 entries every time | Top-3 (or full KB on fallback) |
| Extras | Minimal | No-invention, anti-override, Hinglish OK, KB-as-data |

---

## Optional Dubai expansion (sketch)

To support UAE without copy-pasting the stack:

- Country config (`IN` / `AE`) selecting currency (**AED**), VAT copy, and localized delivery SLAs.
- KB overlays: keep shared product/caffeine/health entries; override shipping/payments/offers via `kb/overrides/ae.json` merged by id.
- Dual-language: English + Arabic system prompt variants; retrieve from bilingual `text_en` / `text_ar` fields or parallel entries.
- Pricing module: AED token-cost display separate from INR benchmark table.
- Same BM25 + intent pipeline; only config + KB overlays change.

---

## What I’d improve with another week

- Stronger hybrid retrieval (BM25 + light lexical boosts) and better fallback triggers for unsupported product questions.
- Broader Hinglish / transliteration coverage and mixed-script handling.
- Structured eval harness with bootstrap confidence intervals across multiple runs.
- Richer order/mixed-intent dialogue tests and regression snapshots.
- Optional tiny classifier only if rule precision plateaus (still no vector DB required).
- Wire Part C once Part B scoring/pricing are finalized.

---

## Part C (next phase)

Not implemented here. Reserve ~4 hours after Part B acceptance. Core `brewbuddy` package is intentionally Flask-independent so Part C can reuse it.

---

## Project docs for submission

| File | Purpose |
|------|---------|
| `AGENTS.md` | AI/dev instructions, conventions, restrictions |
| `AI_NOTES.md` | Placeholders for 3 AI mistakes + 1 human override (fill with real incidents) |
| `ai-logs/` | Export real session transcripts (see `ai-logs/README.md`) |
| `eval/manual_scores.csv` | Your good/bad scores |
| `results_baseline.json` | Locked baseline run (see `results_baseline.LOCK.md`) |
| `results_improved.json` | Optimized run |

---

## Acceptance status (Part B)

| Criterion | Status |
|-----------|--------|
| Baseline works with Groq gpt-oss-20b | Yes |
| Shared KB, formatter, model, settings | Yes |
| 20 valid KB entries | Yes |
| 15 questions approved & frozen | Yes |
| BM25 + medical kb-003 + order shortcut | Yes |
| False positives / mixed intents tested | Yes |
| Real `results_*.json` | Yes |
| Dynamic compare metrics | Yes |
| Manual answer quality scored | **Pending you** |
| Verified pricing documented | **Pending you** |
| Automated tests executed | Yes (see latest pytest run) |
| Fresh install / root scripts | Verified in Stage 9 |
| API keys secure (`.env` gitignored) | Yes |
| Limitations reported honestly | Yes |
