"""Run extraction, quality checks and optionally load the PostgreSQL target."""

from __future__ import annotations

import argparse
import json
import sys
from uuid import uuid4

from etl.dq_report import build_dq_metrics
from etl.extract import DEFAULT_STUDENTS_CSV, build_mysql_engine, extract_all
from etl.pipeline import load_prepared_batch
from etl.transform import transform_payments, transform_students


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Student payment ETL")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="Extract, validate and optionally load")
    mode = run.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="Do not write to target")
    mode.add_argument("--full", action="store_true", help="Load the PostgreSQL target")
    run.add_argument("--students-csv", default=str(DEFAULT_STUDENTS_CSV))
    args = parser.parse_args(argv)
    run_id = uuid4()
    engine = None
    try:
        engine = build_mysql_engine()
        raw_students, raw_payments = extract_all(args.students_csv, engine)
        students, student_rejects = transform_students(raw_students, str(run_id))
        payments, payment_rejects = transform_payments(
            raw_payments, set(students["student_id"]), str(run_id)
        )
        metrics = build_dq_metrics(
            str(run_id),
            raw_students,
            students,
            student_rejects,
            raw_payments,
            payments,
            payment_rejects,
        )
        metrics["mode"] = "dry-run" if args.dry_run else "full"
        if not metrics["quality_gate"]["passed"]:
            metrics["status"] = "QUALITY_GATE_FAILED"
            print(json.dumps(metrics, ensure_ascii=False))
            return 2
        if args.dry_run:
            metrics["status"] = "VALIDATED"
        else:
            _, student_load, payment_load = load_prepared_batch(
                raw_students,
                raw_payments,
                students,
                payments,
                rejected_students=student_rejects,
                rejected_payments=payment_rejects,
                run_id=run_id,
            )
            metrics["status"] = "SUCCESS"
            metrics["load"] = {
                field: getattr(student_load, field) + getattr(payment_load, field)
                for field in ("inserted", "updated", "unchanged")
            }
        print(json.dumps(metrics, ensure_ascii=False))
        return 0
    except Exception as exc:  # noqa: BLE001 - do not expose connection secrets
        print(
            json.dumps(
                {
                    "run_id": str(run_id),
                    "status": "FAILED",
                    "error": type(exc).__name__,
                    "message": "ETL failed; check input data and database configuration.",
                }
            ),
            file=sys.stderr,
        )
        return 1
    finally:
        if engine is not None:
            engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
