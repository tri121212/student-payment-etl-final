# DQ report — soát reject Run 1 / Run 2 (Đạo)

> **Owner:** Đạo · **Ngày:** 03/12/2026 · Việc D7 theo kế hoạch: so sánh reject log run 1/2, xác nhận không reject oan, không nhân đôi log.

## 1. Cách làm

Soát lại độc lập trên một target mới dựng (không dùng DB của Trí), cùng mã `main` `bd5e1bd`:

```bash
cp .env.example .env && docker compose up -d --wait && make seed
PYTHONPATH=src python -m etl.cli run --full   # Run 1
PYTHONPATH=src python -m etl.cli run --full   # Run 2, không reset DB
psql ... -v run_1_id=<run1> -v run_2_id=<run2> -f sql/postgresql/checks/verify_run_pair.sql
psql ... < sql/postgresql/03_verify.sql
\copy (SELECT ... FROM chude02_etl.etl_reject_log ...) TO 'reject_log.csv' CSV HEADER
```

Sau đó đối chiếu **từng dòng** của `etl_reject_log` với: (a) run còn lại, (b) nhóm lỗi cố ý của `scripts/generate_data.py`, (c) dòng nguồn thật trong `students.csv`.

- PostgreSQL 16 (Docker), MySQL 8.4 seed 80 dòng, CSV 60 dòng.
- Run 1: `add04d48-ba24-4a49-8539-6a3bb5ea0578` · Run 2: `162d89ba-8eb6-48c0-b825-060cf53c70b9`.

## 2. Kết quả

| Chỉ số | Run 1 | Run 2 |
|---|---:|---:|
| Extract | 140 | 140 |
| Hợp lệ | 105 | 105 |
| Reject (sinh viên / thanh toán) | 35 (15 / 20) | 35 (15 / 20) |
| Inserted / Updated / Unchanged | 105 / 0 / 0 | 0 / 0 / 105 |
| WARNING `DQ_DOB_02` (giữ dòng, không ghi log) | 12 | 12 |
| Quality gate | 25% — đạt | 25% — đạt |

- `verify_run_pair.sql`: `mismatched_rejects = 0`, `run_pair_matches = t`.
- `03_verify.sql`: 45 sinh viên, 60 thanh toán; 0 khóa trùng, 0 thanh toán mồ côi; staging và reject khớp run log ở cả hai run.
- SHA-256 `dim_student` `c8c84c29…05d9`, `fact_payment` `66ae2f03…4406` — **trùng khớp** checksum trong [`d5_run1_evidence.md`](d5_run1_evidence.md) / [`d6_run2_evidence.md`](d6_run2_evidence.md) do Trí chạy. Kết quả tái lập được trên máy khác.

## 3. Soát từng bản ghi bị loại

| Kiểm tra | Kết quả |
|---|---|
| Tập `(source_name, source_row_no)` bị loại Run 1 = Run 2 | ✅ 35 = 35 |
| `rule_code`, `severity`, `error_message`, `raw_payload` giống hệt giữa 2 run | ✅ |
| Mỗi dòng nguồn bị loại tối đa 1 lần mỗi run (khóa `run_id + source_name + source_row_no`) | ✅ — log không nhân đôi, chỉ thêm 35 dòng mới gắn `run_id` của Run 2 |
| Tập dòng bị loại = đúng 35 dòng lỗi cố ý của generator | ✅ — **không có dòng hợp lệ bị loại oan, không lọt dòng lỗi** |
| Mã lỗi thuộc đúng nhóm lỗi đã thiết kế | ✅ 35/35 |
| `raw_payload` sinh viên khớp nguyên văn dòng CSV | ✅ 15/15 |
| Severity | Chỉ `ERROR` (WARNING không vào log, theo `dq_rules.md`) |

Nhóm lỗi của generator: sinh viên dòng 46–52 (định dạng), 53–57 (trùng tuyệt đối), 6/8/59 (trùng xung đột); thanh toán 61–68 (định dạng), 69–74 (trùng tuyệt đối), 75–78 (mồ côi), 79–80 (tương lai).

