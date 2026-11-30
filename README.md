# Student Payment ETL

ETL pipeline tích hợp **hồ sơ sinh viên (CSV)** và **thanh toán (MySQL)** thành một cơ sở dữ liệu tổng hợp, có kiểm tra chất lượng và chạy lại an toàn.

> **Trạng thái:** D1 — scaffold repo, Docker MySQL và tài liệu kickoff.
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
5. Nạp vào `dim_student` và `fact_payment` theo cách **idempotent**.
6. Chứng minh chạy lần 2 không tạo thêm bản ghi trùng.

---

## 2. Kiến trúc dự kiến

```text
CSV sinh viên ─┐
               ├─→ Extract → Staging → Validate → Normalize → Dedup
MySQL payments ┘                                      │
                                                      ├─→ etl_reject_log
                                                      └─→ Load transaction
                                                             ↓
                                              dim_student + fact_payment
                                                             ↓
                                              etl_run_log + đối soát
```

---

## 3. Quick start — 3 bước

### Bước 1 — Tạo file môi trường

```bash
cp .env.example .env
```

Mở `.env` và đổi mật khẩu local nếu cần. **Không commit `.env`.**

### Bước 2 — Dựng MySQL

```bash
docker compose up -d
docker compose ps
```

Chờ đến khi container `student-payment-etl-mysql` có trạng thái `healthy`.

### Bước 3 — Cài Python dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Kiểm tra kết nối MySQL:

```bash
docker compose exec mysql sh -c 'mysqladmin ping -h 127.0.0.1 -u"$MYSQL_USER" -p"$MYSQL_PASSWORD"'
```

> Nếu dùng `make`, có thể chạy nhanh: `make up`, `make ps`, `make logs`, `make down`.

---

## 4. Cấu trúc repo

```text
.
├── data/raw/               # Dữ liệu mẫu; dữ liệu thật không commit
├── docs/                   # Contract, mapping, DQ rules, kickoff, board
├── reports/                # Evidence từng lần chạy (D5, D7)
├── sql/                    # DDL target + seed source (Đức Anh/Trí)
├── src/etl/                # Package ETL Python
├── tests/                  # Unit/integration tests
├── docker-compose.yml      # MySQL 8.4 local
├── Makefile                # Lệnh dev nhanh
├── requirements.txt
└── README.md
```

---

## 5. Trạng thái D1

- [x] Tạo repo, README, `.gitignore`, `.env.example`, `requirements.txt`
- [x] `docker-compose.yml` MySQL 8.4 + healthcheck
- [x] Cấu trúc thư mục `src/etl`, `sql`, `docs`, `tests`, `data/raw`
- [x] 5 dòng mẫu mỗi nguồn để smoke test
- [x] Kickoff notes + interface contract + project board mirror
- [ ] Data contract v1 — Đạo
- [ ] Target schema v1 — Đức Anh
- [ ] Xác nhận 3 người trong chat

Chi tiết: [`docs/d1_kickoff.md`](docs/d1_kickoff.md)
Bằng chứng chạy D1: [`reports/d1_evidence.md`](reports/d1_evidence.md)

---

## 6. Quy ước dữ liệu đang chờ chốt

| Trường | Quy ước đề xuất |
|---|---|
| `student_id` | `SV` + 6 chữ số, regex `^SV\d{6}$` |
| `dob` | ISO `YYYY-MM-DD`; ưu tiên parse `dd/mm/yyyy` |
| `payment_id` | Trim + uppercase, giữ nguyên số |
| `amount` | `DECIMAL(12,2)`, VND, > 0 |
| `status` | `SUCCESS`, `PENDING`, `FAILED`, `CANCELLED` |
| `method` | `BANK_TRANSFER`, `CASH`, `EWALLET`, `OTHER` |
| Khóa target | `dim_student.student_id`, `fact_payment.payment_id` |

---

## 7. An toàn dữ liệu

- Chỉ dùng dữ liệu giả lập; không commit dữ liệu sinh viên thật.
- Không commit `.env`, token, mật khẩu, file dump có PII.
- Repo đang public — kiểm tra kỹ trước khi push.
- Xem thêm `docs/d1_kickoff.md` mục “Privacy”.

---

## 8. Lệnh hữu ích

```bash
make config    # kiểm tra docker compose config
make up        # dựng MySQL
make ps        # trạng thái container
make logs      # log MySQL
make down      # dừng container (giữ volume)
make reset     # xóa volume và dựng lại (cẩn thận: mất dữ liệu local)
```
