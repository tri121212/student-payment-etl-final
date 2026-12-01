#!/usr/bin/env python3
"""Generate deterministic synthetic D2 source data.

The generated files are:
- data/raw/students.csv        (60 rows)
- data/raw/payments_seed.sql   (80 rows)

The mix is intentional: valid rows, malformed rows, exact duplicates,
conflicting duplicates, orphan payments, and future dates.
"""

from __future__ import annotations

import csv
import random
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"

LAST_NAMES = [
    "Nguyễn",
    "Trần",
    "Lê",
    "Phạm",
    "Hoàng",
    "Huỳnh",
    "Phan",
    "Vũ",
    "Võ",
    "Đặng",
    "Bùi",
    "Đỗ",
    "Hồ",
    "Ngô",
    "Dương",
]
MIDDLE_NAMES = [
    "Văn",
    "Thị",
    "Minh",
    "Quang",
    "Ngọc",
    "Thanh",
    "Hữu",
    "Gia",
    "Bảo",
    "Thu",
]
GIVEN_NAMES = [
    "An",
    "Bình",
    "Cường",
    "Dung",
    "Em",
    "Giang",
    "Hà",
    "Hùng",
    "Linh",
    "Mai",
    "Nam",
    "Oanh",
    "Phúc",
    "Quỳnh",
    "Sơn",
    "Trang",
    "Tú",
    "Uyên",
    "Vy",
    "Yến",
]
CLASSES = ["CNTT-01", "CNTT-02", "CNTT-03", "KT-01", "KT-02"]
METHODS = ["CK", "TM", "MOMO"]
STATUSES = ["TT", "CHO", "HUY"]

STUDENT_FIELDS = ["ma_sv", "ho_ten", "ngay_sinh", "email", "lop", "cap_nhat"]
PAYMENT_FIELDS = [
    "source_row_no",
    "payment_id",
    "student_code",
    "amount",
    "paid_at",
    "method",
    "status",
    "updated_at",
]


def _name(index: int) -> str:
    return " ".join(
        [
            LAST_NAMES[(index - 1) % len(LAST_NAMES)],
            MIDDLE_NAMES[(index - 1) % len(MIDDLE_NAMES)],
            GIVEN_NAMES[(index - 1) % len(GIVEN_NAMES)],
        ]
    )


def _student_id(index: int) -> str:
    return f"SV{index:06d}"


def _raw_student_id(index: int) -> str:
    if index % 4 == 0:
        return f" sv-{index:03d} "
    if index % 4 == 1:
        return f"SV{index:03d}"
    if index % 4 == 2:
        return f"SV_{index:03d}"
    return f"{index:03d}"


def _dob(index: int) -> str:
    value = date(2003, 1, 1) + timedelta(days=(index * 137) % 1100)
    if index % 3 == 0:
        return value.strftime("%d/%m/%Y")
    if index % 3 == 1:
        return value.strftime("%Y-%m-%d")
    return value.strftime("%d-%m-%Y")


def _timestamp(index: int) -> str:
    return (datetime(2026, 11, 20, 8, 0) + timedelta(minutes=index)).strftime(
        "%Y-%m-%d %H:%M:%S"
    )


def _email(index: int) -> str:
    if index % 5 == 0:
        return f" Student{index:03d}@Example.EDU.VN "
    return f"student{index:03d}@example.edu.vn"


