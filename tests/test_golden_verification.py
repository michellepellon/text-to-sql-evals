# ABOUTME: The credibility test: every reference query in the shipped golden set must
# ABOUTME: execute against the bundled dataset and return its recorded row count.
from pathlib import Path

import pytest

from t2s_evals.adapters.duckdb_exec import DuckDBExecutor
from t2s_evals.golden import load_golden_set

ROOT = Path(__file__).parent.parent
CASES = load_golden_set(ROOT / "goldens" / "retail.yaml")


@pytest.fixture(scope="module")
def executor():
    ex = DuckDBExecutor()
    ex.load_csv_dir(ROOT / "data")
    return ex


@pytest.mark.parametrize("case", CASES, ids=[c.id for c in CASES])
def test_reference_sql_executes_with_expected_rows(executor, case):
    _, rows = executor.execute(case.sql)
    assert len(rows) == case.expected_rows


def test_golden_set_has_at_least_fifteen_cases():
    assert len(CASES) >= 15


def test_every_case_carries_at_least_one_tag():
    assert all(c.tags for c in CASES)
