"""DQ report: export rejects + metrics for a run, compare reject logs between runs."""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import uuid
from datetime import datetime
from pathlib import Path

import pandas as pd

from etl.extract import (
    DEFAULT_STUDENTS_CSV,
    PROJECT_ROOT,
    build_mysql_engine,
    extract_payments,
    extract_students,
)
from etl.transform import SOURCE_TZ, transform_payments, transform_students
from etl.validate import check_quality_gate, rule_counts, write_reject_csv

REJECTS_FILE = "02_transform_rejected.csv"
METRICS_FILE = "02_dq_metrics.json"
_LOG_KEY = ["source_name", "source_row_no", "rule_code"]


def warning_counts(valid_df: pd.DataFrame) -> dict[str, int]:
    """Count WARNING codes kept in the dq_warnings column (codes joined by ';')."""
    counts: dict[str, int] = {}
    for value in valid_df.get("dq_warnings", pd.Series(dtype=str)):
        for code in filter(None, str(value).split(";")):
            counts[code] = counts.get(code, 0) + 1
    return dict(sorted(counts.items()))


def _source_metrics(raw_df, valid_df, reject_df) -> dict:
    return {
        "extracted": len(raw_df),
        "valid": len(valid_df),
        "rejected": len(reject_df),
        "rejected_by_rule": rule_counts(reject_df),
        "warnings_by_rule": warning_counts(valid_df),
    }


def build_dq_metrics(
    run_id: str,
    raw_students: pd.DataFrame,
    students: pd.DataFrame,
    student_rejects: pd.DataFrame,
    raw_payments: pd.DataFrame,
    payments: pd.DataFrame,
    payment_rejects: pd.DataFrame,
    threshold: float = 0.30,
) -> dict:
    """DQ metrics of one run; every raw row must be either valid or rejected."""
    sources = {
        "students": _source_metrics(raw_students, students, student_rejects),
        "payments": _source_metrics(raw_payments, payments, payment_rejects),
    }
    for name, metrics in sources.items():
        if metrics["extracted"] != metrics["valid"] + metrics["rejected"]:
            raise ValueError(f"{name}: extracted != valid + rejected")
    extracted = sum(m["extracted"] for m in sources.values())
    rejected = sum(m["rejected"] for m in sources.values())
    gate = check_quality_gate(extracted, rejected, threshold)
    return {
        "run_id": run_id,
        "sources": sources,
        "total": {
            "extracted": extracted,
            "valid": extracted - rejected,
            "rejected": rejected,
            "reject_ratio": round(gate.reject_ratio, 4),
        },
        "quality_gate": {"threshold": threshold, "passed": gate.passed},
    }


def compare_reject_logs(first: pd.DataFrame, second: pd.DataFrame) -> dict:
    """Compare two runs' reject logs by (source_name, source_row_no, rule_code).

    run_id is ignored, so identical input must give `same == True`.
    """

    def keys(frame: pd.DataFrame) -> set[tuple]:
        if frame.empty:
            return set()
        rows = frame[_LOG_KEY].itertuples(index=False, name=None)
        return {(str(s), int(n), str(c)) for s, n, c in rows}

    a, b = keys(first), keys(second)
    return {
        "first": len(first),
        "second": len(second),
        "common": len(a & b),
        "only_first": sorted(a - b),
        "only_second": sorted(b - a),
        "same": a == b and len(first) == len(a) and len(second) == len(b),
    }


def write_dq_report(
    out_dir: str | Path, reject_df: pd.DataFrame, metrics: dict
) -> tuple[Path, Path]:
    """Write reports/02_transform_rejected.csv and reports/02_dq_metrics.json."""
    target = Path(out_dir)
    csv_path = write_reject_csv(reject_df, target / REJECTS_FILE)
    json_path = target / METRICS_FILE
    json_path.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return csv_path, json_path


def _generated_payments() -> pd.DataFrame:
    path = PROJECT_ROOT / "scripts" / "generate_data.py"
    spec = importlib.util.spec_from_file_location("generate_data", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return pd.DataFrame(module.build_payments())


def run_dq_report(
    raw_students: pd.DataFrame,
    raw_payments: pd.DataFrame,
    run_id: str,
    now: datetime | None = None,
) -> tuple[pd.DataFrame, dict]:
    """Transform both sources and return (all rejects, metrics)."""
    students, student_rejects = transform_students(raw_students, run_id)
    payments, payment_rejects = transform_payments(
        raw_payments, set(students["student_id"]), run_id, now=now
    )
    metrics = build_dq_metrics(
        run_id,
        raw_students,
        students,
        student_rejects,
        raw_payments,
        payments,
        payment_rejects,
    )
    frames = [f for f in (student_rejects, payment_rejects) if not f.empty]
    rejects = pd.concat(frames, ignore_index=True) if frames else student_rejects.copy()
    return rejects, metrics


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Xuất reject + DQ metrics (D5).")
    parser.add_argument("--students-csv", type=Path, default=DEFAULT_STUDENTS_CSV)
    parser.add_argument(
        "--generated-payments",
        action="store_true",
        help="Lấy payments từ scripts/generate_data.py thay vì MySQL (chạy offline).",
    )
    parser.add_argument("--out", type=Path, default=PROJECT_ROOT / "reports")
    parser.add_argument("--run-id", default=None)
    parser.add_argument(
        "--now",
        type=datetime.fromisoformat,
        default=None,
        help="Mốc kiểm paid_at tương lai, ISO; không có múi giờ thì hiểu là +07:00.",
    )
    args = parser.parse_args(argv)

    now = args.now
    if now is not None and now.tzinfo is None:
        now = now.replace(tzinfo=SOURCE_TZ)
    raw_students = extract_students(args.students_csv)
    raw_payments = (
        _generated_payments()
        if args.generated_payments
        else extract_payments(build_mysql_engine())
    )
    run_id = args.run_id or str(uuid.uuid4())
    rejects, metrics = run_dq_report(raw_students, raw_payments, run_id, now)
    csv_path, json_path = write_dq_report(args.out, rejects, metrics)

    total = metrics["total"]
    print(
        f"extracted={total['extracted']} valid={total['valid']} "
        f"rejected={total['rejected']} ratio={total['reject_ratio']:.2%} "
        f"gate={'PASS' if metrics['quality_gate']['passed'] else 'FAIL'}"
    )
    print(f"rejects -> {csv_path}\nmetrics -> {json_path}")
    return 0 if metrics["quality_gate"]["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
