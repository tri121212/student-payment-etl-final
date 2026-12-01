-- PostgreSQL 16+ (tested on 16 locally and 18 in CI). Install once in the database designated for this ETL.
BEGIN;

CREATE SCHEMA chude02_etl;

CREATE TABLE chude02_etl.etl_run_log (
    run_id uuid PRIMARY KEY,
    started_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    finished_at timestamptz,
    status text NOT NULL DEFAULT 'RUNNING',
    extracted_count bigint NOT NULL DEFAULT 0,
    valid_count bigint NOT NULL DEFAULT 0,
    rejected_count bigint NOT NULL DEFAULT 0,
    inserted_count bigint NOT NULL DEFAULT 0,
    updated_count bigint NOT NULL DEFAULT 0,
    unchanged_count bigint NOT NULL DEFAULT 0,
    error_message text,
    CONSTRAINT run_status CHECK (status IN ('RUNNING', 'SUCCESS', 'FAILED')),
    CONSTRAINT run_timing CHECK (
        (status = 'RUNNING' AND finished_at IS NULL)
        OR (status IN ('SUCCESS', 'FAILED') AND finished_at IS NOT NULL AND finished_at >= started_at)
    ),
    CONSTRAINT run_nonnegative_counts CHECK (
        LEAST(extracted_count, valid_count, rejected_count, inserted_count, updated_count, unchanged_count) >= 0
    ),
    CONSTRAINT run_success_balance CHECK (
        status <> 'SUCCESS' OR (
            extracted_count = valid_count + rejected_count
            AND valid_count = inserted_count + updated_count + unchanged_count
        )
    )
);

-- Raw values are retained as JSON strings/nulls when possible, before parsing.
CREATE TABLE chude02_etl.stg_students_raw (
    run_id uuid NOT NULL REFERENCES chude02_etl.etl_run_log (run_id),
    source_row_no bigint NOT NULL CHECK (source_row_no > 0),
    raw_payload jsonb NOT NULL CHECK (jsonb_typeof(raw_payload) = 'object'),
    PRIMARY KEY (run_id, source_row_no)
);

CREATE TABLE chude02_etl.stg_payments_raw (
    run_id uuid NOT NULL REFERENCES chude02_etl.etl_run_log (run_id),
    source_row_no bigint NOT NULL CHECK (source_row_no > 0),
    raw_payload jsonb NOT NULL CHECK (jsonb_typeof(raw_payload) = 'object'),
    PRIMARY KEY (run_id, source_row_no)
);

CREATE TABLE chude02_etl.dim_student (
    student_id varchar(8) PRIMARY KEY CHECK (student_id ~ '^SV[0-9]{6}$'),
    full_name text NOT NULL CHECK (btrim(full_name) <> ''),
    dob date,
    email text,
    class_code text,
    source_updated_at timestamptz,
    run_id uuid NOT NULL REFERENCES chude02_etl.etl_run_log (run_id),
    source_row_no bigint NOT NULL CHECK (source_row_no > 0),
    loaded_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE chude02_etl.fact_payment (
    payment_id text PRIMARY KEY CHECK (btrim(payment_id) <> ''),
    student_id varchar(8) NOT NULL REFERENCES chude02_etl.dim_student (student_id),
    amount numeric(12, 2) NOT NULL CHECK (amount > 0 AND amount <> 'NaN'::numeric),
    paid_at timestamptz NOT NULL,
    method text NOT NULL CHECK (btrim(method) <> ''),
    status text NOT NULL CHECK (btrim(status) <> ''),
    source_updated_at timestamptz,
    run_id uuid NOT NULL REFERENCES chude02_etl.etl_run_log (run_id),
    source_row_no bigint NOT NULL CHECK (source_row_no > 0),
    loaded_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX fact_payment_student_id_idx ON chude02_etl.fact_payment (student_id);

CREATE TABLE chude02_etl.etl_reject_log (
    run_id uuid NOT NULL REFERENCES chude02_etl.etl_run_log (run_id),
    source_name text NOT NULL CHECK (source_name IN ('students', 'payments')),
    source_row_no bigint NOT NULL CHECK (source_row_no > 0),
    rule_code text NOT NULL CHECK (btrim(rule_code) <> ''),
    severity text NOT NULL CHECK (severity IN ('ERROR', 'WARNING')),
    error_message text NOT NULL CHECK (btrim(error_message) <> ''),
    raw_payload jsonb NOT NULL CHECK (jsonb_typeof(raw_payload) = 'object'),
    rejected_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (run_id, source_name, source_row_no)
);

COMMIT;
