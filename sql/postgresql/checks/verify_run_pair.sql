-- psql -v ON_ERROR_STOP=1 -v run_1_id=<uuid> -v run_2_id=<uuid> -f verify_run_pair.sql
BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY;

WITH parameters AS (
    SELECT :'run_1_id'::uuid AS run_1_id, :'run_2_id'::uuid AS run_2_id
),
stage_counts AS (
    SELECT r.run_id,
           (SELECT count(*) FROM chude02_etl.stg_students_raw AS s
            WHERE s.run_id = r.run_id) AS students,
           (SELECT count(*) FROM chude02_etl.stg_payments_raw AS p
            WHERE p.run_id = r.run_id) AS payments
    FROM chude02_etl.etl_run_log AS r
    CROSS JOIN parameters AS ids
    WHERE r.run_id IN (ids.run_1_id, ids.run_2_id)
),
paired_rejects AS (
    SELECT source_name, source_row_no, rule_code, severity,
           count(*) FILTER (WHERE r.run_id = ids.run_1_id) AS run_1_rows,
           count(*) FILTER (WHERE r.run_id = ids.run_2_id) AS run_2_rows
    FROM chude02_etl.etl_reject_log AS r
    CROSS JOIN parameters AS ids
    WHERE r.run_id IN (ids.run_1_id, ids.run_2_id)
    GROUP BY source_name, source_row_no, rule_code, severity
),
reject_totals AS (
    SELECT COALESCE(sum(run_1_rows), 0) AS run_1_total,
           COALESCE(sum(run_2_rows), 0) AS run_2_total,
           count(*) FILTER (WHERE run_1_rows <> run_2_rows) AS mismatched_rejects
    FROM paired_rejects
)
SELECT ids.run_1_id, ids.run_2_id,
       baseline.status AS run_1_status, replay.status AS run_2_status,
       replay.inserted_count AS run_2_inserted,
       replay.updated_count AS run_2_updated,
       replay.unchanged_count AS run_2_unchanged,
       rejects.run_1_total AS run_1_reject_rows,
       rejects.run_2_total AS run_2_reject_rows,
       rejects.mismatched_rejects,
       COALESCE(
           ids.run_1_id <> ids.run_2_id
           AND baseline.status = 'SUCCESS'
           AND replay.status = 'SUCCESS'
           AND baseline.finished_at <= replay.started_at
           AND baseline.inserted_count = baseline.valid_count
           AND baseline.updated_count = 0
           AND baseline.unchanged_count = 0
           AND replay.inserted_count = 0
           AND replay.updated_count = 0
           AND replay.unchanged_count = baseline.valid_count
           AND replay.valid_count = baseline.valid_count
           AND initial_stage.students = replay_stage.students
           AND initial_stage.payments = replay_stage.payments
           AND initial_stage.students + initial_stage.payments = baseline.extracted_count
           AND replay_stage.students + replay_stage.payments = replay.extracted_count
           AND rejects.run_1_total = baseline.rejected_count
           AND rejects.run_2_total = replay.rejected_count
           AND rejects.mismatched_rejects = 0,
           false
       ) AS run_pair_matches
FROM parameters AS ids
LEFT JOIN chude02_etl.etl_run_log AS baseline ON baseline.run_id = ids.run_1_id
LEFT JOIN chude02_etl.etl_run_log AS replay ON replay.run_id = ids.run_2_id
LEFT JOIN stage_counts AS initial_stage ON initial_stage.run_id = ids.run_1_id
LEFT JOIN stage_counts AS replay_stage ON replay_stage.run_id = ids.run_2_id
CROSS JOIN reject_totals AS rejects;

COMMIT;
