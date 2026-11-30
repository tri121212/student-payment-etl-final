# SQL

| File | Owner | Mục đích |
|---|---|---|
| `01_schema.sql` | Đức Anh | DDL target: staging, `dim_student`, `fact_payment`, reject/run log, FK, index |
| `02_seed_payments.sql` | Trí | Seed bảng nguồn `payments` (D2) |
| `03_verify.sql` | Đức Anh | Query kiểm chứng trùng khóa, orphan, counts, checksum |

## Lưu ý về Docker init

MySQL chỉ chạy các file trong `/docker-entrypoint-initdb.d` **khi volume còn trống**.
Nếu đã `docker compose up` trước khi thêm `01_schema.sql`, cần:

```bash
make reset
```

hoặc apply thủ công:

```bash
docker compose exec -T mysql sh -c 'mysql -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"' < sql/01_schema.sql
```

Không đặt file có PII hoặc mật khẩu trong thư mục này.
