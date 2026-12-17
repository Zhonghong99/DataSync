import logging
import time
from collections.abc import Iterator

import requests


def request_page(url: str, params: dict) -> dict:
    for attempt in range(3):
        try:
            response = requests.get(url, params=params, timeout=(2, 5), allow_redirects=False)
        except (requests.Timeout, requests.ConnectionError):
            if attempt == 2:
                raise
        else:
            if response.status_code == 200:
                return response.json()
            if response.status_code not in (408, 429, 500, 502, 503, 504) or attempt == 2:
                raise requests.HTTPError(f"HTTP {response.status_code}")
        logging.warning("Transient request failure, retry %d/2", attempt + 1)
        time.sleep(0.1 * 2**attempt)


def fetch(url: str, since: str) -> Iterator[dict]:
    offset = 0
    total = None
    while total is None or offset < total:
        page = request_page(url, {"since": since, "offset": offset})
        if not isinstance(page, dict) or type(page.get("total")) is not int:
            raise ValueError("Invalid API envelope")
        if total is None:
            total = page["total"]
        items = page.get("items")
        if (total != page["total"] or not isinstance(items, list)
                or len(items) != min(100, total - offset)):
            raise ValueError("Incomplete or inconsistent snapshot")
        yield from items
        offset += len(items)
