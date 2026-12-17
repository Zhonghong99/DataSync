# DataSync | Keeping online orders up to date

What happens if a shop imports the same orders twice? Or a customer corrects an order after the monthly report comes out?

DataSync gives a retail analyst one row per order and a monthly sales report. It uses Python to collect orders from a local test API and SQLite to store them. All orders are fictional.

## How DataSync works

![DataSync flowchart showing order retrieval, validation, rollback, saving and monthly reporting](workflow.svg)

DataSync retries temporary request failures up to twice. If the request still fails or a valid order ID appears twice in the same import, the whole run rolls back.

## See what changes

| Demo run | New orders | Corrections | Orders in database | January revenue |
| --- | ---: | ---: | ---: | ---: |
| First import | 980 | 0 | 980 | RM16,733.35 |
| Same import again | 0 | 0 | 980 | RM16,733.35 |
| New and corrected orders | 50 | 10 | 1,030 | RM17,899.32 |
| Repeat those changes | 0 | 0 | 1,030 | RM17,899.32 |

**Why did January revenue rise when January still had 166 orders?** Ten existing orders had quantity corrections. For example, order `ORD-00021` changed from two mice to six at RM32.50 each. Its value went from RM65 to RM195. The database keeps one copy of that order. All 50 new orders belong to June.

The report counts every valid order. Only completed orders contribute to revenue. The first import skips 20 deliberately invalid records out of 1,000 and explains why in `logs/sync.log`.

## Try it yourself

Open a terminal in the folder containing [main.py](main.py). Use Python 3.12. The demo generates its own data and starts a local server automatically. No account or API key is needed.

```bash
python -m pip install -r requirements.txt
python main.py
python main.py
python main.py --changes
python main.py --changes
```

On Windows, you can replace `python` with `py -3.12`. Compare the January line after each run. To start over, move the generated `orders.db` to a backup folder.

## Follow one order through the code

1. [Fetch](src/api_client.py) up to 100 orders at a time. A temporary connection failure gets up to two retries.
2. [Check](src/transformer.py) the fields. An order with zero quantity goes into the rejection log.
3. [Save](src/database.py) by order ID. A new ID creates a row. A newer version of an existing ID updates that row. This is called an **upsert**.
4. [Calculate monthly sales](sql/business_reports.sql) from the saved orders. Prices are stored in sen to keep calculations exact.

[The sync process](src/pipeline.py) saves the latest accepted update time together with the orders. The next run includes that exact time because several orders can share it. This explains why the second run reads four orders but changes none.

## Check the results

Run `python -m pytest -q` to run the [20 tests](tests/test_sync.py). They cover invalid data, retries, repeated imports, failures and monthly totals.

## Limits

This demo assumes the shop gives each correction a newer timestamp. A failed import restarts from the last successful sync, so it may repeat several pages. Missing orders stay in the database. A live integration would need a way to identify deleted orders.
