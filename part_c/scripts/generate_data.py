"""Generate orders.csv and tickets.csv with fixed seed (includes PDF originals).

Original sample rows are preserved verbatim from the assignment PDF samples.
No additional orders/tickets are generated for original sample phones.
"""

from __future__ import annotations

import csv
import random
from datetime import datetime, timedelta

from part_c import config

RANDOM_SEED = 42
TARGET_ORDERS = 1000
TARGET_TICKETS = 17  # total tickets including the two originals

# --- Assignment PDF originals (verbatim field values) ---
# items "Product xN" split into product + quantity for our schema; totals unchanged.
ORIGINAL_ORDERS = [
    {
        "order_id": "DB10231",
        "created_at": "2026-11-20T10:12:00",
        "customer_name": "Asha R",
        "customer_phone": "9876500011",
        "product": "Cold Brew 6-pack",
        "quantity": "1",
        "total_amount": "540",
        "pincode": "560034",
        "status": "shipped",
        "courier": "Delhivery",
        "awb": "DL883201",
    },
    {
        "order_id": "DB10232",
        "created_at": "2026-11-21T14:40:00",
        "customer_name": "Rohit K",
        "customer_phone": "9876500022",
        "product": "Beans 250g",
        "quantity": "2",
        "total_amount": "798",
        "pincode": "400050",
        "status": "delivered",
        "courier": "BlueDart",
        "awb": "BD772110",
    },
    {
        "order_id": "DB10233",
        "created_at": "2026-11-25T09:05:00",
        "customer_name": "Asha R",
        "customer_phone": "9876500011",
        "product": "Instant Coffee",
        "quantity": "3",
        "total_amount": "747",
        "pincode": "560034",
        "status": "packed",
        "courier": "",
        "awb": "",
    },
    {
        "order_id": "DB10234",
        "created_at": "2026-11-18T18:22:00",
        "customer_name": "Meera S",
        "customer_phone": "9876500033",
        "product": "Cold Brew 6-pack",
        "quantity": "1",
        "total_amount": "540",
        "pincode": "110017",
        "status": "returned",
        "courier": "Delhivery",
        "awb": "DL883355",
    },
]

ORIGINAL_TICKETS = [
    {
        "ticket_id": "T501",
        "created_at": "2026-11-26T11:00:00",
        "customer_name": "Asha R",
        "customer_phone": "9876500011",
        "channel": "whatsapp",
        "message": "where is my order??",
        "status": "open",
    },
    {
        "ticket_id": "T502",
        "created_at": "2026-11-26T12:30:00",
        "customer_name": "Meera S",
        "customer_phone": "9876500033",
        "channel": "email",
        "message": "I never got my coffee, refund please",
        "status": "open",
    },
]

PROTECTED_PHONES = {o["customer_phone"] for o in ORIGINAL_ORDERS}

# Catalog prices implied by PDF samples (fictional assessment catalog).
PRODUCTS = [
    ("Cold Brew 6-pack", 540),
    ("Beans 250g", 399),
    ("Instant Coffee", 249),
]

COURIERS = ["Delhivery", "BlueDart", "Shadowfax", "Xpressbees"]
STATUSES = ["packed", "shipped", "delivered", "returned"]
FIRST_NAMES = [
    "Neha", "Amit", "Priya", "Karan", "Sneha", "Vikram", "Ananya",
    "Suresh", "Divya", "Arjun", "Pooja", "Nikhil", "Isha", "Manish",
]
LAST_NAMES = ["S", "P", "M", "N", "T", "K", "R", "B", "D", "G"]
PINCODES = [
    "110001", "400001", "560001", "600001", "700001", "500001", "380001",
    "411001", "302001", "226001", "641001", "682001", "395001", "751001",
]


