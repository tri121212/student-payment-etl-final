-- Run after schema installation. Save the output after each ETL run to compare snapshots.
BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY;
SET LOCAL TIME ZONE 'UTC';

-- Hash ordered JSON arrays of business fields. Keep audit fields out of the hash.
WITH student_snapshot AS (
    SELECT count(*) AS row_count,
           encode(sha256(convert_to(COALESCE(string_agg(
               jsonb_build_array(student_id, full_name, dob, email, class_code)::text,
               E'\n' ORDER BY student_id COLLATE "C"
           ), ''), 'UTF8')), 'hex') AS business_sha256
    FROM chude02_etl.dim_student
),
payment_snapshot AS (
    SELECT count(*) AS row_count,
           encode(sha256(convert_to(COALESCE(string_agg(
               jsonb_build_array(payment_id, student_id, amount, paid_at, method, status)::text,
               E'\n' ORDER BY payment_id COLLATE "C"
           ), ''), 'UTF8')), 'hex') AS business_sha256
    FROM chude02_etl.fact_payment
)
SELECT 'dim_student' AS target_table, row_count, business_sha256 FROM student_snapshot
UNION ALL
SELECT 'fact_payment', row_count, business_sha256 FROM payment_snapshot
ORDER BY target_table;

WITH duplicate_students AS (
    SELECT student_id
    FROM chude02_etl.dim_student
    GROUP BY student_id
    HAVING count(*) > 1
),
duplicate_payments AS (
    SELECT payment_id
    FROM chude02_etl.fact_payment
    GROUP BY payment_id
    HAVING count(*) > 1
)
SELECT (SELECT count(*) FROM duplicate_students) AS duplicate_student_keys,
       (SELECT count(*) FROM duplicate_payments) AS duplicate_payment_keys,
       (
           SELECT count(*)
           FROM chude02_etl.fact_payment AS payment
           LEFT JOIN chude02_etl.dim_student AS student USING (student_id)
           WHERE student.student_id IS NULL
       ) AS orphan_payments;

-- Historical counters come from ETL logs. The hashes above are for the current snapshot only.
SELECT run_id, started_at, finished_at, status, extracted_count, valid_count,
       rejected_count, inserted_count, updated_count, unchanged_count
FROM chude02_etl.etl_run_log
ORDER BY started_at DESC, run_id DESC;

-- Reconcile the recorded counters with the rows that were actually persisted.
WITH staged AS (
    SELECT run_id,
           count(*) FILTER (WHERE source_name = 'students') AS staged_students,
           count(*) FILTER (WHERE source_name = 'payments') AS staged_payments
    FROM (
        SELECT run_id, 'students' AS source_name FROM chude02_etl.stg_students_raw
        UNION ALL
        SELECT run_id, 'payments' AS source_name FROM chude02_etl.stg_payments_raw
    ) AS staged_rows
    GROUP BY run_id
),
rejected AS (
    SELECT run_id, count(*) AS reject_rows,
           count(*) FILTER (WHERE source_name = 'students') AS rejected_students,
           count(*) FILTER (WHERE source_name = 'payments') AS rejected_payments
    FROM chude02_etl.etl_reject_log
    GROUP BY run_id
)
SELECT run.run_id, run.status,
       COALESCE(staged_students, 0) AS staged_students,
       COALESCE(staged_payments, 0) AS staged_payments,
       COALESCE(rejected_students, 0) AS rejected_students,
       COALESCE(rejected_payments, 0) AS rejected_payments,
       COALESCE(staged_students, 0) + COALESCE(staged_payments, 0)
           = run.extracted_count AS extracted_count_matches,
       COALESCE(reject_rows, 0) = run.rejected_count AS rejected_count_matches
FROM chude02_etl.etl_run_log AS run
LEFT JOIN staged USING (run_id)
LEFT JOIN rejected USING (run_id)
ORDER BY run.started_at DESC, run.run_id DESC;

-- Publish aggregate rule counts without returning raw data.
SELECT run_id, source_name, rule_code, severity, count(*) AS rejected_rows
FROM chude02_etl.etl_reject_log
GROUP BY run_id, source_name, rule_code, severity
ORDER BY run_id, source_name, rule_code, severity;

COMMIT;
