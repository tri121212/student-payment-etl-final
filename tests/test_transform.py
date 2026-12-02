from datetime import datetime
from decimal import Decimal

import pandas as pd
import pytest

from etl.transform import (
    SOURCE_TZ,
    normalize_amount,
    normalize_class_code,
    normalize_dob,
    normalize_email,
    normalize_method,
    normalize_name,
    normalize_paid_at,
    normalize_payment_id,
    normalize_status,
    normalize_student_id,
    normalize_updated_at,
    transform_payments,
    transform_students,
)
from etl.validate import RuleViolation

NOW = datetime(2026, 12, 2, 12, 0, tzinfo=SOURCE_TZ)


def _code(func, *args):
    with pytest.raises(RuleViolation) as info:
        func(*args)
    return info.value.rule_code


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (" sv-001 ", "SV000001"),
        ("SV001", "SV000001"),
        ("SV_002", "SV000002"),
        ("003", "SV000003"),
        ("sv000045", "SV000045"),
        ("SV900001", "SV900001"),
    ],
)
def test_normalize_student_id(raw, expected):
    assert normalize_student_id(raw) == expected


@pytest.mark.parametrize("raw", ["SV_12A", "12/001", "SVABC", "", None, "SV1234567"])
def test_normalize_student_id_rejects(raw):
    assert _code(normalize_student_id, raw) == "DQ_SID_01"


def test_normalize_name_collapses_spaces_and_keeps_case():
    assert normalize_name("  Nguyễn  Văn   An ") == "Nguyễn Văn An"
    assert _code(normalize_name, "   ") == "DQ_NAME_01"


@pytest.mark.parametrize(
    ("raw", "iso", "warnings"),
    [
        ("29/02/2004", "2004-02-29", []),
        ("2004-09-02", "2004-09-02", []),
        ("15-07-2004", "2004-07-15", []),
        ("05/06/2004", "2004-06-05", ["DQ_DOB_02"]),
        ("06/06/2004", "2004-06-06", []),
    ],
)
def test_normalize_dob(raw, iso, warnings):
    assert normalize_dob(raw) == (iso, warnings)


@pytest.mark.parametrize(
    "raw", ["31/02/2004", "2004-13-01", "29/02/2003", "", "02.03.2004"]
)
def test_normalize_dob_rejects(raw):
    assert _code(normalize_dob, raw) == "DQ_DOB_01"


def test_normalize_email():
    assert normalize_email(" Student005@Example.EDU.VN ") == "student005@example.edu.vn"
    assert _code(normalize_email, "dung@") == "DQ_EMAIL_01"
    assert _code(normalize_email, "") == "DQ_EMAIL_01"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("CNTT-01", "CNTT-01"),
        ("cntt1", "CNTT-01"),
        ("CNTT 2", "CNTT-02"),
        ("kt_01", "KT-01"),
    ],
)
def test_normalize_class_code(raw, expected):
    assert normalize_class_code(raw) == expected


def test_normalize_class_code_rejects_missing():
    assert _code(normalize_class_code, "") == "DQ_CLASS_01"


def test_timestamps_are_local_time_with_offset():
    value = normalize_updated_at("2026-11-20 08:30:00")
    assert value == datetime(2026, 11, 20, 8, 30, tzinfo=SOURCE_TZ)
    assert value.utcoffset().total_seconds() == 7 * 3600
    assert normalize_updated_at(pd.Timestamp("2026-11-20 08:30:00")) == value
    assert _code(normalize_updated_at, "") == "DQ_UPDATED_01"


def test_normalize_paid_at():
    assert normalize_paid_at("31/01/2026 10:00:00", NOW).day == 31
    assert _code(normalize_paid_at, "2026-13-01 10:00:00", NOW) == "DQ_PAIDAT_01"
    assert _code(normalize_paid_at, "31/02/2026 10:00:00", NOW) == "DQ_PAIDAT_01"
    assert _code(normalize_paid_at, "2030-01-01 10:00:00", NOW) == "DQ_PAIDAT_02"


def test_normalize_amount_uses_decimal():
    assert normalize_amount(Decimal(1200000)) == Decimal("1200000.00")
    assert normalize_amount("12000.5") == Decimal("12000.50")
    assert isinstance(normalize_amount(1200000), Decimal)
    assert _code(normalize_amount, "abc") == "DQ_AMOUNT_01"
    assert _code(normalize_amount, "NaN") == "DQ_AMOUNT_01"
    assert _code(normalize_amount, "1.005") == "DQ_AMOUNT_01"
    assert _code(normalize_amount, "0") == "DQ_AMOUNT_02"
    assert _code(normalize_amount, Decimal(-50000)) == "DQ_AMOUNT_02"


