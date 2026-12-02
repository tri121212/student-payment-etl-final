import json
from contextlib import nullcontext
from datetime import date, datetime
from decimal import Decimal
from unittest.mock import Mock
from uuid import uuid4

import pandas as pd
import pytest

from etl.load import LoadMetrics, PostgresLoader, load_batch


def test_load_batch_stages_raw_and_inserts_students_before_payments():
    engine = Mock()
    run_log = Mock()
    batch = Mock()
    engine.begin.side_effect = [nullcontext(run_log), nullcontext(batch)]
    raw_students = pd.DataFrame([{"source_row_no": 1, "student_id": " sv-001 "}])
    raw_payments = pd.DataFrame([{"source_row_no": 1, "amount": Decimal("12000.50")}])
    students = pd.DataFrame(
        [
            {
                "source_row_no": 1,
                "student_id": "SV000001",
                "full_name": "Fixture",
                "dob": "2004-02-29",
            }
        ]
    )
    payments = pd.DataFrame(
        [
            {
                "source_row_no": 1,
                "payment_id": "PAY001",
                "student_id": "SV000001",
                "amount": Decimal("12000.50"),
                "paid_at": "2026-11-28T10:00:00+07:00",
                "method": "CASH",
                "status": "SUCCESS",
            }
        ]
    )

    run_id, student_metrics, payment_metrics = load_batch(
        engine, raw_students, raw_payments, students, payments
    )

    assert student_metrics == payment_metrics == LoadMetrics(inserted=1)
    assert run_log.execute.call_args.args[1] == {"run_id": run_id}
    stage_students, stage_payments, insert_students, insert_payments, finish = (
        call.args for call in batch.execute.call_args_list
    )
    assert "stg_students_raw" in str(stage_students[0])
    assert json.loads(stage_students[1][0]["raw_payload"]) == {"student_id": " sv-001 "}
    assert "stg_payments_raw" in str(stage_payments[0])
    assert json.loads(stage_payments[1][0]["raw_payload"]) == {"amount": "12000.50"}
    assert "dim_student" in str(insert_students[0])
    assert insert_students[1][0]["dob"] == date(2004, 2, 29)
    assert "fact_payment" in str(insert_payments[0])
    assert insert_payments[1][0]["amount"] == Decimal("12000.50")
    assert insert_payments[1][0]["paid_at"] == datetime.fromisoformat(
        "2026-11-28T10:00:00+07:00"
    )
    assert finish[1] == {
        "run_id": run_id,
        "extracted": 2,
        "valid": 2,
        "rejected": 0,
        "inserted": 2,
    }


def test_load_batch_rejects_missing_staging_provenance_and_logs_failure():
    engine = Mock()
    failed = Mock()
    engine.begin.side_effect = [
        nullcontext(Mock()),
        nullcontext(Mock()),
        nullcontext(failed),
    ]
    empty = pd.DataFrame()
    valid = pd.DataFrame([{"source_row_no": 5}])
    run_id = uuid4()

    with pytest.raises(ValueError, match="distinct staged row"):
        load_batch(engine, empty, empty, valid, empty, run_id)

    assert "FAILED" in str(failed.execute.call_args.args[0])
    assert failed.execute.call_args.args[1] == {
        "run_id": run_id,
        "reason": "ValueError",
    }


def test_load_payments_refuses_float_amount():
    connection = Mock()
    with pytest.raises(ValueError, match="finite Decimal"):
        PostgresLoader(connection).load_payments(
            pd.DataFrame([{"amount": 2.25}]), uuid4()
        )
    connection.execute.assert_not_called()


def test_load_batch_refuses_unlogged_rejections():
    engine = Mock()
    failed = Mock()
    engine.begin.side_effect = [
        nullcontext(Mock()),
        nullcontext(Mock()),
        nullcontext(failed),
    ]
    raw = pd.DataFrame([{"source_row_no": 1}])
    empty = pd.DataFrame()

    with pytest.raises(ValueError, match="cannot record rejected rows"):
        load_batch(engine, raw, empty, empty, empty)

    assert "FAILED" in str(failed.execute.call_args.args[0])
