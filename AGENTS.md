# AGENTS.md — Bàn giao dự án Student Payment ETL

> **Cập nhật:** 2026-12-01 17:10 (Asia/Saigon)
> **Repo:** https://github.com/tri121212/student-payment-etl-final
> **Nhánh chính:** `main`
> **Commit bàn giao:** `1ae77c5`
> **Trạng thái:** Pipeline đã tích hợp. Bằng chứng Run 1 và Run 2 của nhóm có trong `reports/`. Track C đã kiểm chứng sao lưu và khôi phục bộ demo. Xem `docs/d7_backup.md`.
> **Đọc file này trước khi sửa code.** Nếu tài liệu và code khác nhau, ưu tiên code thực tế và cập nhật lại file này.

---

## 0. Quy tắc nhanh cho agent

1. Đọc `README.md`, `docs/d1_kickoff.md`, `sql/postgresql/01_schema.sql` và file này trước khi làm.
2. Không commit `.env`, token, mật khẩu, dữ liệu sinh viên thật hoặc PII.
3. Không push thẳng `main`; tạo nhánh `feat/...`, `fix/...`, `docs/...` rồi merge sau khi kiểm tra.
4. Không sửa tay `data/raw/students.csv` hoặc `data/raw/payments_seed.sql`; chạy `python3 scripts/generate_data.py`.
5. Không đổi schema, contract hoặc rule DQ mà không báo người sở hữu tương ứng.
6. Trước khi báo xong: chạy test, ruff, `docker compose config` và kiểm tra `git diff`.
7. Không tuyên bố “đã chạy 2 lần không trùng” khi chưa thực sự chạy run 1/run 2 trên target.

---

## 1. Mục tiêu và nghiệp vụ

### 1.1. Bối cảnh

Đây là đồ án môn **Nhập môn Tích hợp Hệ thống**, chủ đề 02:

> Xây dựng quy trình ETL để đồng bộ và chuẩn hóa dữ liệu.

Hai hệ thống nguồn đang tách rời:

- **Hồ sơ sinh viên:** file CSV, mã sinh viên và ngày tháng chưa đồng nhất.
- **Thanh toán:** bảng MySQL, mã sinh viên có thể khác định dạng, dữ liệu có thể bẩn/trùng.

Mục tiêu nghiệp vụ là tạo một **nguồn dữ liệu tổng hợp đáng tin cậy** để trả lời:

- Sinh viên nào đã thanh toán?
- Bản ghi nào bị sai định dạng, thiếu thông tin hoặc trùng?
- Khi chạy lại pipeline, có tạo thêm bản ghi trùng không?

### 1.2. Mục tiêu kỹ thuật

1. Extract dữ liệu từ CSV và MySQL.
2. Chuẩn hóa `student_id`, ngày, email, tiền, method/status.
3. Validate và ghi nhật ký bản ghi bị loại.
4. Phát hiện trùng lặp và xử lý xung đột một cách xác định.
5. Load vào PostgreSQL target theo hướng **idempotent**.
6. Chứng minh chạy lần 2 không tạo thêm bản ghi trùng.
7. So sánh ETL script với công cụ on-prem/cloud trong báo cáo.

### 1.3. Mục tiêu học bổng

Ngoài việc “qua môn”, dự án hướng tới portfolio cạnh tranh học bổng. Ba con số cần chứng minh:

- **140 → 105:** 140 bản ghi thô, 105 bản ghi sạch vào target.
- **35:** 35 bản ghi sai/trùng bị chặn, có mã lỗi.
- **0:** 0 bản ghi trùng sau 2 lần chạy; lần 2 `inserted = 0`.

---

## 2. Kiến trúc và công nghệ

### 2.1. Luồng dữ liệu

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

**Nguồn:** CSV `students.csv` + MySQL bảng `payments`.
**Đích:** PostgreSQL schema `chude02_etl`.

### 2.2. Công nghệ

