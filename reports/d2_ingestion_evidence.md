# D2 evidence — Trí

**Ngày kiểm tra:** 01/12/2026
**Môi trường:** macOS, Docker 29.4.2, MySQL 8.4, Python 3.14

## 1. Sinh dữ liệu

```bash
python3 scripts/generate_data.py
```

Kết quả:

```text
students.csv: 60 rows
payments_seed.sql: 80 rows
invalid students: 7; exact duplicates: 5; conflicting duplicates: 3
invalid payments: 8; exact duplicates: 6; orphans: 4; future: 2
```

## 2. Seed MySQL nguồn

```bash
docker compose exec -T mysql sh -c \
  'mysql -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"' \
  < data/raw/payments_seed.sql
```

Kết quả kiểm tra:

```text
total = 80
invalid_amount = 3
invalid_status = 2
missing_payment_id = 1
invalid_date_rows = 2
future_date = 2
orphan_like = 4
duplicate payment_id groups = 6 (PAY000001..PAY000006)
```

## 3. Extract

```bash
PYTHONPATH=src .venv/bin/python -m etl.extract
```

Kết quả:

```text
students.csv: 60 rows
columns=['source_row_no', 'ma_sv', 'ho_ten', 'ngay_sinh', 'email', 'lop', 'cap_nhat']

payments: 80 rows
columns=['source_row_no', 'payment_id', 'student_code', 'amount', 'paid_at', 'method', 'status', 'updated_at']
```

## 4. Test

```bash
PYTHONPATH=src .venv/bin/pytest -v
```

Kết quả: `6 passed` — kiểm tra source_row_no, file thiếu, đọc bảng payments, chặn tên bảng xấu, engine MySQL, số dòng students.

## 5. Ghi chú thiết kế

- Nguồn `payments` cố ý cho phép `payment_id` trùng và `paid_at` là chuỗi để mô phỏng dữ liệu bẩn.
- Mỗi bản ghi có `source_row_no` để truy vết và dedup xác định.
- Dữ liệu giả lập, không có PII thật.