def test_payment_id_method_status():
    assert normalize_payment_id(" pay000001 ") == "PAY000001"
    assert _code(normalize_payment_id, None) == "DQ_PAYID_01"
    assert [normalize_method(v) for v in ("CK", "tm", "MOMO")] == [
        "BANK_TRANSFER",
        "CASH",
        "EWALLET",
    ]
    assert _code(normalize_method, "VISA") == "DQ_METHOD_01"
    assert [normalize_status(v) for v in ("TT", "CHO", "HUY")] == [
        "SUCCESS",
        "PENDING",
        "CANCELLED",
    ]
    assert _code(normalize_status, "UNKNOWN") == "DQ_STATUS_01"
    assert _code(normalize_status, "DONE") == "DQ_STATUS_01"


def _students(*rows):
    columns = ["ma_sv", "ho_ten", "ngay_sinh", "email", "lop", "cap_nhat"]
    frame = pd.DataFrame(rows, columns=columns)
    frame.insert(0, "source_row_no", range(1, len(frame) + 1))
    return frame


def test_transform_students_first_failing_rule_is_primary():
    raw = _students(
        ["SV_12A", "", "31/02/2004", "x@", "", ""],
        [
            " sv-001 ",
            "Nguyễn  Văn  An",
            "29/02/2004",
            "AN@EXAMPLE.COM ",
            "cntt1",
            "2026-11-20 08:30:00",
        ],
    )
    valid, rejects = transform_students(raw, "run-1")

    assert rejects["rule_code"].tolist() == ["DQ_SID_01"]
    row = valid.iloc[0]
    assert row["student_id"] == "SV000001"
    assert row["full_name"] == "Nguyễn Văn An"
    assert row["dob"] == "2004-02-29"
    assert row["email"] == "an@example.com"
    assert row["class_code"] == "CNTT-01"
    assert row["run_id"] == "run-1"


def test_transform_students_every_row_has_one_outcome():
    raw = _students(
        ["SV001", "A", "2004-01-01", "a@x.vn", "KT-01", "2026-11-20 08:00:00"],
        ["SV001", "A", "2004-01-01", "a@x.vn", "KT-01", "2026-11-20 08:00:00"],
        ["SVABC", "B", "2004-01-01", "b@x.vn", "KT-01", "2026-11-20 08:00:00"],
    )
    valid, rejects = transform_students(raw, "run-1")
    numbers = set(valid["source_row_no"]) | set(rejects["source_row_no"])
    assert numbers == {1, 2, 3}
    assert not set(valid["source_row_no"]) & set(rejects["source_row_no"])
    assert rejects.set_index("source_row_no")["rule_code"].to_dict() == {
        2: "DQ_DUP_01",
        3: "DQ_SID_01",
    }


def test_transform_payments_rejects_orphans_and_keeps_decimal():
    raw = pd.DataFrame(
        [
            [
                1,
                "PAY1",
                "SV000001",
                Decimal("100.00"),
                "2026-11-20 10:00:00",
                "CK",
                "TT",
                "2026-11-20 10:05:00",
            ],
            [
                2,
                "PAY2",
                "SV999901",
                Decimal("100.00"),
                "2026-11-20 10:00:00",
                "CK",
                "TT",
                "2026-11-20 10:05:00",
            ],
        ],
        columns=[
            "source_row_no",
            "payment_id",
            "student_code",
            "amount",
            "paid_at",
            "method",
            "status",
            "updated_at",
        ],
    )
    valid, rejects = transform_payments(raw, {"SV000001"}, "run-1", now=NOW)
    assert valid["payment_id"].tolist() == ["PAY1"]
    assert isinstance(valid.loc[0, "amount"], Decimal)
    assert valid.loc[0, "method"] == "BANK_TRANSFER"
    assert valid.loc[0, "status"] == "SUCCESS"
    assert rejects["rule_code"].tolist() == ["DQ_FK_01"]


def test_transform_rejects_duplicate_source_row_no():
    raw = _students(
        ["SV001", "A", "2004-01-01", "a@x.vn", "KT-01", "2026-11-20 08:00:00"],
    )
    raw = pd.concat([raw, raw])
    with pytest.raises(ValueError):
        transform_students(raw, "run-1")
