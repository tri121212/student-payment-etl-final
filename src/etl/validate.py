"""Data-quality rule catalog, reject records and quality gate (Đạo — track B).

Rule codes follow docs/dq_rules.md. Each rejected source row carries exactly one
primary rule code; WARNING rules never reject a row.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

ERROR = "ERROR"
WARNING = "WARNING"


@dataclass(frozen=True)
class Rule:
    code: str
    severity: str
    message: str


RULES: dict[str, Rule] = {
    rule.code: rule
    for rule in [
        Rule(
            "DQ_SID_01",
            ERROR,
            "Mã sinh viên rỗng hoặc không chuẩn hóa được về SV + 6 số",
        ),
        Rule("DQ_NAME_01", ERROR, "Họ tên rỗng"),
        Rule("DQ_DOB_01", ERROR, "Ngày sinh rỗng, sai định dạng hoặc không tồn tại"),
        Rule("DQ_DOB_02", WARNING, "Ngày sinh mơ hồ dd/mm và mm/dd; đã đọc theo dd/mm"),
        Rule("DQ_EMAIL_01", ERROR, "Email rỗng hoặc sai định dạng"),
        Rule("DQ_CLASS_01", ERROR, "Mã lớp rỗng hoặc sai định dạng"),
        Rule(
            "DQ_UPDATED_01", ERROR, "Thời điểm cập nhật nguồn rỗng hoặc sai định dạng"
        ),
        Rule("DQ_PAYID_01", ERROR, "Mã thanh toán rỗng"),
        Rule("DQ_AMOUNT_01", ERROR, "Số tiền không phải số hợp lệ cho NUMERIC(12,2)"),
        Rule("DQ_AMOUNT_02", ERROR, "Số tiền nhỏ hơn hoặc bằng 0"),
        Rule(
            "DQ_PAIDAT_01",
            ERROR,
            "Thời điểm thanh toán rỗng, sai định dạng hoặc không tồn tại",
        ),
        Rule("DQ_PAIDAT_02", ERROR, "Thời điểm thanh toán ở tương lai so với lúc chạy"),
        Rule(
            "DQ_METHOD_01", ERROR, "Phương thức thanh toán không có trong bảng ánh xạ"
        ),
        Rule("DQ_STATUS_01", ERROR, "Trạng thái thanh toán không có trong bảng ánh xạ"),
        Rule(
            "DQ_FK_01", ERROR, "Thanh toán trỏ tới sinh viên không có trong tập hợp lệ"
        ),
        Rule(
            "DQ_DUP_01", ERROR, "Trùng tuyệt đối với bản ghi có source_row_no nhỏ hơn"
        ),
        Rule("DQ_DUP_02", ERROR, "Trùng khóa, khác dữ liệu, cũ hơn bản ghi thắng"),
        Rule(
            "DQ_DUP_03",
            ERROR,
            "Trùng khóa, khác dữ liệu, cùng thời điểm cập nhật — quarantine",
        ),
    ]
}

REJECT_COLUMNS = [
    "run_id",
    "source_name",
    "source_row_no",
    "rule_code",
    "severity",
    "error_message",
    "raw_payload",
]


class RuleViolation(ValueError):
    """Raised by a normalizer when a value breaks one DQ rule."""

    def __init__(self, rule_code: str, detail: str = "") -> None:
        if rule_code not in RULES:
            raise KeyError(f"Unknown DQ rule: {rule_code}")
        self.rule_code = rule_code
        self.detail = detail
        super().__init__(f"{rule_code}: {detail}" if detail else rule_code)


def raw_payload(row: dict) -> str:
    """Serialize a raw source row (without source_row_no) for the reject log."""
    payload = {key: value for key, value in row.items() if key != "source_row_no"}
    return json.dumps(payload, default=str, ensure_ascii=False, sort_keys=True)


def make_reject(
    run_id: str,
    source_name: str,
    raw_row: dict,
    rule_code: str,
    detail: str = "",
) -> dict:
    """Build one reject-log record with a single primary rule code."""
    rule = RULES[rule_code]
    if rule.severity != ERROR:
        raise ValueError(f"{rule_code} is a WARNING rule and cannot reject a row")
    message = f"{rule.message}: {detail}" if detail else rule.message
    return {
        "run_id": run_id,
        "source_name": source_name,
        "source_row_no": int(raw_row["source_row_no"]),
        "rule_code": rule_code,
        "severity": rule.severity,
        "error_message": message,
        "raw_payload": raw_payload(raw_row),
    }


def reject_frame(rows: list[dict]) -> pd.DataFrame:
    frame = pd.DataFrame(rows, columns=REJECT_COLUMNS)
    return frame.sort_values("source_row_no", kind="stable").reset_index(drop=True)


def check_fk(
    valid_df: pd.DataFrame,
    raw_by_row: dict[int, dict],
    valid_student_ids: set[str],
    run_id: str,
) -> tuple[pd.DataFrame, list[dict]]:
    """Reject payments whose student_id is not in the valid student set."""
    if valid_df.empty:
        return valid_df, []
    orphan = ~valid_df["student_id"].isin(valid_student_ids)
    rejects = [
        make_reject(
            run_id,
            "payments",
            raw_by_row[int(number)],
            "DQ_FK_01",
            str(student_id),
        )
        for number, student_id in valid_df.loc[
            orphan, ["source_row_no", "student_id"]
        ].itertuples(index=False)
    ]
    return valid_df.loc[~orphan].reset_index(drop=True), rejects


@dataclass(frozen=True)
class QualityGate:
    extracted: int
    rejected: int
    threshold: float

    @property
    def reject_ratio(self) -> float:
        return self.rejected / self.extracted if self.extracted else 0.0

    @property
    def passed(self) -> bool:
        return self.reject_ratio <= self.threshold


def check_quality_gate(
    extracted: int, rejected: int, threshold: float = 0.30
) -> QualityGate:
    """Quality gate: stop the load when more than `threshold` of rows are rejected."""
    if extracted < 0 or rejected < 0 or rejected > extracted:
        raise ValueError("Invalid extracted/rejected counts")
    return QualityGate(extracted, rejected, threshold)


def rule_counts(reject_df: pd.DataFrame) -> dict[str, int]:
    """Count rejected rows per rule code, sorted by code."""
    if reject_df.empty:
        return {}
    counts = reject_df["rule_code"].value_counts()
    return {code: int(counts[code]) for code in sorted(counts.index)}


def write_reject_csv(reject_df: pd.DataFrame, path: str | Path) -> Path:
    """Export rejects (e.g. reports/02_transform_rejected.csv) as UTF-8 CSV."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    reject_df.to_csv(target, index=False, encoding="utf-8")
    return target
