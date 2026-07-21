# ABOUTME: Execution-result scoring: compares candidate and reference result sets as
# ABOUTME: canonicalized row multisets, with float tolerance and an optional order check.
"""Score a candidate query by comparing its executed results to the reference results.

String-matching SQL is the wrong test: two very different query texts can be
equally correct, and near-identical texts can differ by one predicate and be
wrong. Execution results are what the user receives, so results are what get
scored. Rows are canonicalized (floats snapped to a tolerance grid, decimals
unified with floats, dates ISO-formatted) and compared as multisets unless the
question itself fixes an order.
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

Row = tuple
FLOAT_TOLERANCE = 1e-6


@dataclass(frozen=True)
class ScoreResult:
    match: bool
    detail: str
    jaccard: float


def _canonical_cell(value, float_tol: float):
    if value is None:
        return ("null",)
    if isinstance(value, bool):
        return ("bool", value)
    if isinstance(value, Decimal):
        value = float(value)
    if isinstance(value, float):
        if math.isnan(value):
            return ("nan",)
        # Snap to a tolerance grid so near-equal floats canonicalize identically.
        return ("num", round(value / float_tol) * float_tol if float_tol else value)
    if isinstance(value, int):
        return ("num", float(value))
    if isinstance(value, datetime):
        return ("str", value.isoformat())
    if isinstance(value, date):
        return ("str", value.isoformat())
    return ("str", str(value))


def _canonical_row(row: Row, float_tol: float) -> tuple:
    return tuple(_canonical_cell(cell, float_tol) for cell in row)


def score_result(
    expected: list[Row],
    actual: list[Row],
    *,
    order_matters: bool = False,
    float_tol: float = FLOAT_TOLERANCE,
) -> ScoreResult:
    """Compare two executed result sets and return a match verdict with diagnostics."""
    expected_widths = {len(r) for r in expected}
    actual_widths = {len(r) for r in actual}
    if expected and actual and expected_widths != actual_widths:
        return ScoreResult(False, "column count mismatch", 0.0)

    exp_canon = [_canonical_row(r, float_tol) for r in expected]
    act_canon = [_canonical_row(r, float_tol) for r in actual]

    exp_counter = Counter(exp_canon)
    act_counter = Counter(act_canon)
    intersection = sum((exp_counter & act_counter).values())
    union = sum((exp_counter | act_counter).values())
    jaccard = 1.0 if union == 0 else intersection / union

    if order_matters:
        if exp_canon == act_canon:
            return ScoreResult(True, "match (ordered)", jaccard)
        if exp_counter == act_counter:
            return ScoreResult(False, "same rows, wrong order", jaccard)
        return ScoreResult(False, "row mismatch (ordered)", jaccard)

    if exp_counter == act_counter:
        return ScoreResult(True, "match", jaccard)
    if len(expected) != len(actual):
        return ScoreResult(False, f"row count {len(actual)} != expected {len(expected)}", jaccard)
    return ScoreResult(False, "row values differ", jaccard)
