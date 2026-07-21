# ABOUTME: Golden-set loader and validator: YAML cases with id, question, reference SQL,
# ABOUTME: tags, order sensitivity, and a recorded expected row count as a verification anchor.
"""Load and validate a golden set.

A golden case pairs a natural-language question with hand-verified reference
SQL. The reference results, produced by executing that SQL, are the ground
truth candidates are scored against. `expected_rows` records the verified row
count so `t2s-evals verify` can detect drift between the golden set and the
dataset.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml


class GoldenSetError(Exception):
    """Raised when a golden-set file is missing, malformed, or inconsistent."""


@dataclass(frozen=True)
class GoldenCase:
    id: str
    question: str
    sql: str
    expected_rows: int
    tags: list[str] = field(default_factory=list)
    order_matters: bool = False


REQUIRED_FIELDS = ("id", "question", "sql", "expected_rows")


def load_golden_set(path: str | Path) -> list[GoldenCase]:
    path = Path(path)
    if not path.exists():
        raise GoldenSetError(f"golden set not found: {path}")
    doc = yaml.safe_load(path.read_text())
    if not isinstance(doc, dict) or not isinstance(doc.get("cases"), list) or not doc["cases"]:
        raise GoldenSetError(f"{path}: expected a non-empty top-level 'cases' list")

    cases: list[GoldenCase] = []
    seen: set[str] = set()
    for i, raw in enumerate(doc["cases"]):
        if not isinstance(raw, dict):
            raise GoldenSetError(f"{path}: case {i} is not a mapping")
        for f in REQUIRED_FIELDS:
            if f not in raw or raw[f] in (None, ""):
                raise GoldenSetError(f"{path}: case {i} missing required field '{f}'")
        tags = raw.get("tags", [])
        if not isinstance(tags, list) or not all(isinstance(t, str) for t in tags):
            raise GoldenSetError(f"{path}: case '{raw['id']}' tags must be a list of strings")
        if raw["id"] in seen:
            raise GoldenSetError(f"{path}: duplicate case id '{raw['id']}'")
        seen.add(raw["id"])
        cases.append(
            GoldenCase(
                id=str(raw["id"]),
                question=str(raw["question"]).strip(),
                sql=str(raw["sql"]).strip(),
                expected_rows=int(raw["expected_rows"]),
                tags=[str(t) for t in tags],
                order_matters=bool(raw.get("order_matters", False)),
            )
        )
    return cases
