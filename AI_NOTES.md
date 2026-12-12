# AI_NOTES.md

Document **real** incidents from this project’s development. Do not invent examples.

## Part C notes

_(Add new genuine incidents below after Part C work. Do not invent.)_

## Three places the AI got something wrong (or sub-optimal)

### 1. _(pending — fill during/after development)_

- **What the AI suggested / did:**
- **Why it was wrong or sub-optimal:**
- **How it was caught:**
- **Fix:**

### 2. _(pending — fill during/after development)_

- **What the AI suggested / did:**
- **Why it was wrong or sub-optimal:**
- **How it was caught:**
- **Fix:**

### 3. _(pending — fill during/after development)_

- **What the AI suggested / did:**
- **Why it was wrong or sub-optimal:**
- **How it was caught:**
- **Fix:**

## One decision made against an AI suggestion

### Human override _(pending)_

- **AI suggested:**
- **I chose instead:**
- **Why:**

---

### Candidate notes from this build (optional starters — verify before using)

Only promote these into the sections above if they match your own judgment:

1. Baseline `results_baseline.json` was overwritten by a second local run; restored from `results_baseline.preserved.json`.
2. An early unit test assumed the optimized prompt must be shorter than the baseline template by a fixed margin; the real token win is smaller KB context, not a shorter instruction block.
3. Cost unit-test arithmetic initially used 1M avg input tokens with $1/M × FX and expected ₹80 (off by 1000×); fixed to match the assignment formula.
