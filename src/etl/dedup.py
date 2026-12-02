"""Deterministic duplicate handling (Đạo — track B).

Policy (docs/dq_rules.md):
1. Exact duplicate (same key and same business values) -> keep the smallest
   source_row_no, reject the rest with DQ_DUP_01.
2. Same key, different values -> the newest source_updated_at wins; older rows
   are rejected with DQ_DUP_02.
3. Same key, different values, tie on the newest source_updated_at -> every
   remaining row of that key is quarantined with DQ_DUP_03.

The result depends only on the values, never on input row order.
"""

from __future__ import annotations

import pandas as pd

from etl.validate import make_reject


def deduplicate(
    valid_df: pd.DataFrame,
    key: str,
    compare_columns: list[str],
    raw_by_row: dict[int, dict],
    source_name: str,
    run_id: str,
) -> tuple[pd.DataFrame, list[dict]]:
    """Return (kept rows sorted by source_row_no, reject records)."""
    if valid_df.empty:
        return valid_df, []

    rejects: list[dict] = []
    drop: set[int] = set()

    ordered = valid_df.sort_values("source_row_no", kind="stable")
    for key_value, group in ordered.groupby(key, sort=True):
        # 1. exact duplicates: first source_row_no per signature survives.
        representatives: dict[tuple, dict] = {}
        for row in group.to_dict(orient="records"):
            signature = tuple(row[column] for column in compare_columns)
            if signature in representatives:
                number = int(row["source_row_no"])
                first = representatives[signature]["source_row_no"]
                drop.add(number)
                rejects.append(
                    make_reject(
                        run_id,
                        source_name,
                        raw_by_row[number],
                        "DQ_DUP_01",
                        f"{key}={key_value}, giống dòng {first}",
                    )
                )
            else:
                representatives[signature] = row

        if len(representatives) == 1:
            continue

        # 2./3. conflicting versions of the same key.
        rows = list(representatives.values())
        newest = max(row["source_updated_at"] for row in rows)
        winners = [row for row in rows if row["source_updated_at"] == newest]
        for row in rows:
            number = int(row["source_row_no"])
            if len(winners) > 1:
                code, detail = "DQ_DUP_03", f"{key}={key_value}, cùng cập nhật {newest}"
            elif row is winners[0]:
                continue
            else:
                code = "DQ_DUP_02"
                detail = f"{key}={key_value}, thua dòng {winners[0]['source_row_no']}"
            drop.add(number)
            rejects.append(
                make_reject(run_id, source_name, raw_by_row[number], code, detail)
            )

    kept = ordered.loc[~ordered["source_row_no"].isin(drop)].reset_index(drop=True)
    return kept, rejects
