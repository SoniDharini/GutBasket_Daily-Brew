"""Idempotent seed of daily_brew.db from CSV files."""

from __future__ import annotations

from part_c import config
from part_c.database import seed_database


def main() -> None:
    n_orders, n_tickets = seed_database()
    print(f"Seeded {config.DB_PATH}")
    print(f"orders={n_orders} tickets={n_tickets}")


if __name__ == "__main__":
    main()
