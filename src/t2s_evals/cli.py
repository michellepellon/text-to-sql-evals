# ABOUTME: Command-line interface: `t2s-evals verify` checks the golden set against the
# ABOUTME: dataset; `t2s-evals run` scores a candidate set or a Claude generator against it.
"""CLI entry points.

`verify` — execute every reference query and check its recorded row count.
Run it whenever the dataset or golden set changes.

`run` — score candidates. Two sources: `--candidates file.yaml` (a
{case_id: sql} mapping produced by any external system) or `--claude`
(live generation through the Claude API; requires ANTHROPIC_API_KEY).
`--fail-under 0.8` makes the exit code a CI gate.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

from .adapters.duckdb_exec import DuckDBExecutor, ExecutionError
from .adapters.generate import ClaudeGenerator, GenerationError, LookupGenerator
from .golden import GoldenSetError, load_golden_set
from .harness import run_evals
from .report import build_report, diff_reports, load_report, render_text, save_report


def _executor(data_dir: str) -> DuckDBExecutor:
    executor = DuckDBExecutor()
    executor.load_csv_dir(data_dir)
    return executor


def cmd_verify(args: argparse.Namespace) -> int:
    cases = load_golden_set(args.goldens)
    executor = _executor(args.data)
    failures = 0
    for case in cases:
        try:
            _, rows = executor.execute(case.sql)
        except ExecutionError as exc:
            print(f"FAIL {case.id}: reference SQL error: {exc}")
            failures += 1
            continue
        if len(rows) != case.expected_rows:
            print(f"FAIL {case.id}: {len(rows)} rows, expected {case.expected_rows}")
            failures += 1
    print(f"verified {len(cases) - failures}/{len(cases)} golden cases")
    return 1 if failures else 0


def cmd_run(args: argparse.Namespace) -> int:
    cases = load_golden_set(args.goldens)
    executor = _executor(args.data)

    if args.candidates:
        mapping = yaml.safe_load(Path(args.candidates).read_text())
        if not isinstance(mapping, dict):
            print(f"error: {args.candidates} must be a {{case_id: sql}} mapping", file=sys.stderr)
            return 2
        generator = LookupGenerator({str(k): str(v) for k, v in mapping.items()})
    else:
        try:
            generator = ClaudeGenerator(model=args.model)
        except GenerationError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2

    result = run_evals(cases, generator, executor)
    report = build_report(result, generator_name=generator.name)
    print(render_text(report))

    if args.out:
        save_report(report, args.out)
        print(f"report written to {args.out}")

    if args.baseline:
        diff = diff_reports(load_report(args.baseline), report)
        print(f"vs baseline: accuracy {diff['accuracy_delta']:+.1%}")
        if diff["regressions"]:
            print(f"regressions: {', '.join(diff['regressions'])}")
        if diff["improvements"]:
            print(f"improvements: {', '.join(diff['improvements'])}")

    return 0 if report["overall"]["accuracy"] >= args.fail_under else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="t2s-evals", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_verify = sub.add_parser("verify", help="check every reference query against the dataset")
    p_verify.add_argument("goldens", help="path to the golden-set YAML")
    p_verify.add_argument("--data", default="data", help="directory of CSVs (default: data)")
    p_verify.set_defaults(func=cmd_verify)

    p_run = sub.add_parser("run", help="score candidate SQL against the golden set")
    p_run.add_argument("goldens", help="path to the golden-set YAML")
    p_run.add_argument("--data", default="data", help="directory of CSVs (default: data)")
    source = p_run.add_mutually_exclusive_group(required=True)
    source.add_argument("--candidates", help="YAML file mapping case_id to candidate SQL")
    source.add_argument("--claude", action="store_true", help="generate live via the Claude API")
    p_run.add_argument("--model", default="claude-sonnet-5", help="Claude model id")
    p_run.add_argument("--out", help="write the JSON report here")
    p_run.add_argument("--baseline", help="previous report JSON to diff against")
    p_run.add_argument("--fail-under", type=float, default=0.0, help="exit 1 below this accuracy")
    p_run.set_defaults(func=cmd_run)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (GoldenSetError, ExecutionError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