def build_students() -> list[dict[str, str]]:
    valid: list[dict[str, str]] = []
    for index in range(1, 46):
        valid.append(
            {
                "ma_sv": _raw_student_id(index),
                "ho_ten": _name(index),
                "ngay_sinh": _dob(index),
                "email": _email(index),
                "lop": CLASSES[index % len(CLASSES)],
                "cap_nhat": _timestamp(index),
            }
        )

    invalid = [
        {
            "ma_sv": "SV_12A",
            "ho_ten": "Lê Văn Cường",
            "ngay_sinh": "15/07/2004",
            "email": "cuong@example.edu.vn",
            "lop": "CNTT-01",
            "cap_nhat": "2026-11-20 09:15:00",
        },
        {
            "ma_sv": "12/001",
            "ho_ten": "Phạm Thị Dung",
            "ngay_sinh": "2004-09-02",
            "email": "dung@example.edu.vn",
            "lop": "KT-01",
            "cap_nhat": "2026-11-20 09:20:00",
        },
        {
            "ma_sv": "SVABC",
            "ho_ten": "Hoàng Văn Em",
            "ngay_sinh": "2004-12-01",
            "email": "em@example.edu.vn",
            "lop": "CNTT-02",
            "cap_nhat": "2026-11-20 09:25:00",
        },
        {
            "ma_sv": "SV900001",
            "ho_ten": "Nguyễn Thị Hà",
            "ngay_sinh": "31/02/2004",
            "email": "ha@example.edu.vn",
            "lop": "CNTT-01",
            "cap_nhat": "2026-11-20 09:30:00",
        },
        {
            "ma_sv": "SV900002",
            "ho_ten": "Trần Văn Hùng",
            "ngay_sinh": "2004-13-01",
            "email": "hung@example.edu.vn",
            "lop": "KT-02",
            "cap_nhat": "2026-11-20 09:35:00",
        },
        {
            "ma_sv": "SV900003",
            "ho_ten": "Lê Thị Linh",
            "ngay_sinh": "10/10/2004",
            "email": "dung@",
            "lop": "CNTT-03",
            "cap_nhat": "2026-11-20 09:40:00",
        },
        {
            "ma_sv": "SV900004",
            "ho_ten": "",
            "ngay_sinh": "11/11/2004",
            "email": "missing-name@example.edu.vn",
            "lop": "KT-01",
            "cap_nhat": "2026-11-20 09:45:00",
        },
    ]

    exact_duplicates = [dict(row) for row in valid[:5]]

    conflict_duplicates: list[dict[str, str]] = []
    for offset, days in [(5, 1), (6, -1), (7, 2)]:
        row = dict(valid[offset])
        row["ho_ten"] = row["ho_ten"] + " (conflict)"
        row["lop"] = "CNTT-03" if days > 0 else "KT-02"
        row["cap_nhat"] = (
            datetime.strptime(row["cap_nhat"], "%Y-%m-%d %H:%M:%S")
            + timedelta(days=days)
        ).strftime("%Y-%m-%d %H:%M:%S")
        conflict_duplicates.append(row)

    rows = valid + invalid + exact_duplicates + conflict_duplicates
    assert len(rows) == 60, len(rows)
    return rows


def build_payments() -> list[dict[str, object]]:
    rng = random.Random(42)
    valid: list[dict[str, object]] = []
    for index in range(1, 61):
        paid_at = datetime(2026, 10, 1, 8, 0) + timedelta(
            days=index % 30, hours=index % 8, minutes=index % 60
        )
        valid.append(
            {
                "source_row_no": index,
                "payment_id": f"PAY{index:06d}",
                "student_code": _student_id((index - 1) % 45 + 1),
                "amount": Decimal(500000 + (rng.randrange(0, 40) * 50000)),
                "paid_at": paid_at.strftime("%Y-%m-%d %H:%M:%S"),
                "method": METHODS[index % len(METHODS)],
                "status": STATUSES[index % len(STATUSES)],
                "updated_at": (paid_at + timedelta(minutes=5)).strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
            }
        )

    invalid: list[dict[str, object]] = [
        {
            "source_row_no": 61,
            "payment_id": "PAY900001",
            "student_code": "SV000001",
            "amount": Decimal(-50000),
            "paid_at": "2026-11-20 10:30:00",
            "method": "TM",
            "status": "TT",
            "updated_at": "2026-11-20 10:35:00",
        },
        {
            "source_row_no": 62,
            "payment_id": "PAY900002",
            "student_code": "SV000002",
            "amount": Decimal(0),
            "paid_at": "2026-11-20 10:40:00",
            "method": "CK",
            "status": "TT",
            "updated_at": "2026-11-20 10:45:00",
        },
        {
            "source_row_no": 63,
            "payment_id": "PAY900003",
            "student_code": "SV000003",
            "amount": Decimal(-1),
            "paid_at": "2026-11-20 10:50:00",
            "method": "MOMO",
            "status": "CHO",
            "updated_at": "2026-11-20 10:55:00",
        },
        {
            "source_row_no": 64,
            "payment_id": "PAY900004",
            "student_code": "SV000004",
            "amount": Decimal(750000),
            "paid_at": "2026-11-20 11:00:00",
            "method": "CK",
            "status": "UNKNOWN",
            "updated_at": "2026-11-20 11:05:00",
        },
        {
            "source_row_no": 65,
            "payment_id": "PAY900005",
            "student_code": "SV000005",
            "amount": Decimal(850000),
            "paid_at": "2026-11-20 11:10:00",
            "method": "TM",
            "status": "DONE",
            "updated_at": "2026-11-20 11:15:00",
        },
        {
            "source_row_no": 66,
            "payment_id": "PAY900006",
            "student_code": "SV000006",
            "amount": Decimal(950000),
            "paid_at": "2026-13-01 10:00:00",
            "method": "MOMO",
            "status": "TT",
            "updated_at": "2026-11-20 11:25:00",
        },
        {
            "source_row_no": 67,
            "payment_id": "PAY900007",
            "student_code": "SV000007",
            "amount": Decimal(1050000),
            "paid_at": "31/02/2026 10:00:00",
            "method": "CK",
            "status": "TT",
            "updated_at": "2026-11-20 11:35:00",
        },
        {
            "source_row_no": 68,
            "payment_id": None,
            "student_code": "SV000008",
            "amount": Decimal(1150000),
            "paid_at": "2026-11-20 11:40:00",
            "method": "TM",
            "status": "TT",
            "updated_at": "2026-11-20 11:45:00",
        },
    ]

    exact_duplicates: list[dict[str, object]] = []
    for offset, source_row_no in enumerate(range(69, 75), start=0):
        row = dict(valid[offset])
        row["source_row_no"] = source_row_no
        exact_duplicates.append(row)

    orphan_payments: list[dict[str, object]] = []
    for index, source_row_no in enumerate(range(75, 79), start=1):
        orphan_payments.append(
            {
                "source_row_no": source_row_no,
                "payment_id": f"PAY91{index:04d}",
                "student_code": f"SV99990{index}",
                "amount": Decimal(650000),
                "paid_at": "2026-11-20 12:00:00",
                "method": "CK",
                "status": "TT",
                "updated_at": "2026-11-20 12:05:00",
            }
        )

    future_payments = [
        {
            "source_row_no": 79,
            "payment_id": "PAY920001",
            "student_code": "SV000010",
            "amount": Decimal(1350000),
            "paid_at": "2030-01-01 10:00:00",
            "method": "MOMO",
            "status": "TT",
            "updated_at": "2026-11-20 12:15:00",
        },
        {
            "source_row_no": 80,
            "payment_id": "PAY920002",
            "student_code": "SV000011",
            "amount": Decimal(1450000),
            "paid_at": "2030-01-02 10:00:00",
            "method": "CK",
            "status": "CHO",
            "updated_at": "2026-11-20 12:20:00",
        },
    ]

    rows = valid + invalid + exact_duplicates + orphan_payments + future_payments
    assert len(rows) == 80, len(rows)
    assert len({row["source_row_no"] for row in rows}) == 80
    return rows


