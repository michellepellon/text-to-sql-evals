# ABOUTME: Report building and comparison: overall and per-tag accuracy, JSON
# ABOUTME: serialization, text rendering, and run-over-run regression diffing.
"""Turn a RunResult into something you can read, store, and compare.

The JSON report is the durable artifact: check it in or stash it per run, then
`diff_reports` (or `t2s-evals run --baseline`) tells you which cases regressed
after a prompt, model, or schema change.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from .harness import RunResult


def build_report(run: RunResult, *, generator_name: str) -> dict:
    by_tag: dict[str, dict] = {}
    for case in run.cases:
        for tag in case.tags:
            bucket = by_tag.setdefault(tag, {"passed": 0, "total": 0})
            bucket["total"] += 1
            bucket["passed"] += int(case.passed)
    for bucket in by_tag.values():
        bucket["accuracy"] = bucket["passed"] / bucket["total"]

    return {
        "generator": generator_name,
        "overall": {
            "passed": sum(c.passed for c in run.cases),
            "total": len(run.cases),
            "accuracy": run.accuracy,
        },
        "by_tag": dict(sorted(by_tag.items())),
        "cases": [asdict(c) for c in run.cases],
    }


def save_report(report: dict, path: str | Path) -> None:
    Path(path).write_text(json.dumps(report, indent=2) + "\n")


def load_report(path: str | Path) -> dict:
    return json.loads(Path(path).read_text())


def diff_reports(old: dict, new: dict) -> dict:
    old_cases = {c["case_id"]: c["passed"] for c in old["cases"]}
    new_cases = {c["case_id"]: c["passed"] for c in new["cases"]}
    shared = sorted(set(old_cases) & set(new_cases))
    return {
        "regressions": [cid for cid in shared if old_cases[cid] and not new_cases[cid]],
        "improvements": [cid for cid in shared if not old_cases[cid] and new_cases[cid]],
        "accuracy_delta": new["overall"]["accuracy"] - old["overall"]["accuracy"],
    }


def render_text(report: dict) -> str:
    overall = report["overall"]
    lines = [
        f"generator: {report['generator']}",
        f"overall:   {overall['passed']}/{overall['total']} ({overall['accuracy']:.1%})",
        "by tag:",
    ]
    for tag, bucket in report["by_tag"].items():
        lines.append(f"  {tag:<12} {bucket['passed']}/{bucket['total']} ({bucket['accuracy']:.1%})")
    failures = [c for c in report["cases"] if not c["passed"]]
    if failures:
        lines.append("failures:")
        for c in failures:
            reason = c["error"] or c["detail"]
            lines.append(f"  {c['case_id']}: {reason}")
    return "\n".join(lines)
