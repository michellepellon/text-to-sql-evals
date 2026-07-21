# ABOUTME: Unit tests for the golden-set loader: schema validation, duplicate ids,
# ABOUTME: and defaulting of optional fields.
import pytest

from t2s_evals.golden import GoldenSetError, load_golden_set

VALID = """
cases:
  - id: count_customers
    question: How many customers are there?
    sql: SELECT COUNT(*) FROM customers
    tags: [easy, aggregate]
    expected_rows: 1
  - id: texas_cities
    question: Which cities are in Texas?
    sql: SELECT DISTINCT city FROM customers WHERE state = 'TX'
    tags: [filter]
    order_matters: false
    expected_rows: 2
"""


def write(tmp_path, text):
    p = tmp_path / "goldens.yaml"
    p.write_text(text)
    return p


def test_loads_valid_set(tmp_path):
    cases = load_golden_set(write(tmp_path, VALID))
    assert len(cases) == 2
    assert cases[0].id == "count_customers"
    assert cases[0].order_matters is False
    assert cases[1].tags == ["filter"]


def test_duplicate_ids_rejected(tmp_path):
    text = VALID + """
  - id: count_customers
    question: Duplicate id case
    sql: SELECT 1
    tags: [easy]
    expected_rows: 1
"""
    with pytest.raises(GoldenSetError, match="[Dd]uplicate"):
        load_golden_set(write(tmp_path, text))


@pytest.mark.parametrize("missing", ["id", "question", "sql", "expected_rows"])
def test_missing_required_field_rejected(tmp_path, missing):
    case = {
        "id": "x",
        "question": "q",
        "sql": "SELECT 1",
        "tags": ["easy"],
        "expected_rows": 1,
    }
    del case[missing]
    import yaml

    with pytest.raises(GoldenSetError, match=missing):
        load_golden_set(write(tmp_path, yaml.safe_dump({"cases": [case]})))


def test_tags_must_be_string_list(tmp_path):
    text = """
cases:
  - id: x
    question: q
    sql: SELECT 1
    tags: easy
    expected_rows: 1
"""
    with pytest.raises(GoldenSetError, match="tags"):
        load_golden_set(write(tmp_path, text))


def test_empty_cases_rejected(tmp_path):
    with pytest.raises(GoldenSetError, match="cases"):
        load_golden_set(write(tmp_path, "cases: []"))
