import json
from datetime import datetime
from pathlib import Path

import pandas as pd
import pytest

from etl import dq_report
from etl.dq_report import (
    build_dq_metrics,
    compare_reject_logs,
    run_dq_report,
    warning_counts,
    write_dq_report,
)
from etl.extract import extract_students
from etl.transform import SOURCE_TZ

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 2, 12, 0, tzinfo=SOURCE_TZ)


@pytest.fixture(scope="module")
def full_run():
    raw_students = extract_students(ROOT / "data" / "raw" / "students.csv")
    raw_payments = dq_report._generated_payments()
    return run_dq_report(raw_students, raw_payments, "run-1", NOW)


def test_full_run_metrics_match_blueprint(full_run):
    rejects, metrics = full_run
    assert metrics["total"] == {
        "extracted": 140,
        "valid": 105,
        "rejected": 35,
        "reject_ratio": 0.25,
    }
    assert metrics["quality_gate"] == {"threshold": 0.30, "passed": True}
    assert metrics["sources"]["students"]["warnings_by_rule"] == {"DQ_DOB_02": 12}
    assert sum(metrics["sources"]["students"]["rejected_by_rule"].values()) == 15
    assert sum(metrics["sources"]["payments"]["rejected_by_rule"].values()) == 20
    assert len(rejects) == 35
    assert set(rejects["severity"]) == {"ERROR"}


def test_write_dq_report_files(tmp_path, full_run):
    rejects, metrics = full_run
    csv_path, json_path = write_dq_report(tmp_path, rejects, metrics)
    assert csv_path.name == "02_transform_rejected.csv"
    assert len(pd.read_csv(csv_path)) == 35
    assert json.loads(json_path.read_text(encoding="utf-8")) == metrics


def test_metrics_reject_unbalanced_counts():
    raw = pd.DataFrame({"source_row_no": [1, 2]})
    empty = pd.DataFrame(columns=["rule_code", "dq_warnings"])
    with pytest.raises(ValueError, match="students"):
        build_dq_metrics("r", raw, raw.iloc[:1], empty, empty, empty, empty)


def test_warning_counts_splits_codes():
    frame = pd.DataFrame({"dq_warnings": ["", "DQ_DOB_02", "DQ_DOB_02;DQ_X_01"]})
    assert warning_counts(frame) == {"DQ_DOB_02": 2, "DQ_X_01": 1}


def test_compare_reject_logs_reports_differences():
    first = pd.DataFrame(
        {
            "run_id": ["a", "a"],
            "source_name": ["students", "payments"],
            "source_row_no": [1, 2],
            "rule_code": ["DQ_SID_01", "DQ_FK_01"],
        }
    )
    second = first.assign(run_id="b")
    assert compare_reject_logs(first, second)["same"]

    changed = second.copy()
    changed.loc[1, "rule_code"] = "DQ_DUP_01"
    result = compare_reject_logs(first, changed)
    assert not result["same"]
    assert result["only_first"] == [("payments", 2, "DQ_FK_01")]
    assert result["only_second"] == [("payments", 2, "DQ_DUP_01")]


def test_cli_offline_writes_reports(tmp_path, capsys):
    code = dq_report.main(
        [
            "--generated-payments",
            "--out",
            str(tmp_path),
            "--run-id",
            "run-cli",
            "--now",
            "2026-12-02T12:00:00",
        ]
    )
    assert code == 0
    assert "valid=105 rejected=35" in capsys.readouterr().out
    metrics = json.loads((tmp_path / "02_dq_metrics.json").read_text(encoding="utf-8"))
    assert metrics["run_id"] == "run-cli"
