# D6 — Run 2 idempotency evidence

Run 2 được thực hiện sớm lúc 09:44 ngày 03/12/2026 (Asia/Ho_Chi_Minh), trên PostgreSQL target giữ nguyên từ Run 1. Trước khi chạy, đối soát xác nhận target có 45 sinh viên, 60 thanh toán và hai checksum khớp baseline; không reset hoặc seed lại database.

- Run 1: `95966540-c259-4ede-b70b-2853dcda202c`.
- Run 2: `762fb28b-2a8d-4ebc-864b-50f09b823796`.
- Mã pipeline: commit `1b84d22`; các thay đổi đã merge sau đó là tài liệu và SQL đối soát.
- Nguồn demo: 60 sinh viên từ CSV và 80 thanh toán từ MySQL.
- Lệnh: `PYTHONPATH=src python -m etl.cli run --full`.

| Chỉ số | Run 1 | Run 2 |
|---|---:|---:|
| Extract | 140 | 140 |
| Hợp lệ | 105 | 105 |
| Reject | 35 | 35 |
| Inserted | 105 | 0 |
| Updated | 0 | 0 |
| Unchanged | 0 | 105 |
| Sinh viên / thanh toán trong target | 45 / 60 | 45 / 60 |
| Khóa trùng / thanh toán mồ côi | 0 / 0 | 0 / 0 |

Cả hai lượt có 15 reject sinh viên và 20 reject thanh toán; số lượng theo từng mã lỗi khớp. Bộ đếm staging và reject đều khớp run log. Quality gate Run 2 đạt 25% reject, dưới ngưỡng 30%.

| Bảng | SHA-256 cả hai lượt |
|---|---|
| `dim_student` | `c8c84c29f566bcc7992cac39ea050ddc0f23797a3fd71ac8f509f7484e5605d9` |
| `fact_payment` | `66ae2f032d18b953a8599078464431c143beecb4bc5d7ff3777b8ca035ba4406` |

Kết quả SQL tổng hợp: `reports/run_02_verify.txt`. JSON CLI lưu local tại `reports/run_02_summary.json` (gitignored). Số lượng reject theo mã khớp không thay thế việc Đạo kiểm tra lý do từng bản ghi.
