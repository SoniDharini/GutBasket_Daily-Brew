# Part C — “Where is my order?” Support Desk

Customer support desk for Daily Brew: **order search**, **open tickets**, **deterministic suggested replies**, and **delay / multi-ticket flags**.

**No LLM / Groq.** Replies are templates that combine:

- **Order status** from SQLite (never invented)  
- **Complaint intent** from the ticket message (refund, damage, delivery update, etc.)

Synthetic CSVs and sample customers are **fictional assessment data**. Original PDF sample rows (Asha / Rohit / Meera; `DB10231`–`DB10234`; `T501`–`T502`) are preserved verbatim.

Part C **never** imports `part_b` / `brewbuddy`.

---

## Requirements

- Python **3.11+**
- Flask + Pytest (`part_c/requirements.txt`)
- No API keys required

---

## Project structure

```
part_c/
├── README.md
├── app.py                 ← Flask app: python -m part_c.app
├── config.py              ← paths, delay threshold, reference datetime
├── database.py            ← schema, seed helpers, connections
├── daily_brew.db          ← local SQLite (generated; do not commit)
├── data/
│   ├── orders.csv         ← 1000 orders (includes 4 original samples)
│   └── tickets.csv        ← 17 tickets (includes T501, T502)
├── routes/
│   ├── order_routes.py    ← /api/search, /api/stats
│   └── ticket_routes.py   ← /api/tickets, /api/flags
├── services/
│   ├── phone_utils.py
│   ├── order_service.py   ← search by phone / order ID / AWB
│   ├── ticket_service.py  ← open tickets + warnings + replies
│   ├── reply_service.py   ← status × intent templates
│   ├── flag_service.py    ← shipped delay (>7 days) + multi-ticket
│   └── format_utils.py    ← ₹, human dates, display helpers
├── templates/dashboard.html
├── static/css/style.css
├── static/js/dashboard.js
├── scripts/
│   ├── generate_data.py   ← rebuild CSVs
│   ├── seed_database.py   ← CSV → SQLite
│   └── scale_test.py      ← 100k-order temp DB benchmark
└── tests/                 ← pytest suite
```

---

## Setup (&lt; 5 minutes)

Commands below are from the **repository root**.

```bash
python -m pip install -r part_c/requirements.txt
python -m part_c.scripts.generate_data
python -m part_c.scripts.seed_database
python -m part_c.app
```

Open **http://127.0.0.1:5000**

Stop any other process on port **5000** first (including Part B’s optional `python -m brewbuddy.api`).

### After code changes

Flask runs with **debug off** (no auto-reload). If the dashboard still shows old replies:

1. Stop every `python -m part_c.app` process  
2. Start again: `python -m part_c.app`  
3. Hard-refresh the browser  

---

## How to run (day-to-day)

| Task | Command (repo root) |
|------|---------------------|
| Regenerate CSVs | `python -m part_c.scripts.generate_data` |
| Rebuild SQLite from CSVs | `python -m part_c.scripts.seed_database` |
| Start dashboard | `python -m part_c.app` |
| Run all tests | `python -m pytest part_c/tests -v` |
| 100k search benchmark | `python -m part_c.scripts.scale_test` |

Optional: override the reference datetime used for delay age:

```bash
# Windows PowerShell example
$env:PART_C_REFERENCE_DATETIME="2026-12-04T12:00:00"
python -m part_c.app
```

Default reference: **`2026-12-04T12:00:00`** (`config.DEFAULT_REFERENCE_DATETIME`). Displayed as **`4 Dec 2026, 12:00 PM`**.

---

## How to check it works

### 1. Automated tests

```bash
python -m pytest part_c/tests -v
```

Latest local run: **63 passed**.

### 2. Dashboard smoke checks

