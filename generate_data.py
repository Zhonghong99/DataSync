"""Build repeatable RetailFlow source snapshots."""
import json
from datetime import date, timedelta
from pathlib import Path

DATA = Path(__file__).parent / "data"
PRODUCTS = [("Keyboard", "89.90"), ("Mouse", "32.50"), ("USB hub", "45.99"),
            ("Laptop stand", "79.00"), ("Cable", "12.30")]


def generate(changed: bool) -> list[dict]:
    rows = []
    for i in range(1, 1051 if changed else 1001):
        name, price = PRODUCTS[i % len(PRODUCTS)]
        day = date(2026, 1, 1) + timedelta(days=(i - 1) // 6)
        status = {0: "Cancelled", 1: "Pending", 2: "Refunded"}.get(i % 13, "Completed")
        row = dict(order_id=f"ORD-{i:05}", customer_id=f"C-{i % 217:03}",
                   product_name=name, unit_price=price, quantity=i % 4 + 1,
                   order_status=status, order_date=day.isoformat(),
                   updated_at=f"{day}T12:00:00Z")
        if i <= 20:
            field, bad = [("quantity", 0), ("unit_price", "-1.00"),
                          ("order_status", "Unknown"), ("customer_id", "")][i % 4]
            row[field] = bad
        if changed and 21 <= i <= 30:
            row.update(quantity=6, updated_at="2026-07-01T00:00:00Z")
        rows.append(row)
    return rows


if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    (DATA / "orders.json").write_text(json.dumps(generate(False), indent=2), encoding="utf8")
