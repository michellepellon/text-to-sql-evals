# ABOUTME: The eval loop: for each golden case, generate candidate SQL, execute both
# ABOUTME: candidate and reference against the backend, and score the result sets.
"""Orchestrates generate → execute → score.

Failures are data, not crashes: a generation error or a candidate query that
fails to execute is recorded as a failed case with its reason, and the run
continues. Reference SQL failing to execute is different — that means the
golden set itself is broken, so it raises.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .adapters.duckdb_exec import DuckDBExecutor, ExecutionError
from .adapters.generate import GenerationError, SQLGenerator
from .golden import GoldenCase
from .scoring import score_result


@dataclass
class CaseResult:
    case_id: str
    tags: list[str]
    passed: bool
    detail: str
    jaccard: float
    candidate_sql: str | None
    error: str | None


@dataclass
class RunResult:
    cases: list[CaseResult] = field(default_factory=list)

    @property
    def accuracy(self) -> float:
        if not self.cases:
            return 0.0
        return sum(c.passed for c in self.cases) / len(self.cases)


def run_evals(
    cases: list[GoldenCase],
    generator: SQLGenerator,
    executor: DuckDBExecutor,
) -> RunResult:
    schema = executor.schema_ddl()
    result = RunResult()
    for case in cases:
        try:
            _, reference_rows = executor.execute(case.sql)
        except ExecutionError as exc:
            raise ExecutionError(
                f"reference SQL for golden case '{case.id}' failed: {exc}"
            ) from exc

        candidate_sql: str | None = None
        try:
            candidate_sql = generator.generate(case.question, schema, case_id=case.id)
            _, candidate_rows = executor.execute(candidate_sql)
        except (GenerationError, ExecutionError) as exc:
            result.cases.append(
                CaseResult(case.id, case.tags, False, "error", 0.0, candidate_sql, str(exc))
            )
            continue

        score = score_result(reference_rows, candidate_rows, order_matters=case.order_matters)
        result.cases.append(
            CaseResult(
                case.id, case.tags, score.match, score.detail, score.jaccard, candidate_sql, None
            )
        )
    return result
