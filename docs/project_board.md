# Project board — D1 mirror

> **Source of truth:** Notion `ETL_10Day_Sprint_v2`.
> File này là bản mirror trong repo để ai clone repo cũng thấy trạng thái D1.

## D1 — Chốt hợp đồng & dựng xương sống

| Task | Owner | Status | Evidence |
|---|---|---|---|
| Repo, README, `.gitignore`, `.env.example`, `requirements.txt` | Trí | Done | Commit D1 |
| `docker-compose.yml` MySQL 8.4 + healthcheck | Trí | Done | `docker compose config`; `docker compose ps` healthy; container `student-payment-etl-mysql` |
| Cấu trúc `src/etl`, `sql`, `docs`, `tests`, `data/raw` | Trí | Done | Commit D1 |
| 5 dòng mẫu mỗi nguồn | Trí | Done | `data/raw/students_sample.csv`, `payments_sample.sql` |
| Kickoff notes + interface contract | Trí | Done | `docs/d1_kickoff.md` |
| Data contract v1 | Đạo | Todo | `docs/data_contract.md` |
| Mapping v0 | Đạo | Todo | `docs/mapping.md` |
| 15 rule DQ v0 | Đạo | Todo | `docs/dq_rules.md` |
| Schema đích v1 | Đức Anh | Todo | `sql/01_schema.sql` |
| Xác nhận 10 quyết định | Cả nhóm | Todo | Chat/Notion |

## D2 — Dữ liệu & extract

| Task | Owner | Status |
|---|---|---|
| Sinh 60 students + 80 payments | Trí | Todo |
| Seed MySQL + extract CSV/MySQL | Trí | Todo |
| Profile dữ liệu + test matrix | Đạo | Todo |
| Hoàn thiện DDL + verify draft | Đức Anh | Todo |

## Quy ước cập nhật

- `Todo` → `Doing` → `Done` hoặc `Blocked`.
- Mỗi task Done phải có evidence: commit, file, ảnh hoặc log.
- Không đánh Done nếu chưa qua review của người khác.