| Thành phần | Công nghệ |
|---|---|
| Ngôn ngữ | Python 3.12–3.14 (local đang dùng 3.14) |
| Xử lý dữ liệu | pandas |
| Kết nối DB | SQLAlchemy 2.x, PyMySQL, psycopg 3 |
| Nguồn | MySQL 8.4 (Docker) |
| Target | PostgreSQL 16 (local Docker), PostgreSQL 18 (CI) |
| Test | pytest |
| Lint/format | ruff |
| CI | GitHub Actions |
| Container | Docker Compose |

### 2.3. Hạ tầng local

- MySQL source: `student-payment-etl-mysql`, host port `3306`.
- PostgreSQL target: `student-payment-etl-postgres`, host port `55432` (tránh trùng PostgreSQL local).
- Database nguồn: `integrated_db`.
- Database đích: `chude02`.
- Schema đích: `chude02_etl`.

Không ghi mật khẩu thật vào repo. `.env.example` chỉ chứa placeholder; `.env` là file local, đã bị ignore.

### 2.4. Target schema hiện tại

| Bảng | Vai trò | Ghi chú |
|---|---|---|
| `etl_run_log` | Log mỗi lần chạy | `run_id uuid` PK; counts; status `RUNNING/SUCCESS/FAILED`; ràng buộc cân bằng counts |
| `stg_students_raw` | Staging thô sinh viên | `run_id + source_row_no` PK; `raw_payload jsonb` |
| `stg_payments_raw` | Staging thô thanh toán | `run_id + source_row_no` PK; `raw_payload jsonb` |
| `dim_student` | Chiều sinh viên | `student_id` PK, regex `^SV[0-9]{6}$` |
| `fact_payment` | Giao dịch thanh toán | `payment_id` PK; FK `student_id`; `amount > 0` |
| `etl_reject_log` | Bản ghi bị loại | `run_id + source_name + source_row_no` PK; `rule_code`, `severity`, `raw_payload` |

Xem DDL đầy đủ tại [`sql/postgresql/01_schema.sql`](sql/postgresql/01_schema.sql).

---

## 3. Cấu trúc mã nguồn

```text
student-payment-etl-final/
├── .github/workflows/ci.yml       # CI: lint, test, gitleaks, MySQL, PostgreSQL
├── data/raw/
│   ├── students_sample.csv        # 5 dòng mẫu D1
│   ├── payments_sample.sql        # 5 dòng mẫu D1
│   ├── students.csv               # 60 dòng D2
│   └── payments_seed.sql          # 80 dòng D2
├── docs/
│   ├── README.md                  # Danh mục tài liệu + owner
│   ├── d1_kickoff.md              # Quyết định, interface, Gate G1
│   └── project_board.md           # Mirror task board D1–D2
├── reports/
│   ├── d1_evidence.md             # Bằng chứng D1
│   └── d2_ingestion_evidence.md   # Bằng chứng D2
├── scripts/
│   └── generate_data.py           # Sinh dữ liệu D2 deterministic
├── sql/
│   ├── README.md
│   ├── mysql/README.md            # Nguồn MySQL
│   └── postgresql/
│       ├── 01_schema.sql          # DDL target
│       ├── 02_smoke_d1.sql        # Smoke test D1
│       └── 03_verify.sql          # Đối soát, SHA-256, duplicate/orphan
├── src/etl/
│   ├── __init__.py
│   ├── extract.py                 # Extract CSV + MySQL
│   └── load.py                    # Staging + Load PostgreSQL D3
├── tests/
│   ├── test_extract.py
│   └── test_load.py
├── docker-compose.yml             # MySQL 8.4 + PostgreSQL 16
├── Makefile
├── requirements.txt
├── .env.example
├── README.md
└── AGENTS.md                      # File bàn giao này
```

### 3.1. File dự kiến nhưng **chưa tồn tại**

Các file sau được nhắc trong kế hoạch nhưng chưa có trong repo:

