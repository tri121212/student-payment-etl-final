# D1 evidence — Trí

**Ngày kiểm tra:** 01/12/2026
**Môi trường:** macOS, Docker 29.4.2, Docker Compose v5.1.3, Python 3.14.0

## 1. Docker Compose config

```bash
make config
# hoặc: docker compose config
```

Kết quả: hợp lệ, service `mysql` dùng image `mysql:8.4`, service `postgres` dùng image `postgres:16` (CI kiểm tra thêm PostgreSQL 18), cả hai có healthcheck.

## 2. MySQL + PostgreSQL containers

```bash
docker compose ps
```

Kết quả:

```text
NAME                          IMAGE         STATUS
student-payment-etl-mysql     mysql:8.4     Up (healthy)
student-payment-etl-postgres  postgres:16   Up (healthy)
```

## 3. Sample payments

```bash
docker compose exec -T mysql sh -c \
  'mysql -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"' \
  < data/raw/payments_sample.sql
```

Kết quả:

```text
payments_count
5
```

5 dòng mẫu đã nạp vào bảng nguồn `payments` trong database `integrated_db`.

## 4. Sample students

`data/raw/students_sample.csv` có 5 dòng, gồm:

- 1 dòng ID có khoảng trắng/dấu gạch (` sv-001 `)
- 1 dòng ngày ISO
- 1 dòng ID sai (`SV_12A`) + ngày sai (`31/02/2004`)
- 1 dòng email sai (`dung@`)
- 1 dòng thiếu lớp

## 5. PostgreSQL target schema

Khi volume còn trống, Docker tự chạy `01_schema.sql` và `02_smoke_d1.sql`. Kiểm tra schema:

```bash
docker compose exec -T postgres sh -c \
  'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "\dt chude02_etl.*"'
```

Sau đó chạy lại smoke test:

```bash
docker compose exec -T postgres sh -c \
  'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' \
  < sql/postgresql/02_smoke_d1.sql
```

Kết quả smoke test:

```text
PASS staging=5+5, target=1+1, rejects=8 (fixtures)
PASS invalid student ID rejected
PASS orphan payment rejected
PASS duplicate payment key rejected
PASS negative payment amount rejected
PASS inconsistent success counts rejected
ROLLBACK
```

Schema `chude02_etl` và các bảng `dim_student`, `fact_payment`, `etl_run_log`, `etl_reject_log` đã được tạo và kiểm tra.

## 6. Kết luận

Trí đã hoàn thành phần D1:

- [x] Repo scaffold
- [x] README 3 bước
- [x] `.gitignore`, `.env.example`, `requirements.txt`
- [x] Docker Compose MySQL 8.4 nguồn + PostgreSQL 16 đích + healthcheck
- [x] 5 dòng mẫu mỗi nguồn
- [x] Kickoff notes + interface contract
- [x] Project board mirror
- [x] PostgreSQL target schema v1 (Đức Anh)

Còn lại của Gate G1: data contract v1 (Đạo), xác nhận 11 quyết định (cả nhóm).
