CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY NOT NULL,
    customer_id TEXT NOT NULL,
    product_name TEXT NOT NULL,
    quantity INTEGER NOT NULL CHECK(quantity BETWEEN 1 AND 10000),
    price_sen INTEGER NOT NULL CHECK(price_sen >= 0),
    order_status TEXT NOT NULL CHECK(order_status IN ('Completed','Pending','Cancelled','Refunded')),
    order_date TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS checkpoint (
    id INTEGER PRIMARY KEY CHECK(id = 1),
    updated_at TEXT NOT NULL
);
INSERT OR IGNORE INTO checkpoint VALUES (1, '');
