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

COMMIT;
