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
| Data contract v1 | Đạo | Done — đã merge | `docs/data_contract.md` |
| Mapping v1 | Đạo | Done — đã merge | `docs/mapping.md` |
| 18 rule DQ v1 | Đạo | Done — đã merge | `docs/dq_rules.md` |
| Schema đích v1 PostgreSQL | Đức Anh | Done | `sql/postgresql/01_schema.sql`, `02_smoke_d1.sql` |
| Xác nhận 11 quyết định | Cả nhóm | Todo | Chat/Notion |

## D2 — Dữ liệu & extract

| Task | Owner | Status | Evidence |
|---|---|---|---|
| Sinh 60 students + 80 payments | Trí | Done | `scripts/generate_data.py`, `data/raw/students.csv`, `payments_seed.sql` |
| Seed MySQL + extract CSV/MySQL | Trí | Done | `data/raw/payments_seed.sql`, `src/etl/extract.py` |
| Profile dữ liệu + test matrix | Đạo | Done — đã merge | `docs/data_profile.md`, `docs/test_matrix.md` |
| Verify schema PostgreSQL | Đức Anh | Done | `sql/postgresql/03_verify.sql` đã merge |

## D3 — Transform, Load & E2E skeleton

| Task | Owner | Status | Evidence |
|---|---|---|---|
| Chuẩn hóa dữ liệu và kiểm thử | Đạo | Done — đã merge | `src/etl/transform.py`, PR #6; quy tắc đề xuất vẫn cần nhóm xác nhận |
| Load PostgreSQL, staging và nhật ký chạy | Đức Anh | Done | Đã merge vào main tại `7228a1a` |
| CLI và tích hợp end-to-end | Trí, cả nhóm | Doing — kiểm thử | `src/etl/cli.py`; chờ chạy chính thức và lưu evidence |

## D4 — Pipeline đầy đủ

| Task | Owner | Status | Evidence |
|---|---|---|---|
| Upsert sinh viên, cập nhật trạng thái thanh toán và reject log | Đức Anh | Done — đã merge | `src/etl/load.py`, `tests/test_load.py`, PR #6 |
| Ghép Transform và CLI, chạy bộ 140 dòng nguồn | Cả nhóm | Doing — chờ Run 1 chính thức | Đã kiểm thử tích hợp trên database tạm; chưa lưu evidence chính thức |

## Lịch mới — D5–D7

- 03/12 (D5): tích hợp, chạy Run 1 và lưu đối soát.
- 04/12 (D6): kiểm thử, chạy Run 2 trên cùng target, so checksum và hoàn thiện báo cáo.
- 05/12 (D7): diễn tập, kiểm tra bộ nộp và bàn giao trước 17:00.

Run 1 đã thực hiện sớm ngày 02/12: 140 nguồn, 105 hợp lệ/đã chèn, 35 reject; 0 khóa trùng và 0 orphan. Xem `reports/d5_run1_evidence.md`. Cần nhóm soát lý do reject.

Run 2 đã thực hiện sớm ngày 03/12 trên cùng target: 0 insert, 0 update, 105 unchanged, 35 reject và checksum không đổi. Xem `reports/d6_run2_evidence.md`; nhóm vẫn cần kiểm thử và hoàn thiện báo cáo/slide.

Đạo đã soát reject từng dòng trên target dựng lại độc lập (03/12): 35 reject mỗi run, đúng lý do, không reject oan, log không nhân đôi, checksum trùng Run 1/Run 2 của Trí. Xem `reports/dq_report.md`.

Track C đã kiểm chứng riêng upsert và rollback trên PostgreSQL 18.3. Truy vấn `sql/postgresql/checks/verify_run_pair.sql` đối chiếu hai run ID và danh sách reject theo từng dòng nguồn, hiện chờ review.

Track C đã đối chiếu bằng chứng của nhóm và thử sao lưu, khôi phục bộ demo dựng lại trên PostgreSQL 18.3. Hướng dẫn D7 chờ review. Bản dump và log kiểm chứng lưu cục bộ. [Hướng dẫn sao lưu và khôi phục](d7_backup.md)

## Quy ước cập nhật

- `Todo` → `Doing` → `Done` hoặc `Blocked`.
- Mỗi task Done phải có evidence: commit, file, ảnh hoặc log.
- Không đánh Done nếu chưa qua review của người khác.
