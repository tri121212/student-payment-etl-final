# Test matrix — 18 case

> **Owner:** Đạo · **Cập nhật:** 02/12/2026
> Chạy: `PYTHONPATH=src python -m pytest -q`. Mỗi case trỏ tới test tự động.

| # | Case | Đầu vào | Kỳ vọng | Mã | Test |
|---|---|---|---|---|---|
| TC01 | Chuẩn hóa mã SV nhiều dạng | ` sv-001 `, `SV001`, `SV_002`, `003` | `SV000001`, `SV000001`, `SV000002`, `SV000003` | — | `test_transform.py::test_normalize_student_id` |
| TC02 | Mã SV sai | `SV_12A`, `12/001`, `SVABC`, rỗng, 7 số | Loại | `DQ_SID_01` | `test_normalize_student_id_rejects` |
| TC03 | Ngày 29/02 năm nhuận | `29/02/2004` | `2004-02-29` | — | `test_normalize_dob` |
| TC04 | Ngày không tồn tại | `31/02/2004`, `2004-13-01`, `29/02/2003` | Loại | `DQ_DOB_01` | `test_normalize_dob_rejects` |
| TC05 | Ngày mơ hồ | `05/06/2004` | `2004-06-05` + WARNING, không loại | `DQ_DOB_02` | `test_normalize_dob` |
| TC06 | Họ tên thừa khoảng trắng / rỗng | `  Nguyễn  Văn   An ` / `   ` | `Nguyễn Văn An` / loại | `DQ_NAME_01` | `test_normalize_name_collapses_spaces_and_keeps_case` |
| TC07 | Email hoa + khoảng trắng / sai | ` Student005@Example.EDU.VN ` / `dung@` | chữ thường / loại | `DQ_EMAIL_01` | `test_normalize_email` |
| TC08 | Mã lớp nhiều dạng / thiếu | `cntt1`, `CNTT 2`, `kt_01` / rỗng | `CNTT-01`… / loại | `DQ_CLASS_01` | `test_normalize_class_code*` |
| TC09 | Timestamp gắn múi giờ | `2026-11-20 08:30:00` | `+07:00`; rỗng → loại | `DQ_UPDATED_01` | `test_timestamps_are_local_time_with_offset` |
| TC10 | Tiền dùng Decimal | `1200000`, `12000.5` / `abc`, `NaN`, `1.005` | `Decimal` 2 số lẻ / loại | `DQ_AMOUNT_01` | `test_normalize_amount_uses_decimal` |
| TC11 | Tiền ≤ 0 | `0`, `-50000` | Loại | `DQ_AMOUNT_02` | `test_normalize_amount_uses_decimal` |
| TC12 | `paid_at` sai / tương lai | `2026-13-01…`, `31/02/2026…` / `2030-01-01…` | Loại | `DQ_PAIDAT_01` / `_02` | `test_normalize_paid_at` |
| TC13 | Ánh xạ method/status, thiếu payment_id | `CK/TM/MOMO`, `TT/CHO/HUY` / `VISA`, `UNKNOWN`, `DONE`, NULL | Từ vựng đích / loại | `DQ_METHOD_01`, `DQ_STATUS_01`, `DQ_PAYID_01` | `test_payment_id_method_status` |
| TC14 | Trùng tuyệt đối | 2 dòng giống hệt | Giữ `source_row_no` nhỏ nhất | `DQ_DUP_01` | `test_dedup.py::test_exact_duplicate_keeps_smallest_row_no` |
| TC15 | Trùng xung đột | Cùng khóa, khác dữ liệu, khác thời điểm | Bản mới nhất thắng | `DQ_DUP_02` | `test_conflict_newest_update_wins` |
| TC16 | Trùng cùng timestamp | Cùng khóa, khác dữ liệu, cùng thời điểm | Quarantine cả hai | `DQ_DUP_03` | `test_conflict_same_timestamp_is_quarantined` |
| TC17 | Thanh toán mồ côi | `SV999901` | Loại | `DQ_FK_01` | `test_transform.py::test_transform_payments_rejects_orphans_and_keeps_decimal` |
| TC18 | Toàn bộ 140 dòng | `students.csv` + `build_payments()` | 105 hợp lệ / 35 loại, đúng từng mã; khóa duy nhất; loader D4 nhận được | — | `test_transform_blueprint.py` |

Test bổ sung (ngoài 18 case): mã lỗi đầu tiên là mã chính, mỗi dòng đúng một kết quả, dedup không phụ thuộc thứ tự, danh mục 18 rule, quality gate 30%, xuất CSV reject.
