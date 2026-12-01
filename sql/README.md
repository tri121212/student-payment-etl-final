# SQL

| File | Owner | Mục đích |
|---|---|---|
| [`postgresql/01_schema.sql`](postgresql/01_schema.sql) | Đức Anh | DDL target PostgreSQL: staging, `dim_student`, `fact_payment`, reject/run log, FK, index |
| [`postgresql/02_smoke_d1.sql`](postgresql/02_smoke_d1.sql) | Đức Anh | Kiểm thử D1 bằng dữ liệu giả lập và rollback khi kết thúc |
| `mysql/02_seed_payments.sql` | Trí | Seed bảng nguồn `payments` (D2) |
| `postgresql/03_verify.sql` | Đức Anh | Query kiểm chứng trùng khóa, orphan, counts, checksum |

## Kiến trúc SQL

- **Nguồn:** MySQL — bảng `payments`.
- **Đích:** PostgreSQL — schema `chude02_etl`.

Hai thư mục con tương ứng với hai hệ CSDL, để Docker init không lẫn file:

```text
sql/
├── mysql/          # source seed, chạy trong MySQL
└── postgresql/     # target schema + smoke test, chạy trong PostgreSQL
```

## Docker Compose

`docker compose up -d` dựng cả hai:

- `student-payment-etl-mysql` — nguồn, mount `sql/mysql`.
- `student-payment-etl-postgres` — đích, mount `sql/postgresql`.

PostgreSQL tự chạy `01_schema.sql` và `02_smoke_d1.sql` khi volume còn trống.
Kiểm tra:

```bash
make ps
make psql
```

## Chạy thủ công

Nếu volume đã tồn tại và cần apply lại schema:

```bash
docker compose exec -T postgres sh -c \
  'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' \
  < sql/postgresql/01_schema.sql
```

Nạp mẫu MySQL:

```bash
docker compose exec -T mysql sh -c \
  'mysql -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"' \
  < data/raw/payments_sample.sql
```

Không đặt file có PII hoặc mật khẩu trong thư mục này.
