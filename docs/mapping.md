# Mapping nguồn → đích v1

> **Owner:** Đạo · **Reviewer:** Trí · **Cập nhật:** 02/12/2026
> Code: [`src/etl/transform.py`](../src/etl/transform.py) · Hợp đồng: [`data_contract.md`](data_contract.md) · Mã lỗi: [`dq_rules.md`](dq_rules.md)

## 1. `students.csv` → `dim_student`

| Nguồn | Đích | Biến đổi | Ví dụ | Lỗi → mã |
|---|---|---|---|---|
| `ma_sv` | `student_id` | Trim, chữ hoa; chấp nhận `SV` tùy chọn + một dấu `-`/`_`/khoảng trắng tùy chọn + 1–6 chữ số; pad trái về 6 số | ` sv-004 ` → `SV000004`; `SV_002` → `SV000002`; `003` → `SV000003` | `SV_12A`, `12/001`, `SVABC` → `DQ_SID_01` |
| `ho_ten` | `full_name` | Unicode NFC, trim, gộp khoảng trắng; **không** đổi hoa/thường | `Nguyễn  Văn  An` → `Nguyễn Văn An` | rỗng → `DQ_NAME_01` |
| `ngay_sinh` | `dob` | `YYYY-MM-DD` đọc theo ISO; `dd/mm/yyyy` và `dd-mm-yyyy` đọc **ngày trước tháng**; ra ISO | `29/02/2004` → `2004-02-29` | ngày không tồn tại/sai dạng → `DQ_DOB_01`; ngày ≤ 12 và tháng ≤ 12 (khác nhau) → WARNING `DQ_DOB_02` |
| `email` | `email` | Trim, chữ thường, kiểm dạng `x@domain.tld` | ` Student005@Example.EDU.VN ` → `student005@example.edu.vn` | `dung@` → `DQ_EMAIL_01` |
| `lop` | `class_code` | Trim, chữ hoa; `<CHỮ>[-_ ]<1–2 số>` → `<CHỮ>-<2 số>` | `cntt1` → `CNTT-01` | rỗng/sai dạng → `DQ_CLASS_01` |
| `cap_nhat` | `source_updated_at` | Đọc `YYYY-MM-DD HH:MM:SS`, gắn `+07:00` | `2026-11-20 08:30:00` → `2026-11-20T08:30:00+07:00` | → `DQ_UPDATED_01` |
| (Extract) | `source_row_no` | Giữ nguyên | | |
| — | `run_id` | Tham số của lần chạy | | |

## 2. MySQL `payments` → `fact_payment`

| Nguồn | Đích | Biến đổi | Ví dụ | Lỗi → mã |
|---|---|---|---|---|
| `payment_id` | `payment_id` | Trim, chữ hoa | ` pay000001 ` → `PAY000001` | NULL/rỗng → `DQ_PAYID_01` |
| `student_code` | `student_id` | Như `ma_sv` | `sv-001` → `SV000001` | → `DQ_SID_01`; không có trong tập sinh viên hợp lệ → `DQ_FK_01` |
| `amount` | `amount` | `Decimal`, đúng 2 chữ số thập phân, ≤ 9 999 999 999.99 | `1200000` → `1200000.00` | không phải số/quá 2 số lẻ → `DQ_AMOUNT_01`; ≤ 0 → `DQ_AMOUNT_02` |
| `paid_at` | `paid_at` | Đọc `YYYY-MM-DD HH:MM:SS` (hoặc `T`) hoặc `dd/mm/yyyy HH:MM:SS`, gắn `+07:00` | `2026-11-20 10:30:00` | sai/không tồn tại → `DQ_PAIDAT_01`; sau thời điểm chạy → `DQ_PAIDAT_02` |
| `method` | `method` | Bảng §3 | `CK` → `BANK_TRANSFER` | mã lạ → `DQ_METHOD_01` |
| `status` | `status` | Bảng §4 | `TT` → `SUCCESS` | mã lạ → `DQ_STATUS_01` |
| `updated_at` | `source_updated_at` | Gắn `+07:00` | | → `DQ_UPDATED_01` |
| `source_row_no` | `source_row_no` | Giữ nguyên | | |

## 3. Ánh xạ `method`

| Mã nguồn | Đích | Nghĩa |
|---|---|---|
| `CK` | `BANK_TRANSFER` | Chuyển khoản |
| `TM` | `CASH` | Tiền mặt |
| `MOMO` | `EWALLET` | Ví điện tử |
| khác | — | Loại, `DQ_METHOD_01` *(Đề xuất: không tự đổi sang `OTHER` để không giấu mã lạ)* |

## 4. Ánh xạ `status`

| Mã nguồn | Đích | Nghĩa |
|---|---|---|
| `TT` | `SUCCESS` | Đã thanh toán |
| `CHO` | `PENDING` | Chờ xử lý |
| `HUY` | `CANCELLED` | Đã hủy |
| khác (`UNKNOWN`, `DONE`…) | — | Loại, `DQ_STATUS_01` |

`FAILED` có trong từ vựng đích nhưng nguồn hiện chưa có mã tương ứng.

## 5. Không ánh xạ

- `dq_warnings` chỉ phục vụ báo cáo chất lượng, không load.
- `raw_payload` của staging/reject do loader dựng từ dòng thô (bỏ `source_row_no`).
