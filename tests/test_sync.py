import logging
from unittest.mock import Mock, patch

import pytest
import requests

ROW = dict(order_id="A", customer_id="C", product_name=" O'Brien ",
           quantity=3, unit_price="0.29", order_status=" completed ",
           order_date="2026-01-31", updated_at="2026-02-01T00:00:00Z")
LATER = "2026-02-02T00:00:00Z"


@pytest.fixture
def db():
    from src.database import connect
    conn = connect(":memory:")
    yield conn
    conn.close()


@pytest.mark.parametrize("field,value", [
    ("quantity", True), ("quantity", 0), ("quantity", 1.5),
    ("order_id", " "), ("customer_id", None), ("product_name", ""),
    ("unit_price", "-1"), ("unit_price", "NaN"), ("unit_price", "0.001"),
    ("order_status", "fake"), ("order_date", "2026-02-30"), ("updated_at", "bad")
])
def test_rejection(field, value):
    from src.transformer import clean
    with pytest.raises(ValueError, match=field):
        clean({**ROW, field: value})


def test_http_sync_and_report(db, caplog):
    from mock_api import serve
    from src.pipeline import sync
    from src.database import monthly
    caplog.set_level(logging.WARNING)
    rows = [ROW, dict(ROW, order_id="B", order_status="Cancelled"),
            dict(ROW, order_id="D", quantity=0, product_name="SECRET")]
    with serve(rows) as url:
        result = sync(db, url)
        assert result["inserted"] == 2 and result["rejected"] == 1
        assert sync(db, url)["unchanged"] == 2
    assert "quantity" in caplog.text and "SECRET" not in caplog.text
    assert monthly(db) == [("2026-01", 2, 87)]
    assert db.execute("select product_name from orders limit 1").fetchone() == ("O'Brien",)
    with serve([dict(ROW, updated_at=LATER, quantity=4),
                dict(ROW, order_id="E", order_date="2026-02-01")]) as url:
        assert sync(db, url)["updated"] == 1
    assert monthly(db) == [("2026-01", 2, 116), ("2026-02", 1, 87)]
    with serve(rows) as url:
        assert sync(db, url)["fetched"] == 0


def test_rollback(db):
    from src.pipeline import sync

    def broken(url, since):
        yield dict(ROW, updated_at=LATER)
        raise requests.Timeout()

    with patch("src.pipeline.fetch", return_value=iter([ROW])):
        sync(db, "mock")
    with patch("src.pipeline.fetch", broken), pytest.raises(requests.Timeout):
        sync(db, "mock")
    for table in ("orders", "checkpoint"):
        assert db.execute(f"select updated_at from {table}").fetchone() == (ROW["updated_at"],)


def test_retries():
    from src.api_client import fetch
    response = Mock(status_code=200)
    response.json.return_value = {"items": [ROW], "total": 1}
    with patch("requests.get", side_effect=[requests.Timeout(), Mock(status_code=503),
                                             response]) as get:
        assert list(fetch("mock", "")) == [ROW]
        assert get.call_args.kwargs["timeout"] == (2, 5)
    with patch("requests.get", side_effect=requests.Timeout()) as get:
        with pytest.raises(requests.Timeout):
            list(fetch("mock", ""))
        assert get.call_count == 3


def test_truncation():
    from src.api_client import fetch
    response = Mock(status_code=200)
    response.json.return_value = {"items": [], "total": 10}
    with patch("requests.get", return_value=response), pytest.raises(ValueError):
        list(fetch("mock", ""))


def test_full_demo(db):
    from generate_data import generate
    from mock_api import serve
    from src.pipeline import sync
    with serve(generate(False)) as url:
        first = sync(db, url)
        assert (first["fetched"], first["inserted"], first["rejected"]) == (1000, 980, 20)
        assert sync(db, url)["inserted"] == 0
    with serve(generate(True)) as url:
        change = sync(db, url)
        assert (change["inserted"], change["updated"]) == (50, 10)
    assert db.execute("select count(*), count(distinct order_id) from orders").fetchone() == (1030, 1030)


def test_reconciliation(db):
    from decimal import Decimal
    from generate_data import generate
    from mock_api import serve
    from src.pipeline import sync
    from src.database import monthly

    for changed in (False, True):
        rows = generate(changed)
        expected = {}
        # Fixture contract: only IDs 1 through 20 are defective.
        for row in rows[20:]:
            month = row["order_date"][:7]
            bucket = expected.setdefault(month, [0, 0])
            bucket[0] += 1
            if row["order_status"] == "Completed":
                bucket[1] += int(Decimal(row["unit_price"]) * row["quantity"] * 100)
        with serve(rows[::-1]) as url:
            sync(db, url)
        assert monthly(db) == [(k, *v) for k, v in sorted(expected.items())]


def test_repeated_page_fails_closed(db):
    from src.pipeline import sync
    page = Mock(status_code=200)
    page.json.return_value = {"total": 200, "items": [dict(ROW, order_id=str(i)) for i in range(100)]}
    with patch("requests.get", return_value=page), pytest.raises(ValueError):
        sync(db, "mock")
    assert db.execute("select count(*) from orders").fetchone() == (0,)


def test_permanent_http_error():
    from src.api_client import fetch
    with patch("requests.get", return_value=Mock(status_code=401)) as get:
        with pytest.raises(requests.HTTPError):
            list(fetch("mock", ""))
        assert get.call_count == 1
