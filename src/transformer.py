import re
from datetime import date, datetime
from decimal import Decimal


def valid_time(value: object) -> bool:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value):
        return False
    try:
        datetime.fromisoformat(value)
        return True
    except ValueError:
        return False


def clean(row: dict) -> dict:
    if not isinstance(row, dict):
        raise ValueError("record")
    out = {}
    for key in ("order_id", "customer_id", "product_name", "order_status", "order_date"):
        value = row.get(key)
        if not isinstance(value, str) or not 1 <= len(value.strip()) <= 128 or not value.strip().isprintable():
            raise ValueError(key)
        out[key] = value.strip()
    out["order_status"] = out["order_status"].title()
    if out["order_status"] not in {"Completed", "Pending", "Cancelled", "Refunded"}:
        raise ValueError("order_status")
    try:
        if date.fromisoformat(out["order_date"]).isoformat() != out["order_date"]:
            raise ValueError
    except ValueError:
        raise ValueError("order_date") from None
    if not valid_time(row.get("updated_at")):
        raise ValueError("updated_at")
    qty = row.get("quantity")
    if type(qty) is not int or not 1 <= qty <= 10000:
        raise ValueError("quantity")
    price = row.get("unit_price")
    if not isinstance(price, str) or not re.fullmatch(r"[0-9]{1,7}(?:\.[0-9]{1,2})?", price):
        raise ValueError("unit_price")
    return dict(out, quantity=qty, price_sen=int(Decimal(price)*100), updated_at=row["updated_at"])
