import pandas as pd
import pytest

from etl.validate import (
    RULES,
    RuleViolation,
    check_quality_gate,
    make_reject,
    rule_counts,
    write_reject_csv,
)


def test_rule_catalog_codes_and_severity():
    assert len(RULES) == 18
    assert all(code.startswith("DQ_") for code in RULES)
    assert {rule.severity for rule in RULES.values()} == {"ERROR", "WARNING"}
    assert [code for code, rule in RULES.items() if rule.severity == "WARNING"] == [
        "DQ_DOB_02"
    ]


def test_make_reject_has_reject_log_fields():
    record = make_reject(
        "run-1", "students", {"source_row_no": 7, "ma_sv": "SVABC"}, "DQ_SID_01", "x"
    )
    assert record["source_row_no"] == 7
    assert record["severity"] == "ERROR"
    assert record["raw_payload"] == '{"ma_sv": "SVABC"}'
    assert record["error_message"].endswith(": x")


def test_warning_rule_cannot_reject_and_unknown_code_fails():
    with pytest.raises(ValueError):
        make_reject("run-1", "students", {"source_row_no": 1}, "DQ_DOB_02")
    with pytest.raises(KeyError):
        RuleViolation("DQ_NOPE_01")


def test_quality_gate_threshold_30_percent():
    assert check_quality_gate(140, 35).passed
    assert check_quality_gate(100, 30).passed
    assert not check_quality_gate(100, 31).passed
    assert check_quality_gate(0, 0).passed
    with pytest.raises(ValueError):
        check_quality_gate(1, 2)


def test_rule_counts_and_csv(tmp_path):
    frame = pd.DataFrame({"rule_code": ["DQ_FK_01", "DQ_DUP_01", "DQ_FK_01"]})
    assert rule_counts(frame) == {"DQ_DUP_01": 1, "DQ_FK_01": 2}
    path = write_reject_csv(frame, tmp_path / "out" / "rejects.csv")
    assert pd.read_csv(path)["rule_code"].tolist() == frame["rule_code"].tolist()
