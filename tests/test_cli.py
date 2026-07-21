# ABOUTME: End-to-end tests: invoke the installed t2s-evals CLI as a subprocess against
# ABOUTME: the shipped golden set and dataset, and assert on output, files, and exit codes.
import json
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).parent.parent


def run_cli(*args, cwd=ROOT):
    return subprocess.run(
        [sys.executable, "-m", "t2s_evals.cli", *args],
        capture_output=True,
        text=True,
        cwd=cwd,
    )


def test_verify_passes_on_shipped_golden_set():
    proc = run_cli("verify", "goldens/retail.yaml", "--data", "data")
    assert proc.returncode == 0, proc.stderr
    assert "verified 24/24" in proc.stdout


def test_run_with_candidates_produces_report(tmp_path):
    goldens = yaml.safe_load((ROOT / "goldens" / "retail.yaml").read_text())
    # Candidates: the reference SQL for every case except one deliberately wrong.
    candidates = {c["id"]: c["sql"] for c in goldens["cases"]}
    candidates["tx_customer_count"] = "SELECT COUNT(*) FROM customers WHERE state = 'CO'"
    candidates_file = tmp_path / "candidates.yaml"
    candidates_file.write_text(yaml.safe_dump(candidates))
    out = tmp_path / "report.json"

    proc = run_cli(
        "run", "goldens/retail.yaml", "--data", "data",
        "--candidates", str(candidates_file), "--out", str(out),
    )
    assert proc.returncode == 0, proc.stderr
    assert "23/24" in proc.stdout
    assert "tx_customer_count" in proc.stdout

    report = json.loads(out.read_text())
    assert report["overall"]["passed"] == 23
    assert report["generator"] == "lookup"


def test_fail_under_gates_exit_code(tmp_path):
    candidates_file = tmp_path / "candidates.yaml"
    candidates_file.write_text(yaml.safe_dump({"count_customers": "SELECT COUNT(*) FROM customers"}))
    proc = run_cli(
        "run", "goldens/retail.yaml", "--data", "data",
        "--candidates", str(candidates_file), "--fail-under", "0.5",
    )
    assert proc.returncode == 1


def test_baseline_diff_reports_regressions(tmp_path):
    goldens = yaml.safe_load((ROOT / "goldens" / "retail.yaml").read_text())
    good = {c["id"]: c["sql"] for c in goldens["cases"]}
    worse = dict(good)
    worse["count_orders"] = "SELECT COUNT(*) FROM order_items"

    good_file = tmp_path / "good.yaml"
    good_file.write_text(yaml.safe_dump(good))
    worse_file = tmp_path / "worse.yaml"
    worse_file.write_text(yaml.safe_dump(worse))
    baseline = tmp_path / "baseline.json"

    run_cli("run", "goldens/retail.yaml", "--data", "data",
            "--candidates", str(good_file), "--out", str(baseline))
    proc = run_cli("run", "goldens/retail.yaml", "--data", "data",
                   "--candidates", str(worse_file), "--baseline", str(baseline))
    assert "regressions: count_orders" in proc.stdout


def test_missing_goldens_file_is_a_clean_error():
    proc = run_cli("verify", "goldens/nope.yaml", "--data", "data")
    assert proc.returncode == 2
    assert "error:" in proc.stderr
