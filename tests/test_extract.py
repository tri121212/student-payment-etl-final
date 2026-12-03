import sqlite3
from decimal import Decimal
from pathlib import Path

import pandas as pd
import pytest
from sqlalchemy import create_engine, text

from etl.extract import build_mysql_engine, extract_payments, extract_students


def test_extract_students_adds_source_row_no(tmp_path: Path) -> None:
    csv_path = tmp_path / "students.csv"
    csv_path.write_text(
        "ma_sv,ho_ten,ngay_sinh,email,lop,cap_nhat\n"
        "SV001,Nguyễn Văn An,29/02/2004,an@example.edu.vn,CNTT-01,2026-11-20 08:00:00\n"
        "SV_002,Trần Thị Bình,2004-09-02,binh@example.edu.vn,KT-01,2026-11-20 08:05:00\n",
        encoding="utf-8",
    )

    frame = extract_students(csv_path)

    assert len(frame) == 2
    assert frame["source_row_no"].tolist() == [1, 2]
    assert frame.loc[0, "ma_sv"] == "SV001"
    assert frame.loc[1, "ma_sv"] == "SV_002"


def test_extract_students_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        extract_students(tmp_path / "missing.csv")


def test_extract_payments_reads_table() -> None:
    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        connection.execute(
            text(
                "CREATE TABLE payments ("
                "source_row_no INTEGER PRIMARY KEY, "
                "payment_id TEXT, "
                "student_code TEXT, "
                "amount TEXT, "
                "paid_at TEXT, "
                "method TEXT, "
                "status TEXT, "
                "updated_at TEXT)"
            )
        )
        connection.execute(
            text(
                "INSERT INTO payments VALUES "
                "(2, 'PAY2', 'SV2', '200', '2026-11-20 10:00:00', 'CK', 'TT', '2026-11-20 10:05:00'),"
                "(1, 'PAY1', 'SV1', '100', '2026-11-20 09:00:00', 'TM', 'TT', '2026-11-20 09:05:00')"
            )
        )

    frame = extract_payments(engine=engine)

    assert frame["source_row_no"].tolist() == [1, 2]
    assert frame["payment_id"].tolist() == ["PAY1", "PAY2"]
    engine.dispose()


def test_extract_payments_preserves_decimal_values() -> None:
    # Simulate a database driver that returns Decimal for a fixed-point column.
    sqlite3.register_converter("PAYMENT_DECIMAL", lambda value: Decimal(value.decode()))
    engine = create_engine(
        "sqlite://", connect_args={"detect_types": sqlite3.PARSE_DECLTYPES}
    )
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "CREATE TABLE payments (source_row_no INTEGER, amount PAYMENT_DECIMAL TEXT)"
                )
            )
            connection.execute(
                text("INSERT INTO payments VALUES (1, '0.10'), (2, '9999999999.99')")
            )
        amounts = extract_payments(engine=engine)["amount"].tolist()
        assert amounts == [Decimal("0.10"), Decimal("9999999999.99")]
        assert all(isinstance(amount, Decimal) for amount in amounts)
        assert amounts[0].as_tuple().exponent == -2
    finally:
        engine.dispose()


def test_extract_payments_rejects_invalid_table_name() -> None:
    with pytest.raises(ValueError):
        extract_payments(table_name="payments; drop table payments")


def test_build_mysql_engine_uses_pymysql() -> None:
    engine = build_mysql_engine()
    assert engine.url.drivername == "mysql+pymysql"
    assert engine.url.database == "integrated_db"
    engine.dispose()


def test_generated_students_has_expected_count() -> None:
    frame = pd.read_csv(
        Path("data/raw/students.csv"),
        dtype=str,
        keep_default_na=False,
        encoding="utf-8",
    )
    assert len(frame) == 60
    assert int(frame["ma_sv"].duplicated().sum()) == 8
