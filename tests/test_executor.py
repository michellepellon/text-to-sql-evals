# ABOUTME: Integration tests for the DuckDB execution backend: loading the bundled
# ABOUTME: retail CSVs, executing queries, schema DDL export, and error wrapping.
from pathlib import Path

import pytest

from t2s_evals.adapters.duckdb_exec import DuckDBExecutor, ExecutionError

DATA_DIR = Path(__file__).parent.parent / "data"


@pytest.fixture(scope="module")
def executor():
    ex = DuckDBExecutor()
    ex.load_csv_dir(DATA_DIR)
    return ex


def test_loads_all_four_tables(executor):
    _, rows = executor.execute(
        "SELECT table_name FROM information_schema.tables ORDER BY table_name"
    )
    assert [r[0] for r in rows] == ["customers", "order_items", "orders", "products"]


def test_executes_query_with_columns(executor):
    columns, rows = executor.execute("SELECT COUNT(*) AS n FROM customers")
    assert columns == ["n"]
    assert rows == [(50,)]


def test_dates_are_typed(executor):
    _, rows = executor.execute("SELECT MIN(order_date) FROM orders")
    import datetime

    assert isinstance(rows[0][0], datetime.date)


def test_invalid_sql_raises_execution_error(executor):
    with pytest.raises(ExecutionError, match="nonexistent"):
        executor.execute("SELECT * FROM nonexistent")


def test_schema_ddl_names_all_tables_and_columns(executor):
    ddl = executor.schema_ddl()
    for table in ("customers", "products", "orders", "order_items"):
        assert table in ddl
    assert "signup_date" in ddl and "unit_price" in ddl
