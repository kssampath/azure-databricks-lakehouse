from datetime import date, datetime
from decimal import Decimal

import pytest

pytest.importorskip("pyspark")

from src import transformations as t  # noqa: E402

EARLY = datetime(2026, 12, 1, 8)
LATE = datetime(2026, 12, 1, 9)

ORDER_COLUMNS = (
    "order_id string, customer_id string, amount string, status string, "
    "order_date string, _ingested_at timestamp"
)
CUSTOMER_COLUMNS = (
    "customer_id string, customer_name string, email string, region string, _ingested_at timestamp"
)


@pytest.fixture
def typed(spark):
    def build(*rows):
        return t.type_orders(spark.createDataFrame(list(rows), ORDER_COLUMNS))

    return build


@pytest.fixture
def customers(spark):
    rows = [
        ("1", "Asha", "asha@example.com", "north", EARLY),
        ("2", "Ravi", " Ravi@Example.com ", "North", EARLY),
        ("3", "Meera", "", "", EARLY),
    ]
    return t.clean_customers(spark.createDataFrame(rows, CUSTOMER_COLUMNS))


@pytest.mark.parametrize(
    ("row", "error"),
    [
        (("1", "1", "10.00", "completed", "2026-12-01", EARLY), None),
        (("x", "1", "10.00", "completed", "2026-12-01", EARLY), "invalid order_id"),
        (("1", None, "10.00", "completed", "2026-12-01", EARLY), "invalid customer_id"),
        (("1", "1", "not_a_number", "completed", "2026-12-01", EARLY), "invalid amount"),
        (("1", "1", "-5", "completed", "2026-12-01", EARLY), "negative amount"),
        (("1", "1", "10.00", "completed", "2026-13-45", EARLY), "invalid order_date"),
    ],
)
def test_type_orders_names_the_problem(typed, row, error):
    assert typed(row).first()["_error"] == error


def test_valid_orders_casts_and_normalises(typed):
    row = t.valid_orders(typed((" 7 ", "1", " 10.50 ", " Completed ", "2026-12-01", EARLY))).first()

    assert row["order_id"] == 7
    assert row["amount"] == Decimal("10.50")
    assert row["status"] == "completed"
    assert row["order_date"] == date(2026, 12, 1)


def test_valid_orders_keeps_the_latest_version(typed):
    rows = t.valid_orders(
        typed(
            ("1", "1", "20.00", "completed", "2026-12-01", LATE),
            ("1", "1", "10.00", "completed", "2026-12-01", EARLY),
            ("1", "1", "10.00", "completed", "2026-12-01", EARLY),
        )
    ).collect()

    assert [row["amount"] for row in rows] == [Decimal("20.00")]


def test_every_row_is_either_valid_or_quarantined(typed):
    df = typed(
        ("1", "1", "10.00", "completed", "2026-12-01", EARLY),
        ("2", "1", "bad", "completed", "2026-12-01", EARLY),
    )
    rejected = t.quarantined_orders(df).collect()

    assert t.valid_orders(df).count() == 1
    assert [(r["_raw_amount"], r["_error"]) for r in rejected] == [("bad", "invalid amount")]


def test_clean_customers(customers):
    rows = {row["customer_id"]: row for row in customers.collect()}

    assert rows[2]["email"] == "ravi@example.com"
    assert rows[2]["region"] == "north"
    assert rows[3]["email"] is None
    assert rows[3]["region"] == t.UNKNOWN_REGION


def test_customer_summary(typed, customers):
    orders = t.valid_orders(
        typed(
            ("1", "1", "10.00", "completed", "2026-12-01", EARLY),
            ("2", "1", "5.00", "completed", "2026-12-02", EARLY),
            ("3", "1", "99.00", "cancelled", "2026-12-03", EARLY),
            ("4", "2", "50.00", "completed", "2026-12-01", EARLY),
            ("5", "42", "7.00", "completed", "2026-12-01", EARLY),
        )
    )
    rows = {row["customer_id"]: row for row in t.customer_summary(orders, customers).collect()}

    assert rows[1]["total_spend"] == Decimal("15.00")
    assert rows[1]["order_count"] == 2
    assert rows[1]["last_order_date"] == date(2026, 12, 2)
    assert (rows[2]["region_rank"], rows[1]["region_rank"]) == (1, 2)
    # Customer 42 is not in the master data, but the spend is kept.
    assert rows[42]["region"] == t.UNKNOWN_REGION
    assert rows[42]["total_spend"] == Decimal("7.00")


def test_daily_revenue_matches_customer_summary(typed, customers):
    orders = t.valid_orders(
        typed(
            ("1", "1", "10.00", "completed", "2026-12-01", EARLY),
            ("2", "2", "5.00", "completed", "2026-12-01", EARLY),
            ("3", "42", "7.00", "completed", "2026-12-02", EARLY),
        )
    )
    daily = {
        (r["order_date"], r["region"]): r["revenue"]
        for r in t.daily_revenue(orders, customers).collect()
    }
    total = sum(r["total_spend"] for r in t.customer_summary(orders, customers).collect())

    assert daily[(date(2026, 12, 1), "north")] == Decimal("15.00")
    assert sum(daily.values()) == total
