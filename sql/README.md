# SQL

| File | Owner | Mục đích |
|---|---|---|
| [`postgresql/01_schema.sql`](postgresql/01_schema.sql) | Đức Anh | DDL target PostgreSQL: staging, `dim_student`, `fact_payment`, reject/run log, FK, index |
| [`postgresql/02_smoke_d1.sql`](postgresql/02_smoke_d1.sql) | Đức Anh | Kiểm thử D1 bằng dữ liệu giả lập và rollback khi kết thúc |
| `mysql/02_seed_payments.sql` | Trí | Seed bảng nguồn `payments` (D2) |
| [`postgresql/03_verify.sql`](postgresql/03_verify.sql) | Đức Anh | Đếm dòng đích, kiểm tra trùng khóa và thanh toán thiếu sinh viên, tính SHA-256 và đọc bộ đếm từng lượt ETL |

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

PostgreSQL tự chạy các file SQL trong `sql/postgresql` khi volume còn trống.
Kiểm tra:

```bash
make ps
make psql
```

## Chạy thủ công

Nếu volume đã tồn tại nhưng database đích chưa có schema `chude02_etl`, chạy DDL một lần:

```bash
docker compose exec -T postgres sh -c \
  'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' \
  < sql/postgresql/01_schema.sql
```

Chạy đối soát sau mỗi lần ETL:

```bash
docker compose exec -T postgres sh -c \
  'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' \
  < sql/postgresql/03_verify.sql
```

Với PostgreSQL cài trực tiếp, dùng `psql -v ON_ERROR_STOP=1 -f sql/postgresql/03_verify.sql` cùng thông số kết nối của bạn.

Lưu kết quả sau từng lần chạy để so sánh. SHA-256 phản ánh các trường nghiệp vụ của từng bảng đích tại thời điểm truy vấn. Sắp theo khóa và chuẩn hóa thời gian về UTC để phép so sánh độc lập với thứ tự ghi và múi giờ phiên kết nối. Bộ đếm mỗi lượt được đọc từ `etl_run_log`.

Đối với Run 1, tìm đúng `run_id` trong bảng đối soát. Kiểm tra staging **60 sinh viên + 80 thanh toán** và reject **15 + 20**. Hai cột `extracted_count_matches` và `rejected_count_matches` phải là `t` để xác nhận số dòng đã ghi khớp nhật ký. Bảng cuối thống kê reject theo nguồn, mã lỗi và mức độ. Lưu đầu ra đầy đủ của Run 1 để so với Run 2 trên cùng target.

Sau Run 2, có thể đối chiếu hai lượt theo UUID trên target đã chạy cả hai:

```bash
psql -v ON_ERROR_STOP=1 -v run_1_id="$RUN_1_ID" -v run_2_id="$RUN_2_ID" \
  -f sql/postgresql/checks/verify_run_pair.sql
```

`run_pair_matches = t` xác nhận hai lượt thành công theo đúng thứ tự, Run 2 giữ nguyên các dòng hợp lệ và kết quả reject trùng nhau theo nguồn, số dòng, mã lỗi và mức độ. Dùng kết quả `03_verify.sql` đã lưu sau từng lượt để kiểm tra riêng checksum của hai bảng đích.

Nạp mẫu MySQL:

```bash
docker compose exec -T mysql sh -c \
  'mysql -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"' \
  < data/raw/payments_sample.sql
```

Không đặt file có PII hoặc mật khẩu trong thư mục này.
