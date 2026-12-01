# MySQL source

Thư mục này chứa các file khởi tạo **nguồn MySQL**:

- `02_seed_payments.sql` — seed bảng nguồn `payments` (D2, Trí).

Hiện tại chỉ có dữ liệu mẫu ở `data/raw/payments_sample.sql`; nạp thủ công khi cần.

MySQL chỉ chạy file trong `/docker-entrypoint-initdb.d` khi volume còn trống. Nếu đã `make up`, dùng:

```bash
docker compose exec -T mysql sh -c \
  'mysql -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"' \
  < data/raw/payments_sample.sql
```
