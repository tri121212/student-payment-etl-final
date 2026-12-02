# DQ rules v1

> **Owner:** Đạo · **Reviewer:** Trí · **Cập nhật:** 02/12/2026
> Code: [`src/etl/validate.py`](../src/etl/validate.py) (danh mục `RULES`), [`transform.py`](../src/etl/transform.py), [`dedup.py`](../src/etl/dedup.py)
> Kế hoạch ghi "15 rule v0"; bản v1 có **18 rule** (17 ERROR + 1 WARNING) vì tách tiền ≤ 0, `paid_at` tương lai và 3 loại trùng.

## 1. Quy ước

- Mã: `DQ_<FIELD>_<NN>`. Severity: `ERROR` (loại dòng) hoặc `WARNING` (giữ dòng, ghi vào `dq_warnings`).
- Mỗi dòng bị loại có **đúng một mã chính** = rule đầu tiên vi phạm theo thứ tự §2.
- Thứ tự xử lý: kiểm từng dòng (§2) → xử lý trùng trên các dòng đã qua (§3) → (payments) kiểm khóa ngoại.
- Reject log ghi: `run_id`, `source_name`, `source_row_no`, `rule_code`, `severity`, `error_message` (mô tả + giá trị gây lỗi), `raw_payload`.

## 2. Rule theo dòng

| # | Mã | Nguồn | Trường | Severity | Điều kiện vi phạm | Hành động | Ví dụ |
|---|---|---|---|---|---|---|---|
| 1 | `DQ_SID_01` | cả hai | `ma_sv` / `student_code` | ERROR | Không chuẩn hóa được về `SV\d{6}` (mapping §1) | Loại | `SV_12A`, `12/001`, `SVABC` |
| 2 | `DQ_NAME_01` | students | `ho_ten` | ERROR | Rỗng sau trim | Loại | `""` |
| 3 | `DQ_DOB_01` | students | `ngay_sinh` | ERROR | Rỗng, sai dạng, hoặc ngày không tồn tại | Loại | `31/02/2004`, `2004-13-01` |
| 4 | `DQ_DOB_02` | students | `ngay_sinh` | WARNING | Dạng `dd/mm` hoặc `dd-mm` với ngày ≤ 12, tháng ≤ 12, ngày ≠ tháng | Giữ, đọc theo dd/mm, ghi warning | `05/06/2004` |
| 5 | `DQ_EMAIL_01` | students | `email` | ERROR | Rỗng hoặc không khớp `x@domain.tld` | Loại | `dung@` |
| 6 | `DQ_CLASS_01` | students | `lop` | ERROR | Rỗng hoặc sai dạng `<CHỮ>-<số>` | Loại | `""` |
| 7 | `DQ_UPDATED_01` | cả hai | `cap_nhat` / `updated_at` | ERROR | Rỗng hoặc sai dạng | Loại | `""` |
| 8 | `DQ_PAYID_01` | payments | `payment_id` | ERROR | NULL hoặc rỗng | Loại | `NULL` |
| 9 | `DQ_AMOUNT_01` | payments | `amount` | ERROR | Không phải số hữu hạn, > 2 số lẻ, hoặc vượt `NUMERIC(12,2)` | Loại | `abc`, `1.005` |
| 10 | `DQ_AMOUNT_02` | payments | `amount` | ERROR | ≤ 0 | Loại | `-50000`, `0` |
| 11 | `DQ_PAIDAT_01` | payments | `paid_at` | ERROR | Rỗng, sai dạng, hoặc ngày không tồn tại | Loại | `2026-13-01 10:00:00`, `31/02/2026 10:00:00` |
| 12 | `DQ_PAIDAT_02` | payments | `paid_at` | ERROR | Sau thời điểm chạy | Loại | `2030-01-01 10:00:00` |
| 13 | `DQ_METHOD_01` | payments | `method` | ERROR | Không có trong mapping §3 | Loại | `VISA` |
| 14 | `DQ_STATUS_01` | payments | `status` | ERROR | Không có trong mapping §4 | Loại | `UNKNOWN`, `DONE` |

Thứ tự kiểm — students: SID → NAME → DOB → EMAIL → CLASS → UPDATED. Payments: PAYID → SID → AMOUNT → PAIDAT → METHOD → STATUS → UPDATED.

## 3. Rule trùng và khóa ngoại

| # | Mã | Nguồn | Điều kiện | Hành động |
|---|---|---|---|---|
| 15 | `DQ_DUP_01` | cả hai | Cùng khóa (`student_id` / `payment_id`) **và** cùng mọi giá trị nghiệp vụ đã chuẩn hóa | Giữ dòng có `source_row_no` nhỏ nhất, loại các dòng còn lại |
| 16 | `DQ_DUP_02` | cả hai | Cùng khóa, khác giá trị | Dòng có `source_updated_at` mới nhất thắng (SCD1); dòng cũ hơn bị loại |
| 17 | `DQ_DUP_03` | cả hai | Cùng khóa, khác giá trị, **trùng** `source_updated_at` mới nhất | Quarantine: loại **mọi** phiên bản của khóa đó, không tự chọn (d1_kickoff #7) |
| 18 | `DQ_FK_01` | payments | `student_id` không có trong `valid_student_ids` | Loại |

- Giá trị so sánh — students: `full_name, dob, email, class_code, source_updated_at`; payments: `student_id, amount, paid_at, method, status, source_updated_at`.
- Kết quả **không phụ thuộc thứ tự dòng** đầu vào (có test).
- Khóa ngoại được kiểm **sau** xử lý trùng.

## 4. Quality gate

`check_quality_gate(extracted, rejected, threshold=0.30)`: dừng load khi tỉ lệ loại **> 30%** (d1_kickoff #8, *đề xuất*). Bộ dữ liệu D2: 35/140 = 25% → qua.

## 5. Kết quả kỳ vọng trên bộ dữ liệu D2

| Nguồn | Thô | Hợp lệ | Loại | Theo mã |
|---|---:|---:|---:|---|
| students | 60 | 45 | 15 | SID_01 ×3, NAME_01 ×1, DOB_01 ×2, EMAIL_01 ×1, DUP_01 ×5, DUP_02 ×3 |
| payments | 80 | 60 | 20 | PAYID_01 ×1, AMOUNT_02 ×3, PAIDAT_01 ×2, PAIDAT_02 ×2, STATUS_01 ×2, DUP_01 ×6, FK_01 ×4 |
| **Tổng** | **140** | **105** | **35** | |

Kiểm tự động trong `tests/test_transform_blueprint.py`. Rule chưa có dòng nào trong bộ D2 (`CLASS_01`, `UPDATED_01`, `AMOUNT_01`, `METHOD_01`, `DUP_03`) được phủ bằng unit test — xem [`test_matrix.md`](test_matrix.md).

## 6. Chờ nhóm xác nhận

1. Mã method lạ → loại (`DQ_METHOD_01`) thay vì đổi sang `OTHER`.
2. WARNING không ghi vào `etl_reject_log`.
3. Chuẩn `class_code` = `<CHỮ>-<2 số>`.
4. Giờ nguồn là `+07:00`.
5. Ngưỡng quality gate 30%.
