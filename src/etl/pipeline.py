"""Integration boundary for loading batches prepared by the transform stage."""

from __future__ import annotations

import os
from uuid import UUID, uuid4

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import URL, create_engine
from sqlalchemy.engine import Engine

from etl.extract import PROJECT_ROOT
from etl.load import LoadMetrics, load_batch


def build_postgres_engine() -> Engine:
    """Create a target engine from local environment configuration."""
    load_dotenv(PROJECT_ROOT / ".env")
    return create_engine(
        URL.create(
            "postgresql+psycopg",
            username=os.getenv("POSTGRES_USER", "etl_user"),
            password=os.getenv("POSTGRES_PASSWORD", "change_me_pg"),
            host=os.getenv("POSTGRES_HOST", "127.0.0.1"),
            port=int(os.getenv("POSTGRES_PORT", "55432")),
            database=os.getenv("POSTGRES_DB", "chude02"),
        ),
        pool_pre_ping=True,
    )


def load_prepared_batch(
    raw_students: pd.DataFrame,
    raw_payments: pd.DataFrame,
    valid_students: pd.DataFrame,
    valid_payments: pd.DataFrame,
    *,
    rejected_students: pd.DataFrame | None = None,
    rejected_payments: pd.DataFrame | None = None,
    run_id: str | UUID | None = None,
    engine: Engine | None = None,
) -> tuple[UUID, LoadMetrics, LoadMetrics]:
    """Load an already validated batch; caller owns any supplied engine.

    Every staged row must be represented in a valid or rejected frame.
    """
    batch_id = uuid4() if run_id is None else UUID(str(run_id))
    active_engine = engine if engine is not None else build_postgres_engine()
    try:
        return load_batch(
            active_engine,
            raw_students,
            raw_payments,
            valid_students,
            valid_payments,
            run_id=batch_id,
            rejected_students=rejected_students,
            rejected_payments=rejected_payments,
        )
    finally:
        if engine is None:
            active_engine.dispose()
