-- Run after 01_schema.sql. All synthetic test rows are rolled back.
BEGIN;

INSERT INTO chude02_etl.etl_run_log (run_id)
VALUES ('00000000-0000-4000-8000-000000000001');

INSERT INTO chude02_etl.stg_students_raw (run_id, source_row_no, raw_payload)
SELECT '00000000-0000-4000-8000-000000000001', row_no, payload::jsonb
FROM (VALUES
    (1, '{"student_id":"sv-001","full_name":"Demo Student","dob":"29/02/2004","email":"one@example.test","class_code":"A1"}'),
    (2, '{"student_id":"BAD","full_name":"Demo Student 2"}'),
    (3, '{"student_id":"SV000003","dob":"31/02/2004"}'),
    (4, '{"student_id":"SV000004","email":"bad-email"}'),
    (5, '{"student_id":"SV000001","full_name":"Demo Duplicate"}')
) AS sample(row_no, payload);

INSERT INTO chude02_etl.stg_payments_raw (run_id, source_row_no, raw_payload)
SELECT '00000000-0000-4000-8000-000000000001', row_no, payload::jsonb
FROM (VALUES
    (1, '{"payment_id":"PAY001","student_id":"SV000001","amount":"125000.00","paid_at":"2026-11-27 09:00:00","method":"BANK","status":"PAID"}'),
    (2, '{"payment_id":"PAY002","student_id":"SV000999","amount":"150000"}'),
    (3, '{"payment_id":"PAY003","student_id":"SV000001","amount":"-500"}'),
    (4, '{"payment_id":"PAY004","student_id":"SV000001","amount":"not-a-number"}'),
    (5, '{"payment_id":"PAY001","student_id":"SV000001","amount":"125000.00"}')
) AS sample(row_no, payload);

INSERT INTO chude02_etl.dim_student (student_id, full_name, dob, email, class_code, run_id, source_row_no)
VALUES ('SV000001', 'Demo Student', DATE '2004-02-29', 'one@example.test', 'A1',
        '00000000-0000-4000-8000-000000000001', 1);

INSERT INTO chude02_etl.fact_payment (payment_id, student_id, amount, paid_at, method, status, run_id, source_row_no)
VALUES ('PAY001', 'SV000001', 125000.00, TIMESTAMPTZ '2026-11-27 09:00:00+07', 'BANK', 'PAID',
        '00000000-0000-4000-8000-000000000001', 1);

-- These outcomes are deliberately supplied as fixtures. D1 has no validator.
INSERT INTO chude02_etl.etl_reject_log (run_id, source_name, source_row_no, rule_code, severity, error_message, raw_payload)
SELECT run_id, 'students', source_row_no, 'D1_FIXTURE', 'ERROR', 'Synthetic test outcome', raw_payload
FROM chude02_etl.stg_students_raw WHERE run_id = '00000000-0000-4000-8000-000000000001' AND source_row_no > 1
UNION ALL
SELECT run_id, 'payments', source_row_no, 'D1_FIXTURE', 'ERROR', 'Synthetic test outcome', raw_payload
FROM chude02_etl.stg_payments_raw WHERE run_id = '00000000-0000-4000-8000-000000000001' AND source_row_no > 1;

DO $test$
DECLARE
    demo_run constant uuid := '00000000-0000-4000-8000-000000000001';
BEGIN
    IF (SELECT count(*) FROM chude02_etl.stg_students_raw WHERE run_id = demo_run) <> 5
        OR (SELECT count(*) FROM chude02_etl.stg_payments_raw WHERE run_id = demo_run) <> 5
        OR (SELECT count(*) FROM chude02_etl.dim_student WHERE run_id = demo_run) <> 1
        OR (SELECT count(*) FROM chude02_etl.fact_payment WHERE run_id = demo_run) <> 1
        OR (SELECT count(*) FROM chude02_etl.etl_reject_log WHERE run_id = demo_run) <> 8 THEN
        RAISE EXCEPTION 'Unexpected staging, target, or reject counts';
    END IF;
    RAISE NOTICE 'PASS staging=5+5, target=1+1, rejects=8 (fixtures)';

    BEGIN
        INSERT INTO chude02_etl.dim_student (student_id, full_name, run_id, source_row_no)
        VALUES ('sv-001', 'Invalid ID', demo_run, 2);
        RAISE EXCEPTION 'Expected a student ID check violation';
    EXCEPTION WHEN check_violation THEN
        RAISE NOTICE 'PASS invalid student ID rejected';
    END;

    BEGIN
        INSERT INTO chude02_etl.fact_payment (payment_id, student_id, amount, paid_at, method, status, run_id, source_row_no)
        VALUES ('PAY_ORPHAN', 'SV000999', 10, CURRENT_TIMESTAMP, 'BANK', 'PAID', demo_run, 2);
        RAISE EXCEPTION 'Expected a foreign-key violation';
    EXCEPTION WHEN foreign_key_violation THEN
        RAISE NOTICE 'PASS orphan payment rejected';
    END;

    BEGIN
        INSERT INTO chude02_etl.fact_payment (payment_id, student_id, amount, paid_at, method, status, run_id, source_row_no)
        VALUES ('PAY001', 'SV000001', 10, CURRENT_TIMESTAMP, 'BANK', 'PAID', demo_run, 5);
        RAISE EXCEPTION 'Expected a primary-key violation';
    EXCEPTION WHEN unique_violation THEN
        RAISE NOTICE 'PASS duplicate payment key rejected';
    END;

    BEGIN
        INSERT INTO chude02_etl.fact_payment (payment_id, student_id, amount, paid_at, method, status, run_id, source_row_no)
        VALUES ('PAY_NEGATIVE', 'SV000001', -1, CURRENT_TIMESTAMP, 'BANK', 'PAID', demo_run, 3);
        RAISE EXCEPTION 'Expected an amount check violation';
    EXCEPTION WHEN check_violation THEN
        RAISE NOTICE 'PASS negative payment amount rejected';
    END;

    BEGIN
        UPDATE chude02_etl.etl_run_log
        SET status = 'SUCCESS', finished_at = CURRENT_TIMESTAMP, extracted_count = 10
        WHERE run_id = demo_run;
        RAISE EXCEPTION 'Expected a run counter check violation';
    EXCEPTION WHEN check_violation THEN
        RAISE NOTICE 'PASS inconsistent success counts rejected';
    END;
END
$test$;

UPDATE chude02_etl.etl_run_log
SET status = 'SUCCESS',
    finished_at = CURRENT_TIMESTAMP,
    extracted_count = 10,
    valid_count = 2,
    rejected_count = 8,
    inserted_count = 2
WHERE run_id = '00000000-0000-4000-8000-000000000001';

SELECT status, extracted_count, valid_count, rejected_count, inserted_count, updated_count, unchanged_count
FROM chude02_etl.etl_run_log
WHERE run_id = '00000000-0000-4000-8000-000000000001';

ROLLBACK;
