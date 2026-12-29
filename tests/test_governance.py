from pathlib import Path

import pytest

from src.config import load_config
from src.governance import policy_statements, region_filter_sql
from src.quality import QualityGateError, check_quarantine_rate

ROOT = Path(__file__).parents[1]


def test_region_filter_denies_by_default():
    sql = region_filter_sql(load_config("prod", ROOT))

    assert "WHEN region = 'north' THEN is_account_group_member('sales-north')" in sql
    assert "ELSE FALSE" in sql


def test_functions_are_created_before_they_are_used():
    statements = policy_statements(load_config("prod", ROOT))
    kinds = [statement.split()[0] for statement in statements]

    assert kinds == ["CREATE", "CREATE", "ALTER", "ALTER", "ALTER"]


def test_every_gold_table_has_a_row_filter():
    sql = "\n".join(policy_statements(load_config("prod", ROOT)))

    for table in ("customer_summary", "daily_revenue"):
        assert f"ALTER TABLE prod.sales.{table} SET ROW FILTER" in sql


def test_no_policies_when_disabled():
    assert policy_statements(load_config("free", ROOT)) == []


def test_quality_gate():
    assert check_quarantine_rate(100, 2, 0.02) == 0.02
    assert check_quarantine_rate(0, 0, 0.02) == 0
    with pytest.raises(QualityGateError, match="3 of 100"):
        check_quarantine_rate(100, 3, 0.02)
