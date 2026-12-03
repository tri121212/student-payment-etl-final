"""Extract raw student and payment data for the D2 pipeline."""

from __future__ import annotations

import argparse
import os
import re
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import URL, create_engine
from sqlalchemy.engine import Engine

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_STUDENTS_CSV = PROJECT_ROOT / "data" / "raw" / "students.csv"
TABLE_NAME_PATTERN = re.compile(r"^[A-Za-z0-9_]+$")


def build_mysql_engine() -> Engine:
    """Build an engine for the MySQL payments source."""
    load_dotenv(PROJECT_ROOT / ".env")
    url = URL.create(
        "mysql+pymysql",
        username=os.getenv("MYSQL_USER", "etl_user"),
        password=os.getenv("MYSQL_PASSWORD", "change_me"),
        host=os.getenv("MYSQL_HOST", "127.0.0.1"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        database=os.getenv("MYSQL_DATABASE", "integrated_db"),
        query={"charset": "utf8mb4"},
    )
    return create_engine(url, pool_pre_ping=True)


def extract_students(csv_path: str | Path = DEFAULT_STUDENTS_CSV) -> pd.DataFrame:
    """Read students.csv and attach a stable 1-based source row number."""
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Students CSV not found: {path}")

    frame = pd.read_csv(
        path,
        dtype=str,
        keep_default_na=False,
        encoding="utf-8",
    )
    if "source_row_no" not in frame.columns:
        frame.insert(0, "source_row_no", range(1, len(frame) + 1))
    return frame


def extract_payments(
    engine: Engine | None = None,
    table_name: str | None = None,
) -> pd.DataFrame:
    """Read the MySQL payments source in source_row_no order."""
    name = table_name or os.getenv("SOURCE_PAYMENTS_TABLE", "payments")
    if not TABLE_NAME_PATTERN.fullmatch(name):
        raise ValueError(f"Invalid payments table name: {name!r}")

    active_engine = engine or build_mysql_engine()
    query = f"SELECT * FROM `{name}` ORDER BY source_row_no"
    # Preserve MySQL DECIMAL values instead of pandas' default float conversion.
    frame = pd.read_sql(query, active_engine, coerce_float=False)
    if "source_row_no" not in frame.columns:
        frame.insert(0, "source_row_no", range(1, len(frame) + 1))
    return frame


def extract_all(
    students_csv: str | Path = DEFAULT_STUDENTS_CSV,
    engine: Engine | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Extract both sources."""
    return extract_students(students_csv), extract_payments(engine)


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract raw ETL sources")
    parser.add_argument("--students-csv", default=str(DEFAULT_STUDENTS_CSV))
    parser.add_argument(
        "--skip-db",
        action="store_true",
        help="Only read the CSV source; useful without MySQL running.",
    )
    args = parser.parse_args()

    students = extract_students(args.students_csv)
    print(f"students.csv: {len(students)} rows, columns={list(students.columns)}")
    print(students.head(3).to_string(index=False))

    if not args.skip_db:
        payments = extract_payments()
        print(f"payments: {len(payments)} rows, columns={list(payments.columns)}")
        print(payments.head(3).to_string(index=False))


if __name__ == "__main__":
    main()
