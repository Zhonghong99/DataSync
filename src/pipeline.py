import logging
import sqlite3

from .api_client import fetch
from .database import save
from .transformer import clean


def sync(db: sqlite3.Connection, url: str) -> dict:
    counts = dict(fetched=0, inserted=0, updated=0, unchanged=0, rejected=0)
    with db:
        db.execute("BEGIN IMMEDIATE")
        since = db.execute("SELECT updated_at FROM checkpoint").fetchone()[0]
        latest = since
        seen = set()
        for raw in fetch(url, since):
            counts["fetched"] += 1
            try:
                row = clean(raw)
            except ValueError as exc:
                counts["rejected"] += 1
                logging.warning("Rejected result #%d invalid field=%s", counts["fetched"], exc)
                continue
            if row["order_id"] in seen:
                raise ValueError("Duplicate order in source snapshot")
            seen.add(row["order_id"])
            counts[save(db, row)] += 1
            latest = max(latest, row["updated_at"])
        db.execute("UPDATE checkpoint SET updated_at = ?", (latest,))
    return dict(counts, since=since, checkpoint=latest)