| Nguồn | Dòng | Mã | Nhóm | Thông điệp (Run 1 = Run 2) | Đúng lý do |
|---|---:|---|---|---|:-:|
| payments | 61 | `DQ_AMOUNT_02` | Lỗi định dạng / giá trị | Số tiền nhỏ hơn hoặc bằng 0: -50000.0 | ✅ |
| payments | 62 | `DQ_AMOUNT_02` | Lỗi định dạng / giá trị | Số tiền nhỏ hơn hoặc bằng 0: 0.0 | ✅ |
| payments | 63 | `DQ_AMOUNT_02` | Lỗi định dạng / giá trị | Số tiền nhỏ hơn hoặc bằng 0: -1.0 | ✅ |
| payments | 64 | `DQ_STATUS_01` | Lỗi định dạng / giá trị | Trạng thái thanh toán không có trong bảng ánh xạ: 'UNKNOWN' | ✅ |
| payments | 65 | `DQ_STATUS_01` | Lỗi định dạng / giá trị | Trạng thái thanh toán không có trong bảng ánh xạ: 'DONE' | ✅ |
| payments | 66 | `DQ_PAIDAT_01` | Lỗi định dạng / giá trị | Thời điểm thanh toán rỗng, sai định dạng hoặc không tồn tại: '2026-13-01 10:00:00' | ✅ |
| payments | 67 | `DQ_PAIDAT_01` | Lỗi định dạng / giá trị | Thời điểm thanh toán rỗng, sai định dạng hoặc không tồn tại: '31/02/2026 10:00:00' | ✅ |
| payments | 68 | `DQ_PAYID_01` | Lỗi định dạng / giá trị | Mã thanh toán rỗng | ✅ |
| payments | 69 | `DQ_DUP_01` | Trùng tuyệt đối | Trùng tuyệt đối với bản ghi có source_row_no nhỏ hơn: payment_id=PAY000001, giống dòng 1 | ✅ |
| payments | 70 | `DQ_DUP_01` | Trùng tuyệt đối | Trùng tuyệt đối với bản ghi có source_row_no nhỏ hơn: payment_id=PAY000002, giống dòng 2 | ✅ |
| payments | 71 | `DQ_DUP_01` | Trùng tuyệt đối | Trùng tuyệt đối với bản ghi có source_row_no nhỏ hơn: payment_id=PAY000003, giống dòng 3 | ✅ |
| payments | 72 | `DQ_DUP_01` | Trùng tuyệt đối | Trùng tuyệt đối với bản ghi có source_row_no nhỏ hơn: payment_id=PAY000004, giống dòng 4 | ✅ |
| payments | 73 | `DQ_DUP_01` | Trùng tuyệt đối | Trùng tuyệt đối với bản ghi có source_row_no nhỏ hơn: payment_id=PAY000005, giống dòng 5 | ✅ |
| payments | 74 | `DQ_DUP_01` | Trùng tuyệt đối | Trùng tuyệt đối với bản ghi có source_row_no nhỏ hơn: payment_id=PAY000006, giống dòng 6 | ✅ |
| payments | 75 | `DQ_FK_01` | Mồ côi | Thanh toán trỏ tới sinh viên không có trong tập hợp lệ: SV999901 | ✅ |
| payments | 76 | `DQ_FK_01` | Mồ côi | Thanh toán trỏ tới sinh viên không có trong tập hợp lệ: SV999902 | ✅ |
| payments | 77 | `DQ_FK_01` | Mồ côi | Thanh toán trỏ tới sinh viên không có trong tập hợp lệ: SV999903 | ✅ |
| payments | 78 | `DQ_FK_01` | Mồ côi | Thanh toán trỏ tới sinh viên không có trong tập hợp lệ: SV999904 | ✅ |
| payments | 79 | `DQ_PAIDAT_02` | Thời điểm tương lai | Thời điểm thanh toán ở tương lai so với lúc chạy: 2030-01-01T10:00:00+07:00 | ✅ |
| payments | 80 | `DQ_PAIDAT_02` | Thời điểm tương lai | Thời điểm thanh toán ở tương lai so với lúc chạy: 2030-01-02T10:00:00+07:00 | ✅ |
| students | 6 | `DQ_DUP_02` | Trùng xung đột | Trùng khóa, khác dữ liệu, cũ hơn bản ghi thắng: student_id=SV000006, thua dòng 58 | ✅ |
| students | 8 | `DQ_DUP_02` | Trùng xung đột | Trùng khóa, khác dữ liệu, cũ hơn bản ghi thắng: student_id=SV000008, thua dòng 60 | ✅ |
| students | 46 | `DQ_SID_01` | Lỗi định dạng / giá trị | Mã sinh viên rỗng hoặc không chuẩn hóa được về SV + 6 số: 'SV_12A' | ✅ |
| students | 47 | `DQ_SID_01` | Lỗi định dạng / giá trị | Mã sinh viên rỗng hoặc không chuẩn hóa được về SV + 6 số: '12/001' | ✅ |
| students | 48 | `DQ_SID_01` | Lỗi định dạng / giá trị | Mã sinh viên rỗng hoặc không chuẩn hóa được về SV + 6 số: 'SVABC' | ✅ |
| students | 49 | `DQ_DOB_01` | Lỗi định dạng / giá trị | Ngày sinh rỗng, sai định dạng hoặc không tồn tại: '31/02/2004' | ✅ |
| students | 50 | `DQ_DOB_01` | Lỗi định dạng / giá trị | Ngày sinh rỗng, sai định dạng hoặc không tồn tại: '2004-13-01' | ✅ |
| students | 51 | `DQ_EMAIL_01` | Lỗi định dạng / giá trị | Email rỗng hoặc sai định dạng: 'dung@' | ✅ |
| students | 52 | `DQ_NAME_01` | Lỗi định dạng / giá trị | Họ tên rỗng | ✅ |
| students | 53 | `DQ_DUP_01` | Trùng tuyệt đối | Trùng tuyệt đối với bản ghi có source_row_no nhỏ hơn: student_id=SV000001, giống dòng 1 | ✅ |
| students | 54 | `DQ_DUP_01` | Trùng tuyệt đối | Trùng tuyệt đối với bản ghi có source_row_no nhỏ hơn: student_id=SV000002, giống dòng 2 | ✅ |
| students | 55 | `DQ_DUP_01` | Trùng tuyệt đối | Trùng tuyệt đối với bản ghi có source_row_no nhỏ hơn: student_id=SV000003, giống dòng 3 | ✅ |
| students | 56 | `DQ_DUP_01` | Trùng tuyệt đối | Trùng tuyệt đối với bản ghi có source_row_no nhỏ hơn: student_id=SV000004, giống dòng 4 | ✅ |
| students | 57 | `DQ_DUP_01` | Trùng tuyệt đối | Trùng tuyệt đối với bản ghi có source_row_no nhỏ hơn: student_id=SV000005, giống dòng 5 | ✅ |
| students | 59 | `DQ_DUP_02` | Trùng xung đột | Trùng khóa, khác dữ liệu, cũ hơn bản ghi thắng: student_id=SV000007, thua dòng 7 | ✅ |

Trùng xung đột: SV000006, SV000008 lấy bản "(conflict)" vì `cap_nhat` mới hơn; SV000007 giữ bản gốc (dòng 59 cũ hơn).

## 4. Ghi chú cho nhóm

- `raw_payload` của thanh toán lưu `amount` dạng số JSON (ví dụ `650000.0`) vì pandas đọc `DECIMAL` MySQL thành float ở Extract. Giá trị nạp vào `fact_payment` vẫn đúng (checksum khớp, Transform đổi sang `Decimal`), nhưng nếu muốn payload giữ nguyên chuỗi `650000.00` thì cần Trí xem lại `extract_payments`. Không chặn nộp.
- 5 quy tắc trong `dq_rules.md` §6 vẫn ở trạng thái *Đề xuất* — cần nhóm xác nhận để ghi vào báo cáo.

## 5. Kết luận

Gate D7 phần DQ đạt: **35 reject mỗi run, đúng lý do từng dòng, không reject oan, không có reject mới bất thường ở Run 2, log không nhân đôi.**