def write_students(rows: list[dict[str, str]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=STUDENT_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _sql_value(value: object) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, Decimal):
        return f"{value:.2f}"
    if isinstance(value, (int, float)):
        return str(value)
    text = str(value).replace("\\", "\\\\").replace("'", "''")
    return f"'{text}'"


def write_payments(rows: list[dict[str, object]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "-- Generated by scripts/generate_data.py. Do not edit by hand.",
        "-- Source table intentionally allows duplicate payment_id and messy paid_at.",
        "DROP TABLE IF EXISTS payments;",
        "CREATE TABLE payments (",
        "  source_row_no BIGINT NOT NULL PRIMARY KEY,",
        "  payment_id VARCHAR(30) NULL,",
        "  student_code VARCHAR(20) NOT NULL,",
        "  amount DECIMAL(12,2) NOT NULL,",
        "  paid_at VARCHAR(30) NOT NULL,",
        "  method VARCHAR(20) NOT NULL,",
        "  status VARCHAR(20) NOT NULL,",
        "  updated_at DATETIME NOT NULL,",
        "  KEY idx_payments_payment_id (payment_id)",
        ") ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;",
        "",
        "INSERT INTO payments",
        "  (source_row_no, payment_id, student_code, amount, paid_at, method, status, updated_at)",
        "VALUES",
    ]
    values = []
    for row in rows:
        values.append(
            "  (" + ", ".join(_sql_value(row[field]) for field in PAYMENT_FIELDS) + ")"
        )
    lines.append(",\n".join(values) + ";")
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    students = build_students()
    payments = build_payments()
    write_students(students, RAW_DIR / "students.csv")
    write_payments(payments, RAW_DIR / "payments_seed.sql")
    print(f"students.csv: {len(students)} rows")
    print(f"payments_seed.sql: {len(payments)} rows")
    print("invalid students: 7; exact duplicates: 5; conflicting duplicates: 3")
    print("invalid payments: 8; exact duplicates: 6; orphans: 4; future: 2")


if __name__ == "__main__":
    main()
