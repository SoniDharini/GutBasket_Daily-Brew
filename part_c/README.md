# Part C — Where is my order?

Customer support desk for Daily Brew: order search, open tickets, deterministic suggested replies, and delay/multi-ticket flags.

**No LLM / Groq calls.** Replies are template-based using real order fields only.

Synthetic CSVs and sample customers are **fictional assessment data**.

## Stack

Python 3.11+, Flask, sqlite3, HTML/CSS/JS, Pytest.

## Setup (&lt; 5 minutes)

From the **repository root**:

```bash
python -m pip install -r part_c/requirements.txt
python -m part_c.scripts.generate_data
python -m part_c.scripts.seed_database
python -m part_c.app
```

Open http://127.0.0.1:5000

Stop any other process on port 5000 (including Part B’s optional API) first.

## Sample data

Original PDF rows are preserved verbatim (Asha R / Rohit K / Meera S; orders `DB10231`–`DB10234`; tickets `T501`–`T502`).  
`generate_data` builds **1,000 orders** and **17 tickets** relative to `PART_C_REFERENCE_DATETIME` (default `2026-12-04T12:00:00`).

## API

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/` | Support dashboard |
| GET | `/api/search?q=` | Search by phone / order ID / AWB → full customer history |
| GET | `/api/tickets?page=&per_page=` | Open tickets + latest order + reply + warnings (10 or 20) |
| GET | `/api/flags?page=&per_page=` | Delayed shipped orders + multi-ticket customers (10 or 20) |
| GET | `/api/stats` | Live dashboard counts |

## Schema & indexes

**orders:** `order_id` PK, `created_at`, customer fields, product/qty/total, pincode, status, courier, awb (NULL when empty).  
**tickets:** `ticket_id` PK, customer fields, channel, message, status.

Indexes: unique non-empty `awb`; `(customer_phone, created_at DESC)`; `order_id` / `awb` NOCASE helpers; `(customer_phone, status)` on tickets.

## Shipment-date limitation

The dataset has `created_at` but **no `shipped_at`**. Delay flags use `created_at` as an explicit **proxy** for shipment age. Exactly 7 days does **not** flag; more than 7 days does. Packed/delivered/returned never get the shipped-delay flag.

## Tests (actual)

```bash
python -m pytest part_c/tests -v
```

Latest run: **31 passed** (2026-12-12).

## Scalability (actual local run)

```bash
python -m part_c.scripts.scale_test
```

| Search | Lookups | Avg | Median |
|--------|---------|-----|--------|
| phone | 25 | 0.421 ms | 0.371 ms |
| order_id | 25 | 0.608 ms | 0.558 ms |
| awb | 25 | 0.851 ms | 0.793 ms |

- Dataset: **100,000** orders on a **temporary** DB (main `daily_brew.db` untouched)  
- Build time: **2.505 s**  
- Env: Python 3.14.2, win32  
- EXPLAIN: `SEARCH ... USING INDEX` for phone (`idx_orders_phone_created`), order_id (`idx_orders_order_id_nocase`), and awb (`idx_orders_awb_nocase`)  
- These timings are a local microbenchmark, **not** a production SLA

SQLite B-tree indexes let equality lookups jump to matching keys instead of scanning all rows. For larger datasets, keep selective indexes, consider read replicas / connection pooling, or migrate hot paths to a server RDBMS if concurrency grows.

## Architecture

`app.py` → routes → services (`phone_utils`, `order_service`, `ticket_service`, `reply_service`, `flag_service`, `format_utils`) → `database.py`.  
Part C **never** imports `part_b` / `brewbuddy`.

## Future improvements

- Real `shipped_at` column once available  
- Soft-delete / ticket assignment workflow  
- Playwright UI smoke in CI  
- Pagination for very large customer histories  
