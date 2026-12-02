"""Stage raw input and apply a normalized ETL batch to PostgreSQL."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.exc import DBAPIError, SQLAlchemyError
from sqlalchemy.sql.elements import TextClause

_START_RUN = text("INSERT INTO chude02_etl.etl_run_log (run_id) VALUES (:run_id)")
_FINISH_RUN = text("""
    UPDATE chude02_etl.etl_run_log
    SET status = 'SUCCESS', finished_at = clock_timestamp(),
        extracted_count = :extracted, valid_count = :valid,
        rejected_count = :rejected, inserted_count = :inserted,
        updated_count = :updated, unchanged_count = :unchanged
    WHERE run_id = :run_id
""")
_FAIL_RUN = text("""
    UPDATE chude02_etl.etl_run_log
    SET status = 'FAILED', finished_at = clock_timestamp(), error_message = :reason
    WHERE run_id = :run_id AND status = 'RUNNING'
""")
_STAGE_STUDENTS = text("""
    INSERT INTO chude02_etl.stg_students_raw (run_id, source_row_no, raw_payload)
    VALUES (:run_id, :source_row_no, CAST(:raw_payload AS jsonb))
""")
_STAGE_PAYMENTS = text("""
    INSERT INTO chude02_etl.stg_payments_raw (run_id, source_row_no, raw_payload)
    VALUES (:run_id, :source_row_no, CAST(:raw_payload AS jsonb))
""")
_INSERT_REJECTS = text("""
    INSERT INTO chude02_etl.etl_reject_log
        (run_id, source_name, source_row_no, rule_code, severity, error_message, raw_payload)
    VALUES
        (:run_id, :source_name, :source_row_no, :rule_code, :severity, :error_message,
         CAST(:raw_payload AS jsonb))
""")
_INSERT_STUDENTS = text("""
    INSERT INTO chude02_etl.dim_student
        (student_id, full_name, dob, email, class_code, source_updated_at, run_id, source_row_no)
    VALUES
        (:student_id, :full_name, :dob, :email, :class_code, :source_updated_at, :run_id, :source_row_no)
    ON CONFLICT (student_id) DO NOTHING
""")
_INSERT_PAYMENTS = text("""
    INSERT INTO chude02_etl.fact_payment
        (payment_id, student_id, amount, paid_at, method, status, source_updated_at, run_id, source_row_no)
    VALUES
        (:payment_id, :student_id, :amount, :paid_at, :method, :status, :source_updated_at, :run_id, :source_row_no)
    ON CONFLICT (payment_id) DO NOTHING
""")
_UPDATE_STUDENTS = text("""
    WITH previous AS (
        SELECT student_id,
               ROW(full_name, dob, email, class_code)
                   IS DISTINCT FROM ROW(:full_name, :dob, :email, :class_code) AS changed
        FROM chude02_etl.dim_student
        WHERE student_id = :student_id
        FOR UPDATE
    )
    UPDATE chude02_etl.dim_student AS target
    SET full_name = :full_name, dob = :dob, email = :email, class_code = :class_code,
        source_updated_at = :source_updated_at,
        run_id = CASE WHEN previous.changed THEN :run_id ELSE target.run_id END,
        source_row_no = CASE WHEN previous.changed THEN :source_row_no ELSE target.source_row_no END,
        loaded_at = CASE WHEN previous.changed THEN clock_timestamp() ELSE target.loaded_at END
    FROM previous
    WHERE target.student_id = previous.student_id
      AND CAST(:source_updated_at AS timestamptz) IS NOT NULL
      AND (target.source_updated_at IS NULL OR target.source_updated_at < :source_updated_at)
    RETURNING previous.changed
""")
_UPDATE_PAYMENTS = text("""
    WITH previous AS (
        SELECT payment_id, status IS DISTINCT FROM :status AS changed
        FROM chude02_etl.fact_payment
        WHERE payment_id = :payment_id
        FOR UPDATE
    )
    UPDATE chude02_etl.fact_payment AS target
    SET status = :status, source_updated_at = :source_updated_at,
        run_id = CASE WHEN previous.changed THEN :run_id ELSE target.run_id END,
        source_row_no = CASE WHEN previous.changed THEN :source_row_no ELSE target.source_row_no END,
        loaded_at = CASE WHEN previous.changed THEN clock_timestamp() ELSE target.loaded_at END
    FROM previous
    WHERE target.payment_id = previous.payment_id
      AND CAST(:source_updated_at AS timestamptz) IS NOT NULL
      AND (target.source_updated_at IS NULL OR target.source_updated_at < :source_updated_at)
    RETURNING previous.changed