- `docs/data_contract.md` — Đạo
- `docs/mapping.md` — Đạo
- `docs/dq_rules.md` — Đạo
- `docs/schema.md` — Đức Anh
- `docs/data_profile.md` — Đạo
- `docs/test_matrix.md` — Đạo
- `src/etl/transform.py`
- `src/etl/validate.py`
- `src/etl/dedup.py`
- `src/etl/cli.py`
- `src/etl/logging.py`
- `tests/test_transform.py`
- `tests/test_validate.py`

Không được giả định các file này đã có.

---

## 4. Các chức năng đã hoàn thành

### 4.1. D1 — Hạ tầng và schema

- [x] Repo scaffold, README, `.gitignore`, `.env.example`, `requirements.txt`.
- [x] Docker Compose MySQL 8.4 nguồn + PostgreSQL 16 đích + healthcheck.
- [x] PostgreSQL target schema v1: staging, dim, fact, run log, reject log, FK, index.
- [x] Smoke test D1: invalid ID, orphan payment, duplicate key, negative amount, run counter balance.
- [x] `03_verify.sql`: counts, duplicate keys, orphan payments, SHA-256 business snapshot, run counters.
- [x] GitHub Actions CI: lint, test matrix 3.12–3.14, gitleaks, MySQL job, PostgreSQL job.
- [x] Tài liệu kickoff, interface contract, project board mirror, evidence D1.

### 4.2. D2 — Dữ liệu nguồn và extract

- [x] Generator deterministic: `scripts/generate_data.py`.
- [x] `students.csv` 60 dòng:
  - 45 valid
  - 7 lỗi định dạng
  - 5 trùng tuyệt đối
  - 3 trùng xung đột
- [x] `payments_seed.sql` 80 dòng:
  - 60 valid
  - 8 lỗi
  - 6 trùng tuyệt đối
  - 4 orphan
  - 2 ngày tương lai
- [x] Bảng nguồn `payments` cho phép `payment_id` NULL/trùng và `paid_at` là chuỗi để mô phỏng dữ liệu bẩn.
- [x] `src/etl/extract.py`:
  - `extract_students()` đọc CSV, giữ `source_row_no`.
  - `extract_payments()` đọc MySQL, giữ `source_row_no`.
  - `build_mysql_engine()` dùng biến môi trường.
  - CLI `python -m etl.extract`.
- [x] 6 test extract pass.
- [x] Evidence D2.

### 4.3. Trạng thái Git/CI tại bàn giao

- `main` sạch, khớp `origin/main`.
- Commit gần nhất: `1ae77c5` — merge D2 PostgreSQL verification.
- CI run #9 trên `main`: success.
- Default branch GitHub: `main`.

---

## 5. Công việc đang thực hiện dở

### 5.1. D3 — Transform, validate, dedup, load skeleton

Load D3 nằm ở `src/etl/load.py` và có test tại `tests/test_load.py`. `load_batch` nhận dữ liệu thô và hợp lệ, ghi staging rồi nạp sinh viên trước thanh toán. Cần tích hợp với Transform và CLI.

- `transform_students` / `transform_payments` theo interface trong `docs/d1_kickoff.md`.
- Chuẩn hóa:
  - `student_id` → `SV` + 6 chữ số.
  - Ngày → ISO; ưu tiên `dd/mm/yyyy`.
  - Email lowercase/trim.
  - Amount → `Decimal`/`NUMERIC`.
  - Method/status → vocabulary chung.
- `validate.py` + `etl_reject_log`; mỗi bản ghi lỗi có một mã chính.
- Dedup xác định:
  - Trùng tuyệt đối.
  - Trùng khóa, khác dữ liệu.
  - Cùng timestamp khác hash → quarantine.
- `cli.py` orchestrator.

### 5.2. Tài liệu Gate G1/G2

- [ ] `data_contract.md`
- [ ] `mapping.md`
- [ ] `dq_rules.md`
- [ ] `schema.md`
- [ ] `data_profile.md`
- [ ] `test_matrix.md`
- [ ] 11 quyết định trong `docs/d1_kickoff.md` được cả nhóm xác nhận.