1. Open http://127.0.0.1:5000  
2. Summary cards show real counts (e.g. **1,000** orders, **17** open tickets) — not dashes  
3. Search **`9876500011`** → **DB10233** (Packed), **DB10231** (Shipped), newest first  
4. Search **`DB10231`** and **`DL883201`** → same customer history  
5. Search **`9876500022`** → Rohit K / DB10232 Delivered  
6. Search **`9876500033`** → Meera S / DB10234 Returned  
7. Open tickets (default **20** / page): confirm **T501**–**T515** as needed  

### 3. Ticket reply sanity (must match DB status)

| Ticket | Expect |
|--------|--------|
| T501 | Packed DB10233 + warning for older shipped DB10231 |
| T502 | Returned DB10234 + refund wording |
| T510 | **Delivered** (not “returned”) + damaged/refund wording |
| T514 | Returned + **status-update** assistance (not refund-only script) |
| T515 | **Shipped** (not “returned”) + refund/damage options |

Replies must never invent tracking, refund approvals, or delivery dates.

### 4. API quick checks

```bash
# from another terminal while the app is running
curl "http://127.0.0.1:5000/api/stats"
curl "http://127.0.0.1:5000/api/search?q=9876500011"
curl "http://127.0.0.1:5000/api/tickets?page=1&per_page=20"
curl "http://127.0.0.1:5000/api/flags?page=1&per_page=10"
```

### 5. Scalability + indexes

```bash
python -m part_c.scripts.scale_test
```

Builds a **temporary** 100,000-order DB (does not replace `daily_brew.db`), times phone / order ID / AWB lookups, and prints `EXPLAIN QUERY PLAN` (should show `SEARCH … USING INDEX`).

Example local run (win32, Python 3.14.2):

| Search | Lookups | Avg | Median |
|--------|---------|-----|--------|
| phone | 25 | 0.759 ms | 0.649 ms |
| order_id | 25 | 0.858 ms | 0.781 ms |
| awb | 25 | 1.077 ms | 1.073 ms |

These timings are a local microbenchmark, **not** a production SLA.

---

## Sample data

| Kind | IDs / phones |
|------|----------------|
| Original orders | `DB10231`–`DB10234` |
| Original tickets | `T501`, `T502` |
| Asha R | `9876500011` |
| Rohit K | `9876500022` |
| Meera S | `9876500033` |
| Generated totals | **1,000** orders, **17** tickets |

Do not invent extra original-sample rows for those three customers beyond the PDF originals.

---

## Reference date & delay flags

| Setting | Value |
|---------|--------|
| Default reference | `2026-12-04T12:00:00` |
| Env override | `PART_C_REFERENCE_DATETIME` |
| Delay rule | status is `shipped` **and** age **>** 7 days |
| Exactly 7 days | **not** flagged |
| Age source | `created_at` (proxy — dataset has **no** `shipped_at`) |

Delay warning text:

> Order created N days ago; still marked shipped — potential shipping delay.

---

## HTTP API

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/` | Support dashboard |
| GET | `/api/search?q=` | Search phone / order ID / AWB → full history |
| GET | `/api/tickets?page=&per_page=` | Open tickets + latest order + reply + warnings (`10` or `20`) |
| GET | `/api/flags?page=&per_page=` | Delayed shipments + multi-ticket customers |
| GET | `/api/stats` | Live dashboard counts |

Display helpers (₹ amounts, human dates, capitalized status) are added for the UI; raw ISO / numeric values remain in the database and API payloads where applicable.

---

## Architecture

```
Browser dashboard
    ↓ fetch
Flask routes (order_routes, ticket_routes)
    ↓
Services (order / ticket / reply / flag / format / phone)
    ↓
SQLite (daily_brew.db) seeded from data/*.csv
```

Suggested replies: `reply_service.detect_intent(message)` × actual `order.status` — never `if intent == "refund" or status == "returned"` forcing a fake returned status.

---

## Related docs

- Repository overview: [`../README.md`](../README.md)  
- Agent rules: [`../AGENTS.md`](../AGENTS.md)  
- Part B (separate Groq app): [`../part_b/README.md`](../part_b/README.md)  
