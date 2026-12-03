# D5 — Run 1 baseline

- Thời gian: 02/12/2026 20:33 (Asia/Ho_Chi_Minh), thực hiện sớm so với lịch D5 03/12.
- Mã nguồn: `main` commit `1b84d22`.
- Run ID: `95966540-c259-4ede-b70b-2853dcda202c`.
- Nguồn: CSV 60 sinh viên, MySQL 80 thanh toán, dữ liệu demo.
- Trước khi chạy: target có 0 sinh viên, 0 thanh toán và 0 run log. Không reset database.
- Lệnh: `PYTHONPATH=src python -m etl.cli run --full`.

| Kết quả | Sinh viên | Thanh toán | Tổng |
|---|---:|---:|---:|
| Extract | 60 | 80 | 140 |
| Hợp lệ | 45 | 60 | 105 |
| Reject | 15 | 20 | 35 |

Quality gate đạt: 35/140 = 25%. Run log ghi `SUCCESS`, inserted 105, updated 0, unchanged 0. Kiểm tra trực tiếp `etl_reject_log` có 15 reject sinh viên và 20 reject thanh toán, đều có mã lỗi; kiểm tra nội dung từng reject cần nhóm xác nhận.

SQL `sql/postgresql/03_verify.sql` xác nhận 45 sinh viên, 60 thanh toán, 0 khóa sinh viên trùng, 0 khóa thanh toán trùng và 0 thanh toán mồ côi. Kết quả SQL lưu tại `reports/run_01_verify.txt`.

| Bảng | SHA-256 |
|---|---|
| `dim_student` | `c8c84c29f566bcc7992cac39ea050ddc0f23797a3fd71ac8f509f7484e5605d9` |
| `fact_payment` | `66ae2f032d18b953a8599078464431c143beecb4bc5d7ff3777b8ca035ba4406` |

JSON kết quả CLI được lưu local tại `reports/run_01_summary.json` (bị gitignore). Chưa có Run 2 chính thức; giữ nguyên target để chạy lại và so sánh checksum.
