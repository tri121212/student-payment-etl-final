"""Normalize and validate raw students/payments (Đạo — track B).

Interface (docs/d1_kickoff.md):

    transform_students(raw_df, run_id) -> (valid_df, reject_df)
    transform_payments(raw_df, valid_student_ids, run_id) -> (valid_df, reject_df)

Every raw row ends up in exactly one of valid_df / reject_df, as load_batch requires.
Rules and mappings: docs/dq_rules.md, docs/mapping.md.
"""

from __future__ import annotations

import math
import re
import unicodedata
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation

import pandas as pd

from etl.dedup import deduplicate
from etl.validate import RuleViolation, check_fk, make_reject, reject_frame

# Viet Nam has no DST; a fixed offset avoids depending on the tz database.
SOURCE_TZ = timezone(timedelta(hours=7), "Asia/Ho_Chi_Minh")

STATUS_MAP = {"TT": "SUCCESS", "CHO": "PENDING", "HUY": "CANCELLED"}
METHOD_MAP = {"CK": "BANK_TRANSFER", "TM": "CASH", "MOMO": "EWALLET"}

STUDENT_COLUMNS = [
    "run_id",
    "source_row_no",
    "student_id",
    "full_name",
    "dob",
    "email",
    "class_code",
    "source_updated_at",
    "dq_warnings",
]
PAYMENT_COLUMNS = [
    "run_id",
    "source_row_no",
    "payment_id",
    "student_id",
    "amount",
    "paid_at",
    "method",
    "status",
    "source_updated_at",
    "dq_warnings",
]

_STUDENT_ID = re.compile(r"^(?:SV)?[-_ ]?(\d{1,6})$")
_EMAIL = re.compile(r"^[a-z0-9._%+-]+@[a-z0-9-]+(?:\.[a-z0-9-]+)*\.[a-z]{2,}$")
_CLASS_CODE = re.compile(r"^([A-Z]+)[-_ ]?(\d{1,2})$")
_ISO_DATE = re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})$")
_DMY_DATE = re.compile(r"^(\d{1,2})([/-])(\d{1,2})\2(\d{4})$")
_TIMESTAMP_FORMATS = ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%d/%m/%Y %H:%M:%S")
_MAX_AMOUNT = Decimal("9999999999.99")


def _text(value: object) -> str:
    """Raw value -> stripped NFC text; None/NaN -> ''."""
    if value is None:
        return ""
    if isinstance(value, float) and math.isnan(value):
        return ""
    if value is pd.NaT:
        return ""
    return unicodedata.normalize("NFC", str(value)).strip()


def normalize_student_id(value: object) -> str:
    """' sv-001 ', 'SV001', 'SV_001', '001' -> 'SV000001'."""
    text = _text(value).upper()
    match = _STUDENT_ID.fullmatch(text)
    if not match:
        raise RuleViolation("DQ_SID_01", repr(_text(value)))
    return f"SV{int(match.group(1)):06d}"


def normalize_name(value: object) -> str:
    """Trim and collapse inner whitespace; keep Vietnamese casing as is."""
    name = " ".join(_text(value).split())
    if not name:
        raise RuleViolation("DQ_NAME_01")
    return name


def normalize_dob(value: object) -> tuple[str, list[str]]:
    """Return (ISO date, warnings). dd/mm/yyyy and dd-mm-yyyy win over mm/dd."""
    text = _text(value)
    iso = _ISO_DATE.fullmatch(text)
    dmy = _DMY_DATE.fullmatch(text)
    if iso:
        year, month, day = (int(part) for part in iso.groups())
    elif dmy:
        day, month, year = int(dmy.group(1)), int(dmy.group(3)), int(dmy.group(4))
    else:
        raise RuleViolation("DQ_DOB_01", repr(text))
    try:
        parsed = date(year, month, day)
    except ValueError as error:
        raise RuleViolation("DQ_DOB_01", repr(text)) from error
    ambiguous = dmy is not None and day <= 12 and month <= 12 and day != month
    return parsed.isoformat(), ["DQ_DOB_02"] if ambiguous else []


def normalize_email(value: object) -> str:
    email = _text(value).lower()
    if not _EMAIL.fullmatch(email):
        raise RuleViolation("DQ_EMAIL_01", repr(_text(value)))
    return email


def normalize_class_code(value: object) -> str:
    """'cntt1', 'CNTT 1', 'CNTT-01' -> 'CNTT-01'."""
    text = _text(value).upper()
    match = _CLASS_CODE.fullmatch(text)
    if not match:
        raise RuleViolation("DQ_CLASS_01", repr(_text(value)))
    return f"{match.group(1)}-{int(match.group(2)):02d}"


def _parse_timestamp(value: object, rule_code: str) -> datetime:
    """Naive source timestamps are Asia/Ho_Chi_Minh (+07:00) wall time."""
    if isinstance(value, datetime) and value is not pd.NaT:
        parsed = value.to_pydatetime() if isinstance(value, pd.Timestamp) else value
    else:
        text = _text(value)
        for fmt in _TIMESTAMP_FORMATS:
            try:
                parsed = datetime.strptime(text, fmt)
                break
            except ValueError:
                continue
        else:
            raise RuleViolation(rule_code, repr(text))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        parsed = parsed.replace(tzinfo=SOURCE_TZ)
    return parsed


def normalize_updated_at(value: object) -> datetime:
    return _parse_timestamp(value, "DQ_UPDATED_01")


def normalize_paid_at(value: object, now: datetime) -> datetime:
    paid_at = _parse_timestamp(value, "DQ_PAIDAT_01")
    if paid_at > now:
        raise RuleViolation("DQ_PAIDAT_02", paid_at.isoformat())
    return paid_at


