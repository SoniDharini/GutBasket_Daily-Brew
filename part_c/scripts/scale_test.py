"""100k-order scalability benchmark on a temporary SQLite database."""

from __future__ import annotations

import random
import statistics
import sys
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path

from part_c.database import connect, init_schema
from part_c.services.order_service import search_orders

N_ORDERS = 100_000
LOOKUPS_PER_TYPE = 25
SEED = 7


def _populate(conn, n: int = N_ORDERS) -> dict[str, list[str]]:
    rng = random.Random(SEED)
    init_schema(conn)
    phones: list[str] = []
    order_ids: list[str] = []
    awbs: list[str] = []
    base = datetime(2025, 1, 1, 10, 0, 0)
    rows = []
    for i in range(n):
        phone = f"9{i % 800000000:09d}"
        oid = f"SX{i:06d}"
        status = "shipped" if i % 5 else "packed"
        awb = f"AW{i:08d}" if status != "packed" else None
        created = base + timedelta(minutes=i)
        rows.append(
            (
                oid,
                created.isoformat(timespec="seconds"),
                f"User{i % 1000}",
                phone,
                "Cold Brew",
                1,
                199.0,
                "560001",
                status,
                "Delhivery" if awb else None,
                awb,
            )
        )
        if i % 400 == 0:
            phones.append(phone)
        if i % 400 == 1:
            order_ids.append(oid)
        if awb and i % 400 == 2:
            awbs.append(awb)
    conn.executemany(
        """
        INSERT INTO orders (
          order_id, created_at, customer_name, customer_phone,
          product, quantity, total_amount, pincode, status, courier, awb
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        rows,
    )
    conn.commit()
    return {
        "phones": phones[:LOOKUPS_PER_TYPE],
        "order_ids": order_ids[:LOOKUPS_PER_TYPE],
        "awbs": awbs[:LOOKUPS_PER_TYPE],
    }


def _bench(conn, values: list[str]) -> list[float]:
    times: list[float] = []
    for q in values:
        t0 = time.perf_counter()
        search_orders(conn, q)
        times.append(time.perf_counter() - t0)
    return times


def _explain(conn, sql: str, params: tuple) -> list[str]:
    rows = conn.execute(f"EXPLAIN QUERY PLAN {sql}", params).fetchall()
    return [dict(r).__str__() if hasattr(r, "keys") else str(tuple(r)) for r in rows]


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        db_path = Path(tmp) / "scale.db"
        conn = connect(db_path)
        print(f"Building {N_ORDERS} orders in {db_path} ...")
        t_build0 = time.perf_counter()
        samples = _populate(conn)
        print(f"Build time: {time.perf_counter() - t_build0:.3f}s")

        results = {}
        for label, values in samples.items():
            times = _bench(conn, values)
            results[label] = {
                "n": len(times),
                "avg_s": statistics.mean(times),
                "median_s": statistics.median(times),
                "times_s": times,
            }
            print(
                f"{label}: n={len(times)} avg={results[label]['avg_s']*1000:.3f}ms "
                f"median={results[label]['median_s']*1000:.3f}ms"
            )

        print("\nEXPLAIN QUERY PLAN")
        plans = {
            "phone": _explain(
                conn,
                "SELECT * FROM orders WHERE customer_phone = ? ORDER BY created_at DESC, order_id DESC",
                (samples["phones"][0],),
            ),
            "order_id": _explain(
                conn,
                "SELECT customer_phone FROM orders WHERE order_id = ? COLLATE NOCASE LIMIT 1",
                (samples["order_ids"][0],),
            ),
            "awb": _explain(
                conn,
                "SELECT customer_phone FROM orders WHERE awb IS NOT NULL AND awb != '' AND awb = ? COLLATE NOCASE LIMIT 1",
                (samples["awbs"][0],),
            ),
        }
        for k, plan in plans.items():
            print(f"[{k}]")
            for line in plan:
                print(" ", line)

        print("\nEnvironment")
        print(" python:", sys.version.split()[0])
        print(" platform:", sys.platform)
        print(" dataset:", N_ORDERS, "orders")
        print(" lookups_per_type:", LOOKUPS_PER_TYPE)
        print(" methodology: time.perf_counter around search_orders (includes history fetch)")
        print(" note: local microbenchmark only; not a production SLA guarantee")
        conn.close()


if __name__ == "__main__":
    main()