### 5.3. D4–D5

Load D4 ghi staging, reject và bảng đích trong cùng transaction. Load chỉ nhận đầu vào đã phân loại ở Transform. Sinh viên cập nhật theo SCD1 khi có timestamp mới hơn. Thanh toán đã có khóa chỉ cập nhật trạng thái. Run log ghi riêng số dòng chèn, cập nhật và giữ nguyên.

- [ ] Full pipeline 140 bản ghi.
- [ ] Quality gate (reject > 30% thì dừng).
- [ ] Run 1 baseline: 105 valid / 35 reject / 0 duplicate / 0 orphan.
- [ ] Lưu evidence `reports/`.

---

## 6. Những lỗi / khoảng trống chưa xử lý

### P0 — Chặn tiến độ

1. **Chưa có ETL end-to-end.** Extract và Load D3 đã có. Còn Transform, Validate, Dedup và CLI.
2. **Chưa chạy run 1/run 2.** Chưa có bằng chứng `inserted = 0`; đây là yêu cầu bắt buộc của đề.
3. **Chưa có data contract/DQ rules.** Chưa thể chốt hành vi reject và mapping.

### P1 — Cần xử lý trước khi load

4. **Schema v1 chưa có `row_hash`.** Nếu load dùng SCD1/so sánh thay đổi, cần bổ sung cột này (hoặc cơ chế tương đương) và thống nhất với Đức Anh.
5. **`dim_student.dob`, `email`, `class_code` đang nullable.** Business rule yêu cầu các trường này; validator phải chặn trước khi load.
6. **`fact_payment.status`/`method` chỉ check non-empty**, chưa phải enum. Validator phải map/kiểm tra vocabulary.
7. **Nguồn `payments` cố ý bẩn:** `payment_id` có thể NULL/trùng, `paid_at` là chuỗi. Không được load thẳng; phải qua transform/dedup.
8. **CI MySQL job chỉ nạp 5 dòng mẫu**, chưa nạp full 80 dòng `payments_seed.sql`. Cần bổ sung test full seed (hoặc một job riêng).
9. **Chưa có unique/index cho email**; hiện chỉ `student_id` là khóa. Không tự thêm unique email nếu chưa chốt nghiệp vụ.

### P2 — Vệ sinh kỹ thuật

10. `README.md` vẫn ghi trạng thái D1 ở phần đầu; `docs/project_board.md` tiêu đề “D1 mirror” dù đã có D2.
11. `.env.example` có `SOURCE_MYSQL_DATABASE` nhưng code hiện chưa dùng biến này.
12. `sql/postgresql/01_schema.sql` dùng `CREATE SCHEMA` không có `IF NOT EXISTS`; chạy lại sẽ lỗi. Đây là DDL one-time, đã ghi trong `sql/README.md`, nhưng nên cải thiện sau.
13. `payments_seed.sql` có `DROP TABLE` — chỉ dùng local/demo; không chạy trên môi trường có dữ liệu thật.
14. Local dùng PostgreSQL 16, CI dùng PostgreSQL 18; schema đã test cả hai nhưng cần giữ ý thức về version drift.
15. `ruff` không nằm trong `requirements.txt`; CI cài riêng. Local cần cài thêm nếu muốn chạy lint.

> **Không có lỗi runtime đã biết trong extractor hiện tại.** 6 test extract pass; ruff pass; `docker compose config` pass.

---

## 7. Các quyết định kỹ thuật đã thống nhất