def normalize_payment_id(value: object) -> str:
    payment_id = _text(value).upper()
    if not payment_id:
        raise RuleViolation("DQ_PAYID_01")
    return payment_id


def normalize_amount(value: object) -> Decimal:
    """Decimal with 2 places; never float. Must be > 0 and fit NUMERIC(12,2)."""
    text = _text(value).replace(",", "")
    try:
        amount = Decimal(text)
    except InvalidOperation as error:
        raise RuleViolation("DQ_AMOUNT_01", repr(text)) from error
    if not amount.is_finite():
        raise RuleViolation("DQ_AMOUNT_01", repr(text))
    if amount <= 0:
        raise RuleViolation("DQ_AMOUNT_02", str(amount))
    quantized = amount.quantize(Decimal("0.01"))
    if quantized != amount or quantized > _MAX_AMOUNT:
        raise RuleViolation("DQ_AMOUNT_01", str(amount))
    return quantized


def _mapped(value: object, mapping: dict[str, str], rule_code: str) -> str:
    code = _text(value).upper()
    if code not in mapping:
        raise RuleViolation(rule_code, repr(_text(value)))
    return mapping[code]


def normalize_method(value: object) -> str:
    return _mapped(value, METHOD_MAP, "DQ_METHOD_01")


def normalize_status(value: object) -> str:
    return _mapped(value, STATUS_MAP, "DQ_STATUS_01")


def _raw_rows(raw_df: pd.DataFrame) -> list[dict]:
    if "source_row_no" not in raw_df.columns:
        raise ValueError("raw_df must contain source_row_no")
    rows = raw_df.to_dict(orient="records")
    numbers = [int(row["source_row_no"]) for row in rows]
    if len(set(numbers)) != len(numbers):
        raise ValueError("source_row_no must be unique")
    return rows


def _student(row: dict, run_id: str) -> dict:
    # Dict literals evaluate in order, so the first failing rule is the primary code.
    student_id = normalize_student_id(row.get("ma_sv"))
    full_name = normalize_name(row.get("ho_ten"))
    dob, warnings = normalize_dob(row.get("ngay_sinh"))
    return {
        "run_id": run_id,
        "source_row_no": int(row["source_row_no"]),
        "student_id": student_id,
        "full_name": full_name,
        "dob": dob,
        "email": normalize_email(row.get("email")),
        "class_code": normalize_class_code(row.get("lop")),
        "source_updated_at": normalize_updated_at(row.get("cap_nhat")),
        "dq_warnings": ";".join(warnings),
    }


def _payment(row: dict, run_id: str, now: datetime) -> dict:
    return {
        "run_id": run_id,
        "source_row_no": int(row["source_row_no"]),
        "payment_id": normalize_payment_id(row.get("payment_id")),
        "student_id": normalize_student_id(row.get("student_code")),
        "amount": normalize_amount(row.get("amount")),
        "paid_at": normalize_paid_at(row.get("paid_at"), now),
        "method": normalize_method(row.get("method")),
        "status": normalize_status(row.get("status")),
        "source_updated_at": normalize_updated_at(row.get("updated_at")),
        "dq_warnings": "",
    }


def transform_students(
    raw_df: pd.DataFrame, run_id: str
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Normalize, validate and deduplicate the students source."""
    raw_rows = _raw_rows(raw_df)
    raw_by_row = {int(row["source_row_no"]): row for row in raw_rows}
    valid: list[dict] = []
    rejects: list[dict] = []
    for row in raw_rows:
        try:
            valid.append(_student(row, run_id))
        except RuleViolation as violation:
            rejects.append(
                make_reject(
                    run_id, "students", row, violation.rule_code, violation.detail
                )
            )

    valid_df = pd.DataFrame(valid, columns=STUDENT_COLUMNS)
    valid_df, duplicate_rejects = deduplicate(
        valid_df,
        key="student_id",
        compare_columns=[
            "full_name",
            "dob",
            "email",
            "class_code",
            "source_updated_at",
        ],
        raw_by_row=raw_by_row,
        source_name="students",
        run_id=run_id,
    )
    return valid_df, reject_frame(rejects + duplicate_rejects)


def transform_payments(
    raw_df: pd.DataFrame,
    valid_student_ids: set[str],
    run_id: str,
    *,
    now: datetime | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Normalize, validate, deduplicate payments, then check the student FK.

    `now` (default: current time, +07:00) is the cut-off for DQ_PAIDAT_02.
    """
    cutoff = now or datetime.now(SOURCE_TZ)
    raw_rows = _raw_rows(raw_df)
    raw_by_row = {int(row["source_row_no"]): row for row in raw_rows}
    valid: list[dict] = []
    rejects: list[dict] = []
    for row in raw_rows:
        try:
            valid.append(_payment(row, run_id, cutoff))
        except RuleViolation as violation:
            rejects.append(
                make_reject(
                    run_id, "payments", row, violation.rule_code, violation.detail
                )
            )

    valid_df = pd.DataFrame(valid, columns=PAYMENT_COLUMNS)
    valid_df, duplicate_rejects = deduplicate(
        valid_df,
        key="payment_id",
        compare_columns=[
            "student_id",
            "amount",
            "paid_at",
            "method",
            "status",
            "source_updated_at",
        ],
        raw_by_row=raw_by_row,
        source_name="payments",
        run_id=run_id,
    )
    valid_df, fk_rejects = check_fk(valid_df, raw_by_row, valid_student_ids, run_id)
    return valid_df, reject_frame(rejects + duplicate_rejects + fk_rejects)
