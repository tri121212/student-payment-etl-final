# Data dictionary — bảng đích `chude02_etl`

> **Owner:** Đạo · **Cập nhật:** 02/12/2026
> Từ điển cho **người dùng dữ liệu** (báo cáo, truy vấn đối soát). Nguồn sự thật về kiểu/khóa là DDL [`sql/postgresql/01_schema.sql`](../sql/postgresql/01_schema.sql) (Đức Anh); file này không đổi schema. Quy tắc biến đổi chi tiết: [`mapping.md`](mapping.md), mã lỗi: [`dq_rules.md`](dq_rules.md).

## `dim_student` — mỗi dòng một sinh viên hợp lệ

| Cột | Kiểu | Ý nghĩa | Lấy từ (CSV) | Bảo đảm bởi Transform |
|---|---|---|---|---|
| `student_id` | varchar(8) PK | Mã sinh viên chuẩn | `ma_sv` | `^SV\d{6}$`, duy nhất (`DQ_SID_01`, dedup) |
| `full_name` | text | Họ tên | `ho_ten` | Trim, gộp khoảng trắng, NFC; không rỗng (`DQ_NAME_01`) |
| `dob` | date | Ngày sinh | `ngay_sinh` | Ngày có thật; `dd/mm/yyyy` ưu tiên (`DQ_DOB_01`, cảnh báo `DQ_DOB_02`) |
| `email` | text | Email liên hệ | `email` | Chữ thường, đúng định dạng (`DQ_EMAIL_01`) |
| `class_code` | text | Mã lớp | `lop` | `<CHỮ>-<2 số>` (`DQ_CLASS_01`) |
| `source_updated_at` | timestamptz | Lần cập nhật ở nguồn, dùng để chọn bản mới nhất | `cap_nhat` | Gắn `+07:00` (`DQ_UPDATED_01`) |
| `run_id` | uuid FK | Lần chạy đã ghi dòng này | — | |
| `source_row_no` | bigint | Dòng nguồn của bản ghi thắng | Extract | Truy vết về `stg_students_raw` |
| `loaded_at` | timestamptz | Thời điểm load | — | Mặc định DB |

> `dob`, `email`, `class_code` nullable ở DDL nhưng Transform không bao giờ để rỗng (AGENTS.md P1 #5).

## `fact_payment` — mỗi dòng một giao dịch hợp lệ

| Cột | Kiểu | Ý nghĩa | Lấy từ (MySQL `payments`) | Bảo đảm bởi Transform |
|---|---|---|---|---|
| `payment_id` | text PK | Mã giao dịch | `payment_id` | Trim + chữ hoa, không rỗng (`DQ_PAYID_01`), duy nhất |
| `student_id` | varchar(8) FK | Sinh viên thanh toán | `student_code` | Chuẩn `SV` + 6 số, phải có trong `dim_student` (`DQ_FK_01`) |
| `amount` | numeric(12,2) | Số tiền VND | `amount` | `Decimal`, > 0, tối đa 2 số lẻ (`DQ_AMOUNT_01/02`) |
| `paid_at` | timestamptz | Thời điểm thanh toán | `paid_at` (chuỗi) | Gắn `+07:00`, không ở tương lai (`DQ_PAIDAT_01/02`) |
| `method` | text | Phương thức | `method` | `CK→BANK_TRANSFER`, `TM→CASH`, `MOMO→EWALLET` (`DQ_METHOD_01`) |
| `status` | text | Trạng thái | `status` | `TT→SUCCESS`, `CHO→PENDING`, `HUY→CANCELLED` (`DQ_STATUS_01`) |
| `source_updated_at` | timestamptz | Lần cập nhật ở nguồn | `updated_at` | Gắn `+07:00` (`DQ_UPDATED_01`) |
| `run_id`, `source_row_no`, `loaded_at` | | Như `dim_student` | | |

## `etl_reject_log` — mỗi dòng một bản ghi nguồn bị loại

| Cột | Ý nghĩa |
|---|---|
| `run_id` | Lần chạy |
| `source_name` | `students` hoặc `payments` |
| `source_row_no` | Dòng nguồn bị loại — mỗi dòng nhiều nhất một lần trong một run |
| `rule_code` | Mã lỗi **chính** `DQ_<FIELD>_<NN>` (rule đầu tiên bị vi phạm) |
| `severity` | Luôn `ERROR`; WARNING chỉ nằm ở cột `dq_warnings` trong DataFrame, không ghi bảng *(Đề xuất)* |
| `error_message` | Thông điệp tiếng Việt + giá trị gây lỗi |
| `raw_payload` | Dòng thô nguyên bản (JSON) để soát lại |
| `rejected_at` | Thời điểm ghi |

## Bảng phụ trợ

| Bảng | Dùng để |
|---|---|
| `etl_run_log` | Đếm mỗi run: `extracted = valid + rejected`, `valid = inserted + updated + unchanged` |
| `stg_students_raw`, `stg_payments_raw` | Lưu dòng thô theo `(run_id, source_row_no)` để truy vết |

## Truy vấn hay dùng

```sql
-- Lý do bị loại của một run
SELECT source_name, rule_code, count(*) FROM chude02_etl.etl_reject_log
WHERE run_id = :run_id GROUP BY 1, 2 ORDER BY 1, 2;

-- Sinh viên đã thanh toán thành công
SELECT s.student_id, s.full_name, sum(p.amount) AS paid
FROM chude02_etl.dim_student s JOIN chude02_etl.fact_payment p USING (student_id)
WHERE p.status = 'SUCCESS' GROUP BY 1, 2 ORDER BY 1;
```

## Số liệu DQ mỗi run

`PYTHONPATH=src python -m etl.dq_report` (payments từ MySQL) hoặc thêm `--generated-payments` để chạy offline → `reports/02_transform_rejected.csv` + `reports/02_dq_metrics.json` (bị `.gitignore`, đính kèm evidence khi cần). Exit code `1` khi quality gate trượt.
