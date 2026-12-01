# Dữ liệu nguồn

Chỉ chứa **dữ liệu giả lập**. Không commit dữ liệu sinh viên thật.

| File | Mô tả |
|---|---|
| `students_sample.csv` | 5 dòng mẫu D1 |
| `payments_sample.sql` | 5 dòng mẫu D1 cho bảng nguồn `payments` |
| `students.csv` | 60 dòng D2: 45 valid, 7 lỗi, 5 trùng tuyệt đối, 3 trùng xung đột |
| `payments_seed.sql` | 80 dòng D2: 60 valid, 8 lỗi, 6 trùng, 4 orphan, 2 ngày tương lai |

## Sinh lại dữ liệu D2

```bash
python3 scripts/generate_data.py
```

Generator dùng dữ liệu giả lập, seed cố định, không cần mạng.

## Nạp nguồn MySQL

```bash
docker compose exec -T mysql sh -c \
  'mysql -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"' \
  < data/raw/payments_seed.sql
```

`payments_seed.sql` drop và tạo lại bảng nguồn `payments`; chỉ dùng cho môi trường local/demo.
