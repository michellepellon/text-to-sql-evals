# ABOUTME: Unit tests for execution-result scoring: multiset semantics, ordering,
# ABOUTME: float tolerance, null handling, and the Jaccard diagnostic.
from t2s_evals.scoring import score_result


def test_exact_match_unordered():
    expected = [(1, "a"), (2, "b")]
    actual = [(2, "b"), (1, "a")]
    result = score_result(expected, actual)
    assert result.match
    assert result.jaccard == 1.0


def test_order_matters_detects_wrong_order():
    expected = [(1,), (2,)]
    actual = [(2,), (1,)]
    assert score_result(expected, actual, order_matters=False).match
    assert not score_result(expected, actual, order_matters=True).match


def test_duplicate_rows_use_multiset_semantics():
    expected = [(1,), (1,), (2,)]
    actual = [(1,), (2,), (2,)]
    assert not score_result(expected, actual).match


def test_float_tolerance():
    expected = [(0.1 + 0.2,)]
    actual = [(0.3,)]
    assert score_result(expected, actual).match
    assert not score_result([(0.3,)], [(0.31,)]).match


def test_none_cells_compare_equal():
    assert score_result([(None, 1)], [(None, 1)]).match
    assert not score_result([(None,)], [(0,)]).match


def test_column_count_mismatch_fails():
    result = score_result([(1, 2)], [(1,)])
    assert not result.match
    assert "column" in result.detail


def test_row_count_mismatch_fails_with_jaccard_diagnostic():
    result = score_result([(1,), (2,), (3,)], [(1,), (2,)])
    assert not result.match
    assert 0 < result.jaccard < 1


def test_decimal_and_float_compare_equal():
    from decimal import Decimal

    assert score_result([(Decimal("24.99"),)], [(24.99,)]).match


def test_empty_results_match():
    assert score_result([], []).match
