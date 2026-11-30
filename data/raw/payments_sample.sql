-- Sample only. The source payments schema will be finalized in D2.
-- Run manually if you want 5 sample source rows:
--   docker compose exec -T mysql sh -c 'mysql -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"' < data/raw/payments_sample.sql

CREATE TABLE IF NOT EXISTS payments (
  payment_id    VARCHAR(30)   NOT NULL,
  student_code  VARCHAR(20)   NOT NULL,
  amount        DECIMAL(12,2) NOT NULL,
  paid_at       DATETIME      NOT NULL,
  method        VARCHAR(20)   NOT NULL,
  status        VARCHAR(20)   NOT NULL,
  updated_at    DATETIME      NOT NULL,
  PRIMARY KEY (payment_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT IGNORE INTO payments
  (payment_id, student_code, amount, paid_at, method, status, updated_at)
VALUES
  ('PAY000001', 'SV000001', 1200000.00, '2026-11-20 10:15:00', 'CK', 'TT', '2026-11-20 10:20:00'),
  ('PAY000002', 'SV000002', -50000.00, '2026-11-20 10:30:00', 'TM', 'TT', '2026-11-20 10:35:00'),
  ('PAY000003', 'SV009999', 800000.00, '2026-11-20 11:00:00', 'MOMO', 'CHO', '2026-11-20 11:05:00'),
  ('PAY000004', 'sv-001', 1200000.00, '2026-11-20 11:15:00', 'CK', 'TT', '2026-11-20 11:20:00'),
  ('PAY000005', 'SV000005', 450000.00, '2026-11-20 11:30:00', 'TM', 'UNKNOWN', '2026-11-20 11:35:00');
