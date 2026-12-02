from unittest.mock import Mock
from uuid import uuid4

import pandas as pd
import pytest

from etl import pipeline


def test_prepared_batch_propagates_run_id_and_disposes_owned_engine(monkeypatch):
    engine = Mock()
    run_id = uuid4()
    frames = [pd.DataFrame() for _ in range(4)]
    load = Mock(return_value=(run_id, "students", "payments"))
    monkeypatch.setattr(pipeline, "build_postgres_engine", lambda: engine)
    monkeypatch.setattr(pipeline, "load_batch", load)

    assert pipeline.load_prepared_batch(*frames, run_id=str(run_id)) == (
        run_id,
        "students",
        "payments",
    )
    load.assert_called_once_with(
        engine, *frames, run_id=run_id, rejected_students=None, rejected_payments=None
    )
    engine.dispose.assert_called_once()


def test_prepared_batch_cleans_up_on_failure_but_preserves_external_engine(monkeypatch):
    owned = Mock()
    external = Mock()
    frames = [pd.DataFrame() for _ in range(4)]
    monkeypatch.setattr(pipeline, "build_postgres_engine", lambda: owned)
    monkeypatch.setattr(pipeline, "load_batch", Mock(side_effect=ValueError("failed")))

    with pytest.raises(ValueError):
        pipeline.load_prepared_batch(*frames)
    owned.dispose.assert_called_once()
    with pytest.raises(ValueError):
        pipeline.load_prepared_batch(*frames, engine=external)
    external.dispose.assert_not_called()
