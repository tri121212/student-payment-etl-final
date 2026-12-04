# Student Payment ETL

ETL pipeline tích hợp **hồ sơ sinh viên (CSV)** và **thanh toán (MySQL)** thành một **PostgreSQL target** tổng hợp, có kiểm tra chất lượng và chạy lại an toàn.

> **Trạng thái:** Pipeline đã tích hợp; hai lượt chạy có đối soát. Bản sửa giữ Decimal đã được kiểm thử end-to-end trên database riêng; xem `reports/d6_post_decimal_verification.md`.
> **Nhóm:** Trí · Đạo · Đức Anh
> **Mục tiêu:** đồ án Nhập môn Tích hợp Hệ thống + portfolio cạnh tranh học bổng.

---

## 1. Bài toán

Hai hệ thống nguồn đang tách rời:

- `students.csv`: hồ sơ sinh viên, mã sinh viên và ngày tháng chưa đồng nhất.
- `payments` (MySQL): giao dịch thanh toán, mã sinh viên có thể khác định dạng.

Pipeline sẽ:

1. Extract dữ liệu từ cả hai nguồn.
2. Chuẩn hóa `student_id`, ngày, email, tiền, trạng thái.
3. Phát hiện và xử lý bản ghi sai/trùng.
4. Ghi nhật ký bản ghi bị loại.
5. Nạp vào PostgreSQL `dim_student` và `fact_payment` theo cách **idempotent**.
6. Chứng minh chạy lần 2 không tạo thêm bản ghi trùng.

---

## 2. Kiến trúc

```text
CSV sinh viên ─┐
               ├─→ Extract → Staging → Validate → Normalize → Dedup
MySQL payments ┘                                      │
                                                      ├─→ etl_reject_log
                                                      └─→ Load transaction
                                                             ↓
                                              PostgreSQL target (chude02_etl)
                                              dim_student + fact_payment
                                                             ↓
                                              etl_run_log + đối soát
```

**Nguồn:** MySQL `payments` + CSV.
**Đích:** PostgreSQL schema `chude02_etl`.

---

## 3. Quick start — 3 bước

### Bước 1 — Tạo file môi trường

```bash
cp .env.example .env
```

Mở `.env` và đổi mật khẩu local nếu cần. **Không commit `.env`.**

### Bước 2 — Dựng MySQL nguồn + PostgreSQL đích

```bash
docker compose up -d
docker compose ps
```

Chờ đến khi cả hai container có trạng thái `healthy`:

- `student-payment-etl-mysql`
- `student-payment-etl-postgres` — PostgreSQL 16 target, host port `55432` để tránh trùng PostgreSQL local (CI kiểm tra thêm PostgreSQL 18).

### Bước 3 — Cài Python dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Kiểm tra kết nối:

```bash
# MySQL nguồn
docker compose exec mysql sh -c 'mysqladmin ping -h 127.0.0.1 -u"$MYSQL_USER" -p"$MYSQL_PASSWORD"'

# PostgreSQL đích
docker compose exec postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "\dn"'
```

Hoặc dùng `make psql` để mở psql trong container đích.

---

## 4. Cấu trúc repo

```text
.
├── data/raw/               # Dữ liệu mẫu; dữ liệu thật không commit
├── docs/                   # Contract, mapping, DQ rules, kickoff, board
├── reports/                # Evidence từng lần chạy (D5, D7)
├── scripts/                # Generator dữ liệu nguồn D2
├── sql/
│   ├── mysql/              # Seed nguồn MySQL
│   └── postgresql/         # Schema + smoke test target PostgreSQL
├── src/etl/                # Package ETL Python
├── tests/                  # Unit/integration tests
├── docker-compose.yml      # MySQL 8.4 nguồn + PostgreSQL 16 đích
├── Makefile                # Lệnh dev nhanh
├── requirements.txt
└── README.md
```

---

## 5. Trạng thái D1

- [x] Tạo repo, README, `.gitignore`, `.env.example`, `requirements.txt`
- [x] `docker-compose.yml` MySQL 8.4 nguồn + PostgreSQL 16 đích + healthcheck
- [x] Cấu trúc thư mục `src/etl`, `sql/mysql`, `sql/postgresql`, `docs`, `tests`, `data/raw`
- [x] 5 dòng mẫu mỗi nguồn để smoke test
- [x] Kickoff notes + interface contract + project board mirror
- [x] Target schema v1 — Đức Anh, `sql/postgresql/01_schema.sql`
- [x] Data contract v1 — Đạo (đã có trong repo; các quy tắc đề xuất vẫn cần nhóm xác nhận)
- [ ] Xác nhận 3 người trong chat