| # | Quyết định | Trạng thái |
|---|---|---|
| 1 | MySQL là **nguồn**, PostgreSQL là **đích**; schema `chude02_etl` | Đã chốt |
| 2 | `student_id` chuẩn `SV` + 6 chữ số, regex `^SV\d{6}$` | Đề xuất, đang dùng trong generator/schema |
| 3 | `payment_id` là khóa nghiệp vụ thanh toán; trim + uppercase | Đề xuất |
| 4 | Mỗi bản ghi có `source_row_no` để truy vết/dedup xác định | Đã dùng |
| 5 | SCD1 cho sinh viên; `source_updated_at` mới hơn thắng | Đề xuất |
| 6 | Payment: insert + update status; `amount`/`paid_at` bất biến | Đề xuất |
| 7 | Trùng cùng timestamp khác dữ liệu → quarantine, không tự chọn | Đề xuất |
| 8 | Reject log có `run_id`, `source_name`, `source_row_no`, `rule_code`, `severity`, `raw_payload` | Đã có schema |
| 9 | Quality gate: reject > 30% thì dừng load | Đề xuất, chưa code |
| 10 | Idempotency: PK/unique + upsert + transaction + run log | Đã có schema, chưa code load |
| 11 | Ngày: ưu tiên `dd/mm/yyyy`, hỗ trợ ISO, ngày mơ hồ ghi warning | Đề xuất |
| 12 | Tiền dùng `NUMERIC(12,2)`/`Decimal`, không dùng float | Đã có schema |
| 13 | Local PostgreSQL host port `55432`; MySQL `3306` | Đã dùng |
| 14 | Main là nhánh chính; thay đổi qua branch, không push thẳng main | Đã thống nhất |
| 15 | CI phải xanh trước khi merge | Đã dùng |

**Quan trọng:** các mục “Đề xuất” chưa được cả nhóm xác nhận chính thức trong chat/Notion. Không được coi là bất biến nếu chưa có biên bản.

---

## 8. Yêu cầu và quy tắc phát triển

### 8.1. Quy trình Git

- `main` là nhánh chính, phải luôn chạy được.
- Tạo nhánh:
  - `feat/...` cho tính năng
  - `fix/...` cho bug
  - `docs/...` cho tài liệu
  - `chore/...` cho hạ tầng
- Không push thẳng `main`; merge qua PR hoặc merge local sau khi review.
- Không force-push, không rewrite lịch sử.
- Commit message: `feat:`, `fix:`, `test:`, `docs:`, `chore:`.
- Trước khi merge: CI xanh, không conflict, đã review diff.

### 8.2. Bảo mật và dữ liệu

- Không commit `.env`, token, mật khẩu, SSH key, file dump có PII.
- Chỉ dùng dữ liệu giả lập; repo đang public.
- Không đưa họ tên/email/mã sinh viên thật vào `data/raw/`.
- Không đưa secret vào `AGENTS.md`, README, test hoặc CI.
- Nếu dùng dữ liệu thật ở môi trường khác: mã hóa/che PII, tuân thủ Nghị định 13/2023/NĐ-CP.

### 8.3. Quy tắc code

- Giữ interface trong `docs/d1_kickoff.md` trừ khi cả nhóm đổi.
- `extract_students()` và `extract_payments()` phải giữ `source_row_no`.
- Không dùng float cho tiền; dùng `Decimal`/`NUMERIC`.
- Không tự ý đổi schema; báo Đức Anh.
- Không tự ý đổi rule DQ; báo Đạo.
- Không sửa tay dữ liệu generated; chạy `make generate`.
- Không load thẳng dữ liệu nguồn bẩn vào `dim_student`/`fact_payment`.
- Mỗi bản ghi reject phải có mã lỗi; không ghi “invalid” chung chung.
- Dedup phải xác định: cùng input → cùng output, không phụ thuộc thứ tự file/DB.
- Load phải transaction; lỗi phải rollback; run log phải ghi counts.
- Không tuyên bố “exactly-once” nếu chưa có bằng chứng; mục tiêu là **at-least-once + idempotent**.

### 8.4. Quy tắc kiểm thử

Chạy tối thiểu:

```bash
make config
docker compose ps

PYTHONPATH=src python -m pytest -q
ruff check .
ruff format --check .

python3 scripts/generate_data.py
make seed
```

Kiểm tra target:

```bash
docker compose exec -T postgres sh -c \
  'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' \
  < sql/postgresql/03_verify.sql
```