def _write_csv(path, fieldnames, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def generate(seed: int = RANDOM_SEED) -> tuple[int, int]:
    rng = random.Random(seed)
    reference = config.get_reference_datetime()
    orders: list[dict[str, str]] = [dict(r) for r in ORIGINAL_ORDERS]
    tickets: list[dict[str, str]] = [dict(r) for r in ORIGINAL_TICKETS]

    customers: list[tuple[str, str]] = []
    phone_num = 9000000100
    while len(customers) < 300:
        phone = str(phone_num)
        phone_num += 1
        if phone in PROTECTED_PHONES:
            continue
        name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"
        customers.append((name, phone))

    remaining = TARGET_ORDERS - len(orders)
    order_targets: list[tuple[str, str, int]] = []
    for i, (name, phone) in enumerate(customers):
        if remaining <= 0:
            break
        if i < 40:
            n = rng.randint(3, 5)
        elif i < 120:
            n = rng.randint(2, 3)
        else:
            n = 1
        n = min(n, remaining)
        order_targets.append((name, phone, n))
        remaining -= n
    idx = 0
    while remaining > 0:
        name, phone = customers[idx % len(customers)]
        order_targets.append((name, phone, 1))
        remaining -= 1
        idx += 1

    next_id = 10235
    used_awbs = {o["awb"] for o in orders if o["awb"]}

    # Spread synthetic orders across ~60 days ending at the reference date.
    for name, phone, n in order_targets:
        for _ in range(n):
            product, price = rng.choice(PRODUCTS)
            qty = rng.choice([1, 1, 1, 2, 3])
            # Mix: recent shipped, overdue shipped, packed, delivered, returned
            status = rng.choices(
                STATUSES, weights=[0.18, 0.30, 0.40, 0.12], k=1
            )[0]
            day_offset = rng.randint(0, 59)
            created = reference - timedelta(
                days=day_offset,
                hours=rng.randint(0, 23),
                minutes=rng.randint(0, 59),
            )
            # Bias some shipped orders to be overdue (>7 days) and some recent (<=7)
            if status == "shipped":
                if rng.random() < 0.45:
                    created = reference - timedelta(
                        days=rng.randint(8, 45),
                        hours=rng.randint(0, 23),
                    )
                else:
                    created = reference - timedelta(
                        days=rng.randint(0, 7),
                        hours=rng.randint(0, 23),
                    )

            courier = ""
            awb = ""
            if status != "packed":
                courier = rng.choice(COURIERS)
                while True:
                    awb = f"{courier[:2].upper()}{rng.randint(100000, 999999)}"
                    if awb not in used_awbs:
                        used_awbs.add(awb)
                        break

            orders.append(
                {
                    "order_id": f"DB{next_id}",
                    "created_at": created.strftime("%Y-%m-%dT%H:%M:%S"),
                    "customer_name": name,
                    "customer_phone": phone,
                    "product": product,
                    "quantity": str(qty),
                    "total_amount": str(price * qty),
                    "pincode": rng.choice(PINCODES),
                    "status": status,
                    "courier": courier,
                    "awb": awb,
                }
            )
            next_id += 1

    # Exactly TARGET_TICKETS total (2 originals + 15 synthetic).
    needed = TARGET_TICKETS - len(tickets)
    ticket_id = 503
    messages = [
        "Where can I find the tracking number?",
        "Can someone check my delivery status?",
        "Could you share an update on my order?",
        "I want a refund for a damaged bottle.",
        "Please help me find my order details.",
    ]
    multi = [c for c in customers if c[1] not in PROTECTED_PHONES][:4]
    # At least two customers with multiple open tickets
    for name, phone in multi[:2]:
        for _ in range(2):
            if needed <= 0:
                break
            tickets.append(
                {
                    "ticket_id": f"T{ticket_id}",
                    "created_at": (reference - timedelta(hours=rng.randint(1, 48))).strftime(
                        "%Y-%m-%dT%H:%M:%S"
                    ),
                    "customer_name": name,
                    "customer_phone": phone,
                    "channel": rng.choice(["whatsapp", "email"]),
                    "message": rng.choice(messages),
                    "status": "open",
                }
            )
            ticket_id += 1
            needed -= 1

    pool = [c for c in customers if c[1] not in PROTECTED_PHONES][4:]
    rng.shuffle(pool)
    for name, phone in pool:
        if needed <= 0:
            break
        # Mostly open; a few closed so open list stays useful
        status = "open" if needed > 2 or rng.random() < 0.85 else "closed"
        tickets.append(
            {
                "ticket_id": f"T{ticket_id}",
                "created_at": (reference - timedelta(hours=rng.randint(1, 72))).strftime(
                    "%Y-%m-%dT%H:%M:%S"
                ),
                "customer_name": name,
                "customer_phone": phone,
                "channel": rng.choice(["whatsapp", "email"]),
                "message": rng.choice(messages),
                "status": status,
            }
        )
        ticket_id += 1
        needed -= 1

    assert len(orders) == TARGET_ORDERS, len(orders)
    assert len(tickets) == TARGET_TICKETS, len(tickets)
    assert not any(
        o["customer_phone"] in PROTECTED_PHONES and o["order_id"] not in {
            "DB10231", "DB10232", "DB10233", "DB10234"
        }
        for o in orders
    )

    fields_o = list(ORIGINAL_ORDERS[0].keys())
    fields_t = list(ORIGINAL_TICKETS[0].keys())
    _write_csv(config.ORDERS_CSV, fields_o, orders)
    _write_csv(config.TICKETS_CSV, fields_t, tickets)
    open_n = sum(1 for t in tickets if t["status"] == "open")
    print(f"Wrote {len(orders)} orders -> {config.ORDERS_CSV}")
    print(f"Wrote {len(tickets)} tickets ({open_n} open) -> {config.TICKETS_CSV}")
    print(f"Reference datetime: {reference.isoformat()}")
    return len(orders), len(tickets)


if __name__ == "__main__":
    generate()
