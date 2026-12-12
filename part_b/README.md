# Part B — Brew Buddy token/cost optimization

This folder is the complete Part B project (relocated from the repository root).

Additional KB entries beyond the five PDF originals are **fictional assessment data**.

## Setup

From the **repository root**:

```bash
python -m pip install -e ./part_b
copy part_b\.env.example part_b\.env
# Set GROQ_API_KEY inside part_b/.env
```

Or from inside `part_b/`:

```bash
cd part_b
python -m pip install -e .
```

## Commands (from `part_b/`)

```bash
cd part_b
python baseline.py --chat
python run_improved.py --chat
python compare.py
python -m pytest -q --ignore=tests/test_live_groq.py
```

**Do not re-run** `python baseline.py` (without `--chat`) without approval — benchmark files are locked.

## Frozen results (preserved after relocation)

| File | SHA-256 |
|------|---------|
| `results_baseline.json` | `a12d410df5e390543f6108971033e26e74199f01c6cbefe9a99e0f09c2b33c58` |
| `results_improved.json` | `5f84977c1cdb17c01cf7ca61e09cee1bac549cd8ae7061dc35057a51d8297a35` |

### Comparison summary

| Version | Avg input tokens | Avg output tokens | Est. cost / 1,000 (₹) | Avg latency (s) | Good answers |
|---------|------------------|-------------------|----------------------|-----------------|--------------|
| Baseline | 1011.60 | 87.60 | pending | 2.02 | pending |
| Optimized | 306.00 | ~67 | pending | ~0.58 | pending |

Input-token reduction ≈ **69.75%**. Manual scores and verified pricing still pending in `eval/`.

## Note on Part B Flask API

Optional API: `python -m brewbuddy.api` (after editable install). Uses port **5000** — stop it before running Part C’s dashboard on the same port.

Full conventions: see repository root `AGENTS.md`.
