# Kiểm thử end-to-end sau sửa Decimal — 04/12/2026

## Phạm vi và môi trường

- Mã nguồn: `main` commit `e92baf5` (đã có PR #13 giữ `Decimal` khi extract).
- Nguồn dữ liệu demo hiện có: 60 sinh viên CSV và 80 thanh toán MySQL 8.4; không seed lại nguồn.
- PostgreSQL 16: tạo database kiểm thử riêng `etl_verify_20261204` và nạp schema `01_schema.sql`. Hai lượt chạy trên cùng database, không reset giữa các lượt. Target chứa bằng chứng ngày 02–03/12 không bị ghi đè.
- Lệnh mỗi lượt: `POSTGRES_DB=etl_verify_20261204 PYTHONPATH=src python -m etl.cli run --full`.
- Lượt 1: `3abaa979-5bf3-4754-ae72-969e894ea9b5`; lượt 2: `b4b68b05-35ee-4d5f-826b-328ca16fe96d`. Thời điểm: 16:21 ngày 04/12, giờ Việt Nam.

## Kết quả

| Chỉ số | Lượt 1 | Lượt 2 |
|---|---:|---:|
| Extract / hợp lệ / reject | 140 / 105 / 35 | 140 / 105 / 35 |
| Insert / update / unchanged | 105 / 0 / 0 | 0 / 0 / 105 |
| Reject sinh viên / thanh toán | 15 / 20 | 15 / 20 |

Hai lượt đều `SUCCESS`; tỷ lệ reject 25% dưới ngưỡng 30%. SQL `verify_run_pair.sql` trả `run_pair_matches = true`, không có reject khác biệt theo nguồn, số dòng, mã lỗi và mức độ. Sau lượt 2, `03_verify.sql` ghi 45 sinh viên, 60 thanh toán, 0 khóa trùng và 0 thanh toán mồ côi; hai bộ đếm staging/reject khớp run log.

| Bảng | SHA-256 sau lượt 2 |
|---|---|
| `dim_student` | `c8c84c29f566bcc7992cac39ea050ddc0f23797a3fd71ac8f509f7484e5605d9` |
| `fact_payment` | `66ae2f032d18b953a8599078464431c143beecb4bc5d7ff3777b8ca035ba4406` |

Hai checksum sau lượt 2 khớp bằng chứng chạy trước sửa tại `d6_run2_evidence.md`. Không có snapshot checksum giữa hai lượt thử nghiệm này, nên không dùng kết quả trên để khẳng định đã đo checksum trước/sau trực tiếp trong chính cặp thử nghiệm này. Trước đó, cặp chạy ngày 02–03/12 đã có bằng chứng checksum trước/sau riêng.

Kiểm thử local: 87 pytest pass; `ruff check`, `ruff format --check` và `docker compose config -q` pass. Database thử nghiệm vẫn được giữ lại để nhóm đối chiếu. Kết quả SQL tổng hợp lưu tại [`d6_post_decimal_verify.txt`](d6_post_decimal_verify.txt). JSON CLI được lưu tạm trên máy tại `/private/tmp/student_etl_post_decimal_run1.json` và `/private/tmp/student_etl_post_decimal_run2.json`; hai file tạm không phải bản sao lưu lâu dài.

Raw payload thanh toán ở các lượt mới lưu số tiền Decimal dưới dạng chuỗi JSON, khác kiểu số JSON của các lượt trước sửa; không kết luận raw payload giống nhau xuyên phiên bản chỉ từ kết quả đếm/mã reject.
