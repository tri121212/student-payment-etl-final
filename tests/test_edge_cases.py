"""D6 edge cases: ambiguous dates, dedup after validation, determinism across runs."""

from datetime import datetime

import pandas as pd
import pytest

from etl.dq_report import compare_reject_logs
from etl.transform import SOURCE_TZ, transform_payments, transform_students

NOW = datetime(2026, 12, 2, 12, 0, tzinfo=SOURCE_TZ)


def _student(row_no, ma_sv="SV000001", **overrides):
    row = {
        "source_row_no": row_no,
        "ma_sv": ma_sv,
        "ho_ten": "Nguyễn Văn An",
        "ngay_sinh": "15/07/2004",
        "email": "an@example.edu.vn",
        "lop": "CNTT-01",
        "cap_nhat": "2026-11-20 08:30:00",
    }
    row.update(overrides)
    return row


def _payment(row_no, payment_id="PAY000001", **overrides):
    row = {
        "source_row_no": row_no,
        "payment_id": payment_id,
        "student_code": "SV000001",
        "amount": "1200000",
        "paid_at": "2026-11-20 10:30:00",
        "method": "CK",
        "status": "TT",
        "updated_at": "2026-11-20 10:35:00",
    }
    row.update(overrides)
    return row


def _codes(rejects):
    return dict(zip(rejects["source_row_no"], rejects["rule_code"], strict=True))


@pytest.mark.parametrize(
    ("raw", "dob", "warnings"),
    [
        ("05/06/2004", "2004-06-05", "DQ_DOB_02"),
        ("13/06/2004", "2004-06-13", ""),
        ("05/05/2004", "2004-05-05", ""),
        ("2004-06-05", "2004-06-05", ""),
    ],
)
def test_ambiguous_dob_is_kept_with_warning_only(raw, dob, warnings):
    valid, rejects = transform_students(
        pd.DataFrame([_student(1, ngay_sinh=raw)]), "run-1"
    )
    assert rejects.empty
    assert valid.loc[0, "dob"] == dob
    assert valid.loc[0, "dq_warnings"] == warnings


def test_students_same_timestamp_conflict_quarantines_every_version():
    raw = pd.DataFrame(
        [
            _student(1, email="a@example.edu.vn"),
            _student(2, email="b@example.edu.vn"),
            _student(3, ma_sv="SV000002"),
        ]
    )
    valid, rejects = transform_students(raw, "run-1")
    assert list(valid["student_id"]) == ["SV000002"]
    assert _codes(rejects) == {1: "DQ_DUP_03", 2: "DQ_DUP_03"}


def test_payment_of_quarantined_student_becomes_orphan():
    students, _ = transform_students(
        pd.DataFrame([_student(1, lop="CNTT-01"), _student(2, lop="CNTT-02")]),
        "run-1",
    )
    payments, rejects = transform_payments(
        pd.DataFrame([_payment(1)]), set(students["student_id"]), "run-1", now=NOW
    )
    assert payments.empty
    assert _codes(rejects) == {1: "DQ_FK_01"}


def test_payments_same_timestamp_conflict_quarantines_every_version():
    raw = pd.DataFrame([_payment(1, status="TT"), _payment(2, status="CHO")])
    valid, rejects = transform_payments(raw, {"SV000001"}, "run-1", now=NOW)
    assert valid.empty
    assert _codes(rejects) == {1: "DQ_DUP_03", 2: "DQ_DUP_03"}


def test_rows_equal_after_normalization_are_exact_duplicates():
    raw = pd.DataFrame(
        [
            _student(1),
            _student(2, ma_sv=" sv-001 ", email=" AN@Example.EDU.VN ", lop="cntt1"),
        ]
    )
    valid, rejects = transform_students(raw, "run-1")
    assert list(valid["source_row_no"]) == [1]
    assert _codes(rejects) == {2: "DQ_DUP_01"}


def test_invalid_newer_version_does_not_replace_valid_row():
    raw = pd.DataFrame(
        [_student(1), _student(2, email="sai@", cap_nhat="2026-11-25 08:30:00")]
    )
    valid, rejects = transform_students(raw, "run-1")
    assert valid.loc[0, "email"] == "an@example.edu.vn"
    assert _codes(rejects) == {2: "DQ_EMAIL_01"}


def test_three_versions_newest_wins_and_both_older_lose():
    raw = pd.DataFrame(
        [
            _student(1, lop="CNTT-01", cap_nhat="2026-11-20 08:30:00"),
            _student(2, lop="CNTT-02", cap_nhat="2026-11-22 08:30:00"),
            _student(3, lop="CNTT-03", cap_nhat="2026-11-21 08:30:00"),
        ]
    )
    valid, rejects = transform_students(raw, "run-1")
    assert valid.loc[0, "class_code"] == "CNTT-02"
    assert _codes(rejects) == {1: "DQ_DUP_02", 3: "DQ_DUP_02"}


def test_two_runs_on_same_input_give_same_outcome():
    raw = pd.DataFrame(
        [
            _student(1),
            _student(2),
            _student(3, ma_sv="SVABC"),
            _student(4, ma_sv="SV000002", ngay_sinh="05/06/2004"),
        ]
    )
    first_valid, first_rejects = transform_students(raw, "run-1")
    second_valid, second_rejects = transform_students(
        raw.sample(frac=1, random_state=7), "run-2"
    )
    pd.testing.assert_frame_equal(
        first_valid.drop(columns="run_id"), second_valid.drop(columns="run_id")
    )
    comparison = compare_reject_logs(first_rejects, second_rejects)
    assert comparison["same"]
    assert comparison["common"] == 2
