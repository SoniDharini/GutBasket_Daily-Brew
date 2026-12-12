# Baseline results lock

**Do not overwrite or re-run** `results_baseline.json` without explicit approval.

| Item | Value |
|------|--------|
| Locked file | `results_baseline.json` |
| Immutable copy | `results_baseline.preserved.json` |
| Run date (UTC) | See `metadata.executed_at_utc` inside the JSON |
| Version | baseline |
| Questions | 15 / 15 recorded (including any failures — none on first run) |

If a legitimate correction requires a re-run: keep this preserved copy, write new results to a dated filename, and document the reason here.

## Incident log

- **2026-12-12:** `results_baseline.json` was overwritten by a second local `python baseline.py` run (~2 minutes after the locked Stage 5 run). Official file was restored from `results_baseline.preserved.json` during Stage 7. Do not re-run baseline without approval.
