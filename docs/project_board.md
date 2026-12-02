# Project board — D1–D4 mirror

> **Source of truth:** Notion `ETL_10Day_Sprint_v2`.
> File này ghi trạng thái công việc trong repo.

## D1 — Chốt hợp đồng & dựng xương sống

| Task | Owner | Status | Evidence |
|---|---|---|---|
| Repo, README, `.gitignore`, `.env.example`, `requirements.txt` | Trí | Done | Commit D1 |
| `docker-compose.yml` MySQL 8.4 nguồn + PostgreSQL 16 đích + healthcheck | Trí | Done | `docker compose config`; `docker compose ps` healthy; containers `student-payment-etl-mysql`, `student-payment-etl-postgres` |
| Cấu trúc `src/etl`, `sql/mysql`, `sql/postgresql`, `docs`, `tests`, `data/raw` | Trí | Done | Commit D1 |
| 5 dòng mẫu mỗi nguồn | Trí | Done | `data/raw/students_sample.csv`, `payments_sample.sql` |
| Kickoff notes + interface contract | Trí | Done | `docs/d1_kickoff.md` |
| Data contract v1 | Đạo | Doing — chờ review | `docs/data_contract.md` |
| Mapping v1 | Đạo | Doing — chờ review | `docs/mapping.md` |
| 18 rule DQ v1 | Đạo | Doing — chờ review | `docs/dq_rules.md` |
| Schema đích v1 PostgreSQL | Đức Anh | Done | `sql/postgresql/01_schema.sql`, `02_smoke_d1.sql` |
| Xác nhận 11 quyết định | Cả nhóm | Todo | Chat/Notion |

## D2 — Dữ liệu & extract

| Task | Owner | Status | Evidence |
|---|---|---|---|
| Sinh 60 students + 80 payments | Trí | Done | `scripts/generate_data.py`, `data/raw/students.csv`, `payments_seed.sql` |
| Seed MySQL + extract CSV/MySQL | Trí | Done | `data/raw/payments_seed.sql`, `src/etl/extract.py` |
| Profile dữ liệu + test matrix | Đạo | Doing — chờ review | `docs/data_profile.md`, `docs/test_matrix.md` |
| Verify schema PostgreSQL | Đức Anh | Done | `sql/postgresql/03_verify.sql` đã merge |

## D3 — Transform, Load & E2E skeleton

| Task | Owner | Status | Evidence |
|---|---|---|---|
| Chuẩn hóa dữ liệu và kiểm thử | Đạo | Todo | `src/etl/transform.py` |
| Load PostgreSQL, staging và nhật ký chạy | Đức Anh | Done | Đã merge vào main tại `7228a1a` |
| CLI và chạy 10 dòng E2E qua các bước | Trí, cả nhóm | Todo | `src/etl/cli.py` |

## D4 — Pipeline đầy đủ

| Task | Owner | Status | Evidence |
|---|---|---|---|
| Upsert sinh viên, cập nhật trạng thái thanh toán, reject log và đối soát | Đức Anh | Doing — chờ review | `src/etl/load.py`, `tests/test_load.py`, `sql/postgresql/03_verify.sql` |
| Ghép Transform và CLI, chạy bộ 140 dòng nguồn | Cả nhóm | Todo | Cần dữ liệu chuẩn hóa và danh sách reject từ Transform |

## Quy ước cập nhật

- `Todo` → `Doing` → `Done` hoặc `Blocked`.
- Mỗi task Done phải có evidence: commit, file, ảnh hoặc log.
- Không đánh Done nếu chưa qua review của người khác.
