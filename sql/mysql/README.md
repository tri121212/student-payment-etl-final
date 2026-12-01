# MySQL source

Thư mục này chứa các file khởi tạo **nguồn MySQL**:

- `02_seed_payments.sql` — seed bảng nguồn `payments` (D2, Trí).

Hiện tại dữ liệu D2 nằm ở `data/raw/payments_seed.sql`; nạp thủ công khi cần.

MySQL chỉ chạy file trong `/docker-entrypoint-initdb.d` khi volume còn trống. Nếu đã `make up`, dùng:

```bash
docker compose exec -T mysql sh -c \
  'mysql -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"' \
  < data/raw/payments_seed.sql
```
