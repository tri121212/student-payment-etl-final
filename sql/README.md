# SQL

| File | Owner | Mục đích |
|---|---|---|
| [`postgresql/01_schema.sql`](postgresql/01_schema.sql) | Đức Anh | DDL target: staging, `dim_student`, `fact_payment`, reject/run log, FK, index |
| [`postgresql/02_smoke_d1.sql`](postgresql/02_smoke_d1.sql) | Đức Anh | Kiểm thử D1 bằng dữ liệu giả lập và rollback khi kết thúc |
| `02_seed_payments.sql` | Trí | Seed bảng nguồn `payments` (D2) |
| `03_verify.sql` | Đức Anh | Query kiểm chứng trùng khóa, orphan, counts, checksum |

## Target PostgreSQL

Tạo một database thử trên PostgreSQL, rồi chạy từ thư mục gốc của repo. Thay `etl_user` và `chude02_test` bằng role và database của bạn.

```sh
psql -h localhost -U etl_user -d chude02_test -v ON_ERROR_STOP=1 -f sql/postgresql/01_schema.sql
psql -h localhost -U etl_user -d chude02_test -v ON_ERROR_STOP=1 -f sql/postgresql/02_smoke_d1.sql
```

DDL tạo schema `chude02_etl` một lần. Smoke test có thể chạy lại trên schema thử đã tạo. Hai file nằm trong thư mục con `postgresql/` để tách khỏi các file SQL khởi tạo MySQL ở cấp trên.

## Khởi tạo nguồn MySQL

MySQL chỉ chạy các file trong `/docker-entrypoint-initdb.d` **khi volume còn trống**.
Khi volume đã tồn tại, có thể nạp mẫu MySQL thủ công:

```bash
docker compose exec -T mysql sh -c 'mysql -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"' < data/raw/payments_sample.sql
```

Không đặt file có PII hoặc mật khẩu trong thư mục này.
