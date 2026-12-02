"""Stage raw input and insert a normalized D3 batch into PostgreSQL."""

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

_START_RUN = text("INSERT INTO chude02_etl.etl_run_log (run_id) VALUES (:run_id)")
_FINISH_RUN = text("""
    UPDATE chude02_etl.etl_run_log
    SET status = 'SUCCESS', finished_at = clock_timestamp(),
        extracted_count = :extracted, valid_count = :valid,
        rejected_count = :rejected, inserted_count = :inserted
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
_INSERT_STUDENTS = text("""
    INSERT INTO chude02_etl.dim_student
        (student_id, full_name, dob, email, class_code, source_updated_at, run_id, source_row_no)
    VALUES
        (:student_id, :full_name, :dob, :email, :class_code, :source_updated_at, :run_id, :source_row_no)
""")
_INSERT_PAYMENTS = text("""
    INSERT INTO chude02_etl.fact_payment
        (payment_id, student_id, amount, paid_at, method, status, source_updated_at, run_id, source_row_no)
    VALUES
        (:payment_id, :student_id, :amount, :paid_at, :method, :status, :source_updated_at, :run_id, :source_row_no)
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
        if rows:
            self.connection.execute(_INSERT_STUDENTS, rows)
        return LoadMetrics(inserted=len(rows))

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
        if rows:
            self.connection.execute(_INSERT_PAYMENTS, rows)
        return LoadMetrics(inserted=len(rows))


def load_batch(
    engine: Engine,
    raw_students: pd.DataFrame,
    raw_payments: pd.DataFrame,
    valid_students: pd.DataFrame,
    valid_payments: pd.DataFrame,
    run_id: str | UUID | None = None,
) -> tuple[UUID, LoadMetrics, LoadMetrics]:
    """Stage inputs and load one insert-only batch, preserving a failed run's log."""
    batch_id = uuid4() if run_id is None else UUID(str(run_id))
    with engine.begin() as connection:
        connection.execute(_START_RUN, {"run_id": batch_id})

    try:
        with engine.begin() as connection:
            for statement, raw, valid in (
                (_STAGE_STUDENTS, raw_students, valid_students),
                (_STAGE_PAYMENTS, raw_payments, valid_payments),
            ):
                raw_records = _records(raw)
                staged_numbers = {row["source_row_no"] for row in raw_records}
                valid_numbers = set(valid["source_row_no"]) if len(valid) else set()
                if (
                    len(valid_numbers) != len(valid)
                    or not valid_numbers <= staged_numbers
                ):
                    raise ValueError(
                        "Each normalized row must refer to a distinct staged row"
                    )
                if len(raw_records) != len(valid):
                    raise ValueError(
                        "Insert-only skeleton cannot record rejected rows; "
                        "provide fully valid batches"
                    )
                if raw_records:
                    connection.execute(
                        statement,
                        [
                            {
                                "run_id": batch_id,
                                "source_row_no": row.pop("source_row_no"),
                                "raw_payload": json.dumps(
                                    row, default=str, ensure_ascii=False
                                ),
                            }
                            for row in raw_records
                        ],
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
                    "rejected": extracted - valid_count,
                    "inserted": students.inserted + payments.inserted,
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
