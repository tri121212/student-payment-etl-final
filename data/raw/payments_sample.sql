-- Sample only. The full D2 seed is data/raw/payments_seed.sql.
-- Run manually:
--   docker compose exec -T mysql sh -c 'mysql -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"' < data/raw/payments_sample.sql

DROP TABLE IF EXISTS payments;

CREATE TABLE payments (
  source_row_no BIGINT NOT NULL PRIMARY KEY,
  payment_id    VARCHAR(30)   NULL,
  student_code  VARCHAR(20)   NOT NULL,
  amount        DECIMAL(12,2) NOT NULL,
  paid_at       VARCHAR(30)   NOT NULL,
  method        VARCHAR(20)   NOT NULL,
  status        VARCHAR(20)   NOT NULL,
  updated_at    DATETIME      NOT NULL,
  KEY idx_payments_payment_id (payment_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT INTO payments
  (source_row_no, payment_id, student_code, amount, paid_at, method, status, updated_at)
VALUES
  (1, 'PAY000001', 'SV000001', 1200000.00, '2026-11-20 10:15:00', 'CK', 'TT', '2026-11-20 10:20:00'),
  (2, 'PAY000002', 'SV000002', -50000.00, '2026-11-20 10:30:00', 'TM', 'TT', '2026-11-20 10:35:00'),
  (3, 'PAY000003', 'SV009999', 800000.00, '2026-11-20 11:00:00', 'MOMO', 'CHO', '2026-11-20 11:05:00'),
  (4, 'PAY000004', 'SV000001', 1200000.00, '2026-11-20 11:15:00', 'CK', 'TT', '2026-11-20 11:20:00'),
  (5, 'PAY000005', 'SV000005', 450000.00, '2026-11-20 11:30:00', 'TM', 'UNKNOWN', '2026-11-20 11:35:00');
