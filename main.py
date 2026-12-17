import argparse
import json
import logging
import sqlite3
from contextlib import closing
from pathlib import Path

import requests

from generate_data import DATA, generate
from mock_api import serve
from src.database import connect, monthly
from src.pipeline import sync

ROOT = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser(description="Synchronize a RetailFlow snapshot")
    parser.add_argument("--changes", action="store_true", help="Use the second demo snapshot")
    args = parser.parse_args()
    logs = ROOT / "logs"
    logs.mkdir(exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.FileHandler(logs / "sync.log"), logging.StreamHandler()])
    logging.info("Starting snapshot=%s", "changes" if args.changes else "baseline")
    try:
        source = DATA / "orders.json"
        if args.changes or not source.exists():
            rows = generate(args.changes)
        else:
            rows = json.loads(source.read_text(encoding="utf8"))
        with closing(connect(ROOT / "orders.db")) as db:
            with serve(rows) as url:
                summary = sync(db, url)
            logging.info("Committed %s", json.dumps(summary))
            print("Month    Orders    Revenue (MYR)")
            for month, count, sen in monthly(db):
                print(f"{month} {count:7} {sen // 100:12,}.{sen % 100:02}")
    except (OSError, ValueError, sqlite3.Error, requests.RequestException) as exc:
        logging.error("Run failed (%s). Check source and database before retrying.", type(exc).__name__)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
