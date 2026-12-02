"""Blueprint check: generated sources must give 140 -> 105 valid / 35 reject."""

import importlib.util
import inspect
from contextlib import nullcontext
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock

import pandas as pd
import pytest

from etl.extract import extract_students
from etl.load import load_batch
from etl.transform import SOURCE_TZ, transform_payments, transform_students
from etl.validate import check_quality_gate, rule_counts

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 2, 12, 0, tzinfo=SOURCE_TZ)


def _generated_payments() -> pd.DataFrame:
    spec = importlib.util.spec_from_file_location(
        "generate_data", ROOT / "scripts" / "generate_data.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return pd.DataFrame(module.build_payments())


@pytest.fixture(scope="module")
def batch():
    raw_students = extract_students(ROOT / "data" / "raw" / "students.csv")
    raw_payments = _generated_payments()
    students, student_rejects = transform_students(raw_students, "run-1")
    payments, payment_rejects = transform_payments(
        raw_payments, set(students["student_id"]), "run-1", now=NOW
    )
    return (
        raw_students,
        raw_payments,
        students,
        student_rejects,
        payments,
        payment_rejects,
    )


def test_blueprint_counts(batch):
    _, _, students, student_rejects, payments, payment_rejects = batch
    assert (len(students), len(student_rejects)) == (45, 15)
    assert (len(payments), len(payment_rejects)) == (60, 20)
    assert check_quality_gate(140, 35).passed


def test_blueprint_reject_reasons(batch):
    _, _, _, student_rejects, _, payment_rejects = batch
    assert rule_counts(student_rejects) == {
        "DQ_DOB_01": 2,
        "DQ_DUP_01": 5,
        "DQ_DUP_02": 3,
        "DQ_EMAIL_01": 1,
        "DQ_NAME_01": 1,
        "DQ_SID_01": 3,
    }
    assert rule_counts(payment_rejects) == {
        "DQ_AMOUNT_02": 3,
        "DQ_DUP_01": 6,
        "DQ_FK_01": 4,
        "DQ_PAIDAT_01": 2,
        "DQ_PAIDAT_02": 2,
        "DQ_PAYID_01": 1,
        "DQ_STATUS_01": 2,
    }


def test_blueprint_keys_are_unique_and_valid(batch):
    _, _, students, _, payments, _ = batch
    assert students["student_id"].is_unique
    assert students["student_id"].str.fullmatch(r"SV\d{6}").all()
    assert payments["payment_id"].is_unique
    assert payments["student_id"].isin(set(students["student_id"])).all()


def test_blueprint_conflicts_resolve_to_newest(batch):
    _, _, students, _, _, _ = batch
    names = students.set_index("student_id")["full_name"]
    assert names["SV000006"].endswith("(conflict)")
    assert not names["SV000007"].endswith("(conflict)")
    assert names["SV000008"].endswith("(conflict)")


@pytest.mark.skipif(
    "rejected_students" not in inspect.signature(load_batch).parameters,
    reason="load_batch chưa nhận reject (chờ feat/d4-postgresql-upsert)",
)
def test_transform_output_is_accepted_by_load_batch(batch):
    raw_students, raw_payments, students, student_rejects, payments, payment_rejects = (
        batch
    )
    engine = Mock()
    work = Mock()
    work.execute.return_value.rowcount = 1
    engine.begin.side_effect = [nullcontext(Mock()), nullcontext(work)]

    _, student_metrics, payment_metrics = load_batch(
        engine,
        raw_students,
        raw_payments,
        students,
        payments,
        rejected_students=student_rejects,
        rejected_payments=payment_rejects,
    )

    assert student_metrics.inserted == 45
    assert payment_metrics.inserted == 60