Chi tiết: [`docs/d1_kickoff.md`](docs/d1_kickoff.md)
Bằng chứng chạy D1: [`reports/d1_evidence.md`](reports/d1_evidence.md)

### D2 — Dữ liệu nguồn & extract

- [x] Sinh `students.csv` 60 dòng + `payments_seed.sql` 80 dòng
- [x] Seed MySQL nguồn, kiểm tra 80 dòng và 6 nhóm trùng
- [x] `src/etl/extract.py` đọc CSV + MySQL, giữ `source_row_no`
- [x] Test extract cơ bản
- [x] Data profile + test matrix — Đạo
- [x] Đối soát schema đích — Đức Anh, `sql/postgresql/03_verify.sql`

Bằng chứng D2: [`reports/d2_ingestion_evidence.md`](reports/d2_ingestion_evidence.md)

### D4 — Load PostgreSQL

CLI có thể gọi `etl.load.load_batch(engine, raw_students, raw_payments, valid_students, valid_payments, run_id, rejected_students=..., rejected_payments=...)`.
`engine` là SQLAlchemy engine của PostgreSQL. DataFrame hợp lệ đến từ bước Transform,
giữ `source_row_no` của nguồn, dùng `Decimal` cho số tiền và timestamp có múi giờ.
Các DataFrame reject dùng `source_row_no`, `rule_code`, `severity` và có thể truyền `error_message`.
Mỗi dòng thô phải có đúng một kết quả hợp lệ hoặc bị loại. Hàm lưu nhật ký reject từ payload gốc.

Load upsert sinh viên trước thanh toán, trả về UUID và số dòng chèn, cập nhật, giữ nguyên cho hai bảng.
Khóa đã có chỉ nhận bản cập nhật nguồn có timestamp mới hơn. Với thanh toán, chỉ trạng thái được cập nhật.
Khi lỗi, PostgreSQL rollback staging, reject và bảng đích. Nhật ký lượt chạy giữ trạng thái `FAILED`.
### CLI tích hợp

Sau khi cấu hình `.env`, chạy `make up` và `make seed` trên dữ liệu demo:

```bash
PYTHONPATH=src python -m etl.cli run --dry-run
PYTHONPATH=src python -m etl.cli run --full
```

`--dry-run` extract, chuẩn hóa, kiểm tra và in thống kê JSON, không ghi target.
`--full` ghi staging, reject log và target PostgreSQL; khi tỷ lệ reject vượt
30%, lệnh dừng trước khi ghi. Cả hai trả exit code 2 nếu quality gate không đạt
và 1 nếu có lỗi. `--students-csv PATH` chọn file CSV nguồn khác. Mỗi lượt có
`run_id`; ở `--full`, ID này được ghi vào `etl_run_log`.

---

## 6. Quy ước dữ liệu đang chờ chốt

| Trường | Quy ước đề xuất |
|---|---|
| `student_id` | `SV` + 6 chữ số, regex `^SV\d{6}$` |
| `dob` | ISO `YYYY-MM-DD`; ưu tiên parse `dd/mm/yyyy` |
| `payment_id` | Trim + uppercase, giữ nguyên số |
| `amount` | `NUMERIC(12,2)`, VND, > 0 |
| `status` | `SUCCESS`, `PENDING`, `FAILED`, `CANCELLED` |
| `method` | `BANK_TRANSFER`, `CASH`, `EWALLET`, `OTHER` |
| Khóa target | `dim_student.student_id`, `fact_payment.payment_id` |
| Target DB | PostgreSQL, schema `chude02_etl` |

---

## 7. An toàn dữ liệu

- Chỉ dùng dữ liệu giả lập; không commit dữ liệu sinh viên thật.
- Không commit `.env`, token, mật khẩu, file dump có PII.
- Repo đang public — kiểm tra kỹ trước khi push.
- Xem thêm `docs/d1_kickoff.md` mục “Privacy”.

---

## 8. Lệnh hữu ích

```bash
make config        # kiểm tra docker compose config
make up            # dựng MySQL nguồn + PostgreSQL đích
make ps            # trạng thái container
make logs          # log cả hai
make logs-mysql    # log MySQL
make logs-postgres # log PostgreSQL
make psql          # mở psql trong target
make generate      # sinh lại students.csv + payments_seed.sql
make seed          # nạp payments_seed.sql vào MySQL nguồn
make down          # dừng container (giữ volume)
make reset         # xóa volume và dựng lại (cẩn thận: mất dữ liệu local)
```
