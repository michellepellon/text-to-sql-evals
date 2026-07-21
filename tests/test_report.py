# ABOUTME: Unit tests for report building: per-tag accuracy, JSON round-trip,
# ABOUTME: and run-over-run regression diffing.
import json

from t2s_evals.harness import CaseResult, RunResult
from t2s_evals.report import build_report, diff_reports, render_text


def make_run():
    cases = [
        CaseResult("a", tags=["easy"], passed=True, detail="match", jaccard=1.0, candidate_sql="s1", error=None),
        CaseResult("b", tags=["easy", "join"], passed=False, detail="row values differ", jaccard=0.4, candidate_sql="s2", error=None),
        CaseResult("c", tags=["join"], passed=True, detail="match", jaccard=1.0, candidate_sql="s3", error=None),
    ]
    return RunResult(cases=cases)


def test_per_tag_accuracy():
    report = build_report(make_run(), generator_name="test")
    assert report["overall"]["accuracy"] == 2 / 3
    assert report["by_tag"]["easy"]["passed"] == 1
    assert report["by_tag"]["easy"]["total"] == 2
    assert report["by_tag"]["join"]["accuracy"] == 0.5


def test_report_is_json_serializable():
    report = build_report(make_run(), generator_name="test")
    assert json.loads(json.dumps(report))["overall"]["total"] == 3


def test_diff_finds_regressions_and_improvements():
    old = build_report(make_run(), generator_name="test")
    new_run = make_run()
    new_run.cases[0] = CaseResult("a", ["easy"], False, "row values differ", 0.2, "s1x", None)
    new_run.cases[1] = CaseResult("b", ["easy", "join"], True, "match", 1.0, "s2x", None)
    diff = diff_reports(old, build_report(new_run, generator_name="test"))
    assert diff["regressions"] == ["a"]
    assert diff["improvements"] == ["b"]


def test_render_text_mentions_totals_and_tags():
    text = render_text(build_report(make_run(), generator_name="test"))
    assert "2/3" in text
    assert "join" in text
