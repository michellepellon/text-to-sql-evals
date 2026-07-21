# ABOUTME: Integration tests for the harness: full generate → execute → score loop
# ABOUTME: against real DuckDB using the offline lookup generator (a test fixture).
from pathlib import Path

import pytest

from t2s_evals.adapters.duckdb_exec import DuckDBExecutor
from t2s_evals.adapters.generate import LookupGenerator
from t2s_evals.golden import GoldenCase
from t2s_evals.harness import run_evals

DATA_DIR = Path(__file__).parent.parent / "data"

CASES = [
    GoldenCase(
        id="count_customers",
        question="How many customers are there?",
        sql="SELECT COUNT(*) FROM customers",
        expected_rows=1,
        tags=["easy"],
    ),
    GoldenCase(
        id="tx_customers",
        question="How many customers are in Texas?",
        sql="SELECT COUNT(*) FROM customers WHERE state = 'TX'",
        expected_rows=1,
        tags=["filter"],
    ),
    GoldenCase(
        id="categories",
        question="List the distinct product categories.",
        sql="SELECT DISTINCT category FROM products",
        expected_rows=4,
        tags=["easy"],
    ),
]


@pytest.fixture(scope="module")
def executor():
    ex = DuckDBExecutor()
    ex.load_csv_dir(DATA_DIR)
    return ex


def test_full_run_scores_correct_and_incorrect_sql(executor):
    generator = LookupGenerator(
        {
            # Different SQL text, same results — must pass (execution-based scoring).
            "count_customers": "SELECT COUNT(customer_id) FROM customers",
            # Wrong predicate — must fail.
            "tx_customers": "SELECT COUNT(*) FROM customers WHERE state = 'CO'",
            # Same results, different form — must pass.
            "categories": "SELECT category FROM products GROUP BY category",
        }
    )
    result = run_evals(CASES, generator, executor)
    by_id = {c.case_id: c for c in result.cases}
    assert by_id["count_customers"].passed
    assert not by_id["tx_customers"].passed
    assert by_id["categories"].passed
    assert result.accuracy == pytest.approx(2 / 3)


def test_generation_error_is_a_failure_not_a_crash(executor):
    generator = LookupGenerator({})  # knows no cases
    result = run_evals(CASES[:1], generator, executor)
    case = result.cases[0]
    assert not case.passed
    assert case.error is not None


def test_candidate_sql_error_is_a_failure_not_a_crash(executor):
    generator = LookupGenerator({"count_customers": "SELECT * FROM missing_table"})
    result = run_evals(CASES[:1], generator, executor)
    case = result.cases[0]
    assert not case.passed
    assert "missing_table" in case.error