""")


@dataclass(frozen=True)
class LoadMetrics:
    inserted: int
    updated: int = 0
    unchanged: int = 0


def _timestamp(value: str | datetime | None) -> datetime | None:
    if pd.isna(value):
        return None
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Load requires an explicit time zone for timestamps")
    return value


def _dob(value: str | date | None) -> date | None:
    if pd.isna(value):
        return None
    if isinstance(value, str):
        return date.fromisoformat(value)
    if isinstance(value, datetime):
        return value.date()
    return value


def _records(frame: pd.DataFrame) -> list[dict]:
    return [
        {column: None if pd.isna(value) else value for column, value in row.items()}
        for row in frame.to_dict(orient="records")
    ]


def _apply_upserts(
    connection: Connection,
    rows: list[dict],
    key: str,
    insert: TextClause,
    update: TextClause,
) -> LoadMetrics:
    if len({row[key] for row in rows}) != len(rows):
        raise ValueError(f"Load requires deduplicated {key} values")

    inserted = updated = 0
    for row in sorted(rows, key=lambda values: values[key]):
        if connection.execute(insert, row).rowcount == 1:
            inserted += 1
        elif connection.execute(update, row).scalar_one_or_none() is True:
            updated += 1
    return LoadMetrics(inserted, updated, len(rows) - inserted - updated)


def _stage_source(
    connection: Connection,
    statement: TextClause,
    source: str,
    raw: pd.DataFrame,
    valid: pd.DataFrame,
    rejected: pd.DataFrame | None,
    run_id: UUID,
) -> int:
    raw_records = _records(raw)
    payloads = {}
    for row in raw_records:
        number = row.pop("source_row_no")
        payloads[number] = json.dumps(row, default=str, ensure_ascii=False)
    rejected_rows = [] if rejected is None else _records(rejected)
    valid_numbers = set(valid["source_row_no"]) if len(valid) else set()
    rejected_numbers = {row["source_row_no"] for row in rejected_rows}
    if (
        len(payloads) != len(raw_records)
        or len(valid_numbers) != len(valid)
        or len(rejected_numbers) != len(rejected_rows)
        or valid_numbers & rejected_numbers
        or (valid_numbers | rejected_numbers) != payloads.keys()
    ):
        raise ValueError(
            f"{source}: each staged row must have exactly one valid or rejected outcome"
        )

    if payloads:
        connection.execute(
            statement,
            [
                {"run_id": run_id, "source_row_no": number, "raw_payload": payload}
                for number, payload in payloads.items()
            ],
        )
    if rejected_rows:
        connection.execute(
            _INSERT_REJECTS,
            [
                {
                    "run_id": run_id,
                    "source_name": source,
                    "source_row_no": row["source_row_no"],
                    "rule_code": row["rule_code"],
                    "severity": row["severity"],
                    "error_message": row.get("error_message") or row["rule_code"],
                    "raw_payload": payloads[row["source_row_no"]],
                }
                for row in rejected_rows
            ],
        )
    return len(rejected_rows)


class PostgresLoader:
    """Write normalized rows using a transaction managed by the caller."""

    def __init__(self, connection: Connection) -> None:
        self.connection = connection

    def load_students(self, valid_df: pd.DataFrame, run_id: str | UUID) -> LoadMetrics:
        rows = [
            {
                "student_id": row["student_id"],
                "full_name": row["full_name"],
                "dob": _dob(row.get("dob")),
                "email": row.get("email"),
                "class_code": row.get("class_code"),
                "source_updated_at": _timestamp(row.get("source_updated_at")),
                "run_id": run_id,
                "source_row_no": row["source_row_no"],
            }
            for row in _records(valid_df)
        ]
        return _apply_upserts(
            self.connection, rows, "student_id", _INSERT_STUDENTS, _UPDATE_STUDENTS
        )

    def load_payments(self, valid_df: pd.DataFrame, run_id: str | UUID) -> LoadMetrics:
        rows = []
        for row in _records(valid_df):
            amount = row["amount"]
            if not isinstance(amount, Decimal) or not amount.is_finite():
                raise ValueError("Load requires a finite Decimal payment amount")
            rows.append(
                {
                    "payment_id": row["payment_id"],
                    "student_id": row["student_id"],
                    "amount": amount,
                    "paid_at": _timestamp(row["paid_at"]),
                    "method": row["method"],
                    "status": row["status"],
                    "source_updated_at": _timestamp(row.get("source_updated_at")),
                    "run_id": run_id,
                    "source_row_no": row["source_row_no"],
                }
            )
        return _apply_upserts(
            self.connection, rows, "payment_id", _INSERT_PAYMENTS, _UPDATE_PAYMENTS
        )


def load_batch(
    engine: Engine,
    raw_students: pd.DataFrame,
    raw_payments: pd.DataFrame,
    valid_students: pd.DataFrame,
    valid_payments: pd.DataFrame,
    run_id: str | UUID | None = None,
    *,
    rejected_students: pd.DataFrame | None = None,
    rejected_payments: pd.DataFrame | None = None,
) -> tuple[UUID, LoadMetrics, LoadMetrics]:
    """Stage inputs and apply a batch atomically, preserving a failed run's log."""
    batch_id = uuid4() if run_id is None else UUID(str(run_id))
    with engine.begin() as connection:
        connection.execute(_START_RUN, {"run_id": batch_id})

    try:
        with engine.begin() as connection:
            rejected = _stage_source(
                connection,
                _STAGE_STUDENTS,
                "students",
                raw_students,
                valid_students,
                rejected_students,
                batch_id,
            )
            rejected += _stage_source(
                connection,
                _STAGE_PAYMENTS,
                "payments",
                raw_payments,
                valid_payments,
                rejected_payments,
                batch_id,
            )
            loader = PostgresLoader(connection)
            students = loader.load_students(valid_students, batch_id)
            payments = loader.load_payments(valid_payments, batch_id)
            extracted = len(raw_students) + len(raw_payments)
            valid_count = len(valid_students) + len(valid_payments)
            connection.execute(
                _FINISH_RUN,
                {
                    "run_id": batch_id,
                    "extracted": extracted,
                    "valid": valid_count,
                    "rejected": rejected,
                    "inserted": students.inserted + payments.inserted,
                    "updated": students.updated + payments.updated,
                    "unchanged": students.unchanged + payments.unchanged,
                },
            )
    except Exception as error:
        # Database error text may include source values. Persist only the error type.
        reason = type(error.orig if isinstance(error, DBAPIError) else error).__name__
        try:
            with engine.begin() as connection:
                connection.execute(_FAIL_RUN, {"run_id": batch_id, "reason": reason})
        except SQLAlchemyError as log_error:
            error.add_note(
                f"Could not record FAILED status ({type(log_error).__name__})"
            )
        raise
    return batch_id, students, payments
