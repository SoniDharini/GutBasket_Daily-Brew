# Evaluation freeze record

**Status:** FROZEN  
**Approved:** 2026-12-12 (user approval in chat)  
**Scope:** Part B benchmark configuration

## Frozen artifacts

| Artifact | Path | Notes |
|----------|------|-------|
| Evaluation questions (15) | `eval/questions.txt` | Do not edit without new approval |
| Expected criteria | `eval/expected.md` | Manual scoring reference |
| Knowledge base (20) | `kb/knowledge_base.json` | Includes 5 PDF + 15 assessment entries |
| Dev questions | `eval/dev_questions.txt` | Tuning only; not scored benchmark |

## Frozen model / generation settings

| Setting | Value |
|---------|-------|
| Model | `openai/gpt-oss-20b` |
| Reasoning effort | `low` |
| Temperature | `0.2` |
| Max completion tokens | `1024` |

Identical for baseline and optimized runs.

## Rules after freeze

- Do not change questions, expected criteria, or KB content without explicit re-approval.
- Do not change generation settings between baseline and optimized benchmarks.
- `results_baseline.json` must not be overwritten/rerun without approval after Stage 5.
- Dev questions may still be used for regression; they are outside the scored 15.