Yêu cầu:

- Test mới phải chạy được trên Python 3.12–3.14.
- Không hard-code đường dẫn tuyệt đối trong code.
- Không phụ thuộc mạng cho test đơn vị.
- Test DB dùng SQLite in-memory hoặc Docker; không dùng DB thật.

### 8.5. Quy tắc tài liệu

- Cập nhật `README.md` khi thay đổi cách chạy.
- Cập nhật `docs/project_board.md` khi task đổi trạng thái.
- Cập nhật `reports/` khi có bằng chứng chạy.
- Nếu quyết định thay đổi, ghi vào `docs/d1_kickoff.md` hoặc file quyết định mới.
- Không để README mô tả trạng thái cũ quá 1 ngày.

---

## 9. Kế hoạch triển khai tiếp theo

### 9.1. Thứ tự ưu tiên

1. **Chốt data contract + mapping + DQ rules** (Đạo) — Gate G1.
2. **Bổ sung schema nếu cần** (`row_hash`, audit fields) — Đức Anh.
3. **Implement transform/validate/dedup** (Đạo).
4. **Load skeleton 10 dòng** (Đức Anh) + CLI (Trí).
5. **Full pipeline 140 dòng, reject log, quality gate**.
6. **Run 1 baseline** (D5).
7. **Run 2 idempotency proof** (D7).
8. **Báo cáo, slide, demo** (D8–D9).
9. **Đóng gói, nộp** (D10).

### 9.2. D3 — Việc cụ thể

- [ ] `docs/data_contract.md`
- [ ] `docs/mapping.md`
- [ ] `docs/dq_rules.md`
- [ ] `src/etl/transform.py`
- [ ] `src/etl/validate.py`
- [ ] `src/etl/dedup.py`
- [x] `src/etl/load.py` (bản insert-only, chờ review)
- [ ] `src/etl/cli.py`
- [ ] Test normalize/validate/dedup
- [ ] Chạy 10 dòng E2E vào PostgreSQL
- [ ] Cập nhật `docs/project_board.md`

### 9.3. D4–D5 — Việc cụ thể

- [ ] Full 140 bản ghi
- [ ] 105 valid / 35 reject
- [ ] 0 duplicate key / 0 orphan
- [ ] `etl_run_log` counts khớp
- [ ] Quality gate reject > 30%
- [ ] Lưu `reports/run_01_summary.json` + ảnh SQL
- [ ] Cập nhật evidence

### 9.4. D6–D7 — Việc cụ thể

- [x] Test upsert 1 sinh viên + 1 payment
- [x] Chạy run 2 trên target cũ, **không reset DB**
- [x] `inserted = 0`, `updated = 0`, `unchanged = 105`
- [x] Checksum/SHA-256 không đổi
- [x] Lưu bằng chứng trước/sau
- [x] Sao lưu và kiểm tra khôi phục bộ demo dựng lại cục bộ

### 9.5. D8–D10 — Việc cụ thể

- [ ] Báo cáo 15–20 trang
- [ ] Slide 12–14
- [ ] Demo 7 phút + video dự phòng
- [ ] So sánh script/on-prem/cloud
- [ ] Rehearsal + PDF + tag `v1.0`
- [ ] Nộp trước deadline 24h

---

## 10. Ngữ cảnh quan trọng từ các cuộc trao đổi trước

### 10.1. Nhóm và vai trò

| Thành viên | Vai trò | Phụ trách |
|---|---|---|
| **Trí** | Integration & Ingestion Lead | Repo, Docker, dữ liệu, extract, CLI, tích hợp, demo, Git |
| **Đạo** | Transformation & Data Quality Lead | Contract, mapping, normalize, validate, dedup, reject log, test |
| **Đức Anh** | Load & Reliability Lead | Schema, staging, upsert, transaction, run log, run 2, đối soát, so sánh |

Minh Tri là chủ repo và người chốt hướng đi. Không tự ý đổi kiến trúc lớn mà không báo.

### 10.2. Kế hoạch 7 ngày

