import json
from types import SimpleNamespace
from unittest.mock import Mock

import pandas as pd

from etl import cli


def setup_batch(monkeypatch, *, gate=True):
    engine = Mock()
    raw = pd.DataFrame({"source_row_no": [1]})
    students = pd.DataFrame({"student_id": ["SV000001"]})
    rejects = pd.DataFrame()
    monkeypatch.setattr(cli, "build_mysql_engine", lambda: engine)
    monkeypatch.setattr(cli, "extract_all", lambda *args: (raw, raw))
    monkeypatch.setattr(cli, "transform_students", lambda *args: (students, rejects))
    monkeypatch.setattr(cli, "transform_payments", lambda *args: (raw, rejects))
    monkeypatch.setattr(
        cli,
        "build_dq_metrics",
        lambda *args: {"run_id": args[0], "quality_gate": {"passed": gate}},
    )
    return engine


def test_dry_run_never_loads(monkeypatch, capsys):
    engine = setup_batch(monkeypatch)
    load = Mock()
    monkeypatch.setattr(cli, "load_prepared_batch", load)
    assert cli.main(["run", "--dry-run"]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "VALIDATED"
    load.assert_not_called()
    engine.dispose.assert_called_once()


def test_quality_gate_prevents_load(monkeypatch, capsys):
    setup_batch(monkeypatch, gate=False)
    load = Mock()
    monkeypatch.setattr(cli, "load_prepared_batch", load)
    assert cli.main(["run", "--full"]) == 2
    assert json.loads(capsys.readouterr().out)["status"] == "QUALITY_GATE_FAILED"
    load.assert_not_called()


def test_full_forwards_rejects_and_run_id(monkeypatch, capsys):
    setup_batch(monkeypatch)
    metrics = SimpleNamespace(inserted=1, updated=0, unchanged=0)
    load = Mock(return_value=(None, metrics, metrics))
    monkeypatch.setattr(cli, "load_prepared_batch", load)
    assert cli.main(["run", "--full"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["load"] == {"inserted": 2, "updated": 0, "unchanged": 0}
    assert str(load.call_args.kwargs["run_id"]) == result["run_id"]
    assert "rejected_students" in load.call_args.kwargs
    assert "rejected_payments" in load.call_args.kwargs


def test_error_does_not_expose_connection_details(monkeypatch, capsys):
    monkeypatch.setattr(
        cli, "build_mysql_engine", Mock(side_effect=RuntimeError("secret"))
    )
    assert cli.main(["run", "--full"]) == 1
    assert "secret" not in capsys.readouterr().err
