# D1 evidence — Trí

**Ngày kiểm tra:** 30/11/2026
**Môi trường:** macOS, Docker 29.4.2, Docker Compose v5.1.3, Python 3.14.0

## 1. Docker Compose config

```bash
make config
# hoặc: docker compose config
```

Kết quả: hợp lệ, service `mysql` dùng image `mysql:8.4`, healthcheck được khai báo.

## 2. MySQL container

```bash
docker compose ps
```

Kết quả:

```text
NAME                        IMAGE       STATUS
student-payment-etl-mysql   mysql:8.4   Up (healthy)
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

## 5. Kết luận

Trí đã hoàn thành phần D1:

- [x] Repo scaffold
- [x] README 3 bước
- [x] `.gitignore`, `.env.example`, `requirements.txt`
- [x] Docker Compose MySQL 8.4 + healthcheck
- [x] 5 dòng mẫu mỗi nguồn
- [x] Kickoff notes + interface contract
- [x] Project board mirror

Còn lại của Gate G1: data contract v1 (Đạo), schema v1 (Đức Anh), xác nhận 3 người.