- D1: 27/11/2026 — contract + skeleton.
- D2: 28/11/2026 — data + extract.
- D3: 29/11/2026 — transform + E2E 10 dòng.
- D4: 30/11/2026 — full pipeline.
- D5: 03/12/2026 — tích hợp và Run 1. Đức Anh rà Load D4, đối soát và lưu run ID, log, checksum.
- D6: 04/12/2026 — kiểm thử và Run 2 trên target Run 1, đối chiếu checksum và hoàn thiện báo cáo.
- D7: 05/12/2026 — diễn tập, sao lưu và bàn giao trước 17:00.

Lịch D5–D7 áp dụng theo [Notion kế hoạch 7 ngày](https://app.notion.com/p/ChuDe02_KeHoach_7Ngay-38b0603862c382a99bdc016ef11068a4). Mốc nộp theo lịch cũ là 17:00 ngày 06/12.

### 10.3. Quyết định kiến trúc quan trọng

- Ban đầu cân nhắc MySQL target; sau đó chốt **PostgreSQL target** (phương án A) vì tách nguồn/đích rõ hơn và CI đã hỗ trợ.
- MySQL chỉ là nguồn; target là PostgreSQL `chude02_etl`.
- Local PostgreSQL dùng port `55432` vì port `5432` đã bị chiếm bởi PostgreSQL khác trên máy.
- Dữ liệu nguồn được thiết kế **cố ý bẩn** để chứng minh làm sạch/dedup, không phải dữ liệu production.

### 10.4. Bài học/kinh nghiệm

- Không chờ đủ 3 người mới làm; Trí có thể làm D2 trước vì chỉ cần contract draft.
- Không reset DB để “chứng minh run 2”; phải chạy trên target của run 1.
- Không chỉ so `COUNT(*)`; phải kiểm tra `COUNT(DISTINCT key)`, FK, checksum/SHA-256.
- Không nói “exactly-once”; nói “at-least-once + idempotent”.
- Không đưa UI/login/Kubernetes/Kafka vào phạm vi; ưu tiên bằng chứng ETL.
- Repo public: kiểm tra PII/secret trước mỗi lần push.

### 10.5. Nguồn kế hoạch

- Notion: `ETL_10Day_Sprint_v2` (kế hoạch 10 ngày, task board).
- Repo docs: `docs/d1_kickoff.md`, `docs/project_board.md`, `README.md`.
- Khi Notion và repo khác nhau: **repo/code là nguồn sự thật cho kỹ thuật**; Notion là nguồn kế hoạch. Ghi lại khác biệt thay vì tự chọn.

---

## 11. Checklist xác minh nhanh

```bash
# 1. Trạng thái repo
git status
git log --oneline -5

# 2. Hạ tầng
make config
docker compose ps

# 3. Dữ liệu + extract
make generate
make seed
PYTHONPATH=src python -m etl.extract

# 4. Test + lint
PYTHONPATH=src python -m pytest -q
ruff check .
ruff format --check .

# 5. Target verification
docker compose exec -T postgres sh -c \
  'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' \
  < sql/postgresql/03_verify.sql
```

Kỳ vọng hiện tại:

- `students.csv`: 60 dòng.
- `payments_seed.sql`: 80 dòng.
- `pytest`: 6 passed.
- `ruff`: pass.
- `03_verify.sql`: chạy được; target hiện có thể rỗng vì chưa load.
- `git status`: sạch sau khi hoàn tất.

---

## 12. Ghi chú cuối

- File này là **bàn giao sống**; cập nhật khi trạng thái thay đổi.
- Không thêm thông tin bí mật, token, mật khẩu hoặc PII vào đây.
- Nếu một task đã xong, cập nhật cả `docs/project_board.md` và file này.
- Nếu một quyết định thay đổi, ghi lý do và ngày; đừng chỉ sửa code.
- Khi bắt đầu phiên mới: đọc file này → `git status` → chạy checklist mục 11 → mới sửa code.
