# ABOUTME: Package root for t2s_evals: an eval-harness pattern for text-to-SQL systems.
# ABOUTME: Public surface: golden sets, execution-based scoring, harness, and reports.
from .golden import GoldenCase, GoldenSetError, load_golden_set
from .harness import CaseResult, RunResult, run_evals
from .report import build_report, diff_reports, render_text
from .scoring import ScoreResult, score_result

__all__ = [
    "CaseResult",
    "GoldenCase",
    "GoldenSetError",
    "RunResult",
    "ScoreResult",
    "build_report",
    "diff_reports",
    "load_golden_set",
    "render_text",
    "run_evals",
    "score_result",
]
