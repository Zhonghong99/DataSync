import sqlite3
from pathlib import Path

SQL = Path(__file__).resolve().parents[1] / "sql"


def connect(path: str | Path) -> sqlite3.Connection:
    db = sqlite3.connect(path)
    db.executescript((SQL / "schema.sql").read_text(encoding="utf8"))
    return db


def save(db: sqlite3.Connection, row: dict) -> str:
    previous = db.execute("SELECT updated_at FROM orders WHERE order_id = :order_id", row).fetchone()
    if previous and previous[0] >= row["updated_at"]:
        return "unchanged"
    db.execute("""
        INSERT INTO orders (order_id, customer_id, product_name, quantity, price_sen,
                            order_status, order_date, updated_at)
        VALUES (:order_id, :customer_id, :product_name, :quantity, :price_sen,
                :order_status, :order_date, :updated_at)
        ON CONFLICT(order_id) DO UPDATE SET
            customer_id = excluded.customer_id, product_name = excluded.product_name,
            quantity = excluded.quantity, price_sen = excluded.price_sen,
            order_status = excluded.order_status, order_date = excluded.order_date,
            updated_at = excluded.updated_at
        WHERE excluded.updated_at > orders.updated_at
    """, row)
    return "updated" if previous else "inserted"


def monthly(db: sqlite3.Connection) -> list[tuple]:
    return db.execute((SQL / "business_reports.sql").read_text(encoding="utf8")).fetchall()
