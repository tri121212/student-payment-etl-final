from datetime import datetime

import pandas as pd

from etl.dedup import deduplicate
from etl.transform import SOURCE_TZ

COMPARE = ["full_name", "source_updated_at"]


def _frame(rows):
    frame = pd.DataFrame(
        [
            {
                "source_row_no": number,
                "student_id": key,
                "full_name": name,
                "source_updated_at": datetime(2026, 11, 20, hour, tzinfo=SOURCE_TZ),
            }
            for number, key, name, hour in rows
        ]
    )
    raw = {
        number: {"source_row_no": number, "ma_sv": key} for number, key, _, _ in rows
    }
    return frame, raw


def _run(rows):
    frame, raw = _frame(rows)
    kept, rejects = deduplicate(frame, "student_id", COMPARE, raw, "students", "run-1")
    return kept["source_row_no"].tolist(), {
        r["source_row_no"]: r["rule_code"] for r in rejects
    }


def test_exact_duplicate_keeps_smallest_row_no():
    assert _run([(1, "SV1", "A", 8), (5, "SV1", "A", 8)]) == ([1], {5: "DQ_DUP_01"})


def test_conflict_newest_update_wins():
    assert _run([(1, "SV1", "A", 8), (5, "SV1", "B", 9)]) == ([5], {1: "DQ_DUP_02"})
    assert _run([(1, "SV1", "A", 9), (5, "SV1", "B", 8)]) == ([1], {5: "DQ_DUP_02"})


def test_conflict_same_timestamp_is_quarantined():
    kept, rejects = _run([(1, "SV1", "A", 8), (2, "SV1", "B", 8), (3, "SV2", "C", 8)])
    assert kept == [3]
    assert rejects == {1: "DQ_DUP_03", 2: "DQ_DUP_03"}


def test_dedup_is_independent_of_input_order():
    rows = [
        (1, "SV1", "A", 8),
        (2, "SV1", "A", 8),
        (3, "SV1", "B", 9),
        (4, "SV2", "C", 8),
    ]
    assert _run(rows) == _run(list(reversed(rows)))
