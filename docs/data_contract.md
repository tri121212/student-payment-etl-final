# Data contract v1

> **Owner:** Đạo · **Reviewer:** Trí · **Cập nhật:** 02/12/2026
> **Trạng thái:** v1 — chờ Trí + Đức Anh đọc và xác nhận (Gate G1).
> Liên quan: [`mapping.md`](mapping.md) · [`dq_rules.md`](dq_rules.md) · [`d1_kickoff.md`](d1_kickoff.md) · DDL [`sql/postgresql/01_schema.sql`](../sql/postgresql/01_schema.sql)

Hợp đồng này mô tả **dữ liệu đi vào** (2 nguồn), **dữ liệu trung gian** giữa Extract → Transform → Load, và **đầu ra của Transform**. Các trường đánh dấu *Đề xuất* chưa có biên bản nhóm.

---

## 1. Tổng quan nguồn

| Nguồn | Hệ thống | Owner dữ liệu | Tần suất | Định dạng | Khóa nguồn | PII |
|---|---|---|---|---|---|---|
| `students` | File CSV `data/raw/students.csv` | Trí (sinh dữ liệu) | Theo lần chạy (batch thủ công/demo) | UTF-8, có header, dấu `,` | Không có khóa tin cậy; dùng `source_row_no` (1-based, theo thứ tự dòng) | Có: họ tên, ngày sinh, email |
| `payments` | MySQL 8.4, DB `integrated_db`, bảng `payments` | Trí (seed) | Theo lần chạy | Bảng quan hệ | `source_row_no` (PK bảng nguồn); `payment_id` có thể NULL/trùng | Không trực tiếp (mã sinh viên là định danh gián tiếp) |

- Dữ liệu hiện tại là **giả lập** (`scripts/generate_data.py`), cố ý bẩn để kiểm chứng làm sạch.
- Thời gian ở cả hai nguồn là **giờ địa phương Asia/Ho_Chi_Minh (UTC+07:00), không kèm múi giờ**. Transform gắn `+07:00` trước khi load vì loader bắt buộc timestamp có múi giờ. *(Đề xuất)*

## 2. Nguồn `students` (CSV)

| Cột | Kiểu thô | Ý nghĩa | Ví dụ thô | Bắt buộc | PII |
|---|---|---|---|---|---|
| `ma_sv` | text | Mã sinh viên, nhiều biến thể | ` sv-004 `, `SV001`, `SV_002`, `003` | Có | Định danh |
| `ho_ten` | text | Họ tên đầy đủ | `Nguyễn  Văn  An` | Có | Có |
| `ngay_sinh` | text | Ngày sinh | `29/02/2004`, `2004-09-02`, `15-07-2004` | Có | Có |
| `email` | text | Email liên hệ | ` Student005@Example.EDU.VN ` | Có | Có |
| `lop` | text | Mã lớp | `CNTT-01`, `cntt1` | Có | Không |
| `cap_nhat` | text | Thời điểm bản ghi được cập nhật ở nguồn | `2026-11-20 08:30:00` | Có | Không |
| `source_row_no` | int | Do Extract thêm, 1-based | `1` | Có | Không |

Extract đọc mọi cột dạng chuỗi, `keep_default_na=False` → ô trống là `""`.

## 3. Nguồn `payments` (MySQL)

| Cột | Kiểu MySQL | Ý nghĩa | Ví dụ | Bắt buộc | Ghi chú |
|---|---|---|---|---|---|
| `source_row_no` | BIGINT PK | Số dòng nguồn | `61` | Có | Dùng để truy vết |
| `payment_id` | VARCHAR(30) NULL | Mã giao dịch | `PAY000001` | Có | Có thể NULL/trùng ở nguồn |
| `student_code` | VARCHAR(20) | Mã sinh viên | `SV000001` | Có | Cùng quy tắc chuẩn hóa với `ma_sv` |
| `amount` | DECIMAL(12,2) | Số tiền, VND | `1200000.00` | Có | Đọc ra `Decimal`, không dùng float |
| `paid_at` | VARCHAR(30) | Thời điểm thanh toán | `2026-11-20 10:30:00` | Có | Chuỗi, có thể sai định dạng |
| `method` | VARCHAR(20) | Phương thức (mã nguồn) | `CK`, `TM`, `MOMO` | Có | Xem ánh xạ |
| `status` | VARCHAR(20) | Trạng thái (mã nguồn) | `TT`, `CHO`, `HUY` | Có | Xem ánh xạ |
| `updated_at` | DATETIME | Thời điểm cập nhật nguồn | `2026-11-20 10:35:00` | Có | |

## 4. Cột trung gian (Transform → Load)

Theo quy ước trong `d1_kickoff.md` §3. Kiểu Python là kiểu **sau Transform**.

| Cột | Kiểu Python | Kiểu PostgreSQL đích | Quy ước | Bảng |
|---|---|---|---|---|
| `run_id` | `str` (UUID) | `uuid` | Một giá trị cho cả lần chạy | cả hai |
| `source_row_no` | `int` | `bigint` | Giữ nguyên từ Extract | cả hai |
| `student_id` | `str` | `varchar(8)` | `^SV\d{6}$` | cả hai |
| `full_name` | `str` | `text` | Trim, gộp khoảng trắng, chuẩn Unicode NFC; giữ hoa/thường | student |
| `dob` | `str` ISO `YYYY-MM-DD` | `date` | Ngày có thật | student |
| `email` | `str` | `text` | Trim + chữ thường | student |
| `class_code` | `str` | `text` | `<CHỮ>-<2 số>`, ví dụ `CNTT-01` *(Đề xuất)* | student |
| `payment_id` | `str` | `text` | Trim + chữ hoa, giữ nguyên số | payment |
| `amount` | `Decimal` 2 chữ số thập phân | `numeric(12,2)` | `> 0` | payment |
| `paid_at` | `datetime` có múi giờ `+07:00` | `timestamptz` | Không ở tương lai | payment |
| `method` | `str` | `text` | `BANK_TRANSFER` · `CASH` · `EWALLET` · `OTHER` | payment |
| `status` | `str` | `text` | `SUCCESS` · `PENDING` · `FAILED` · `CANCELLED` | payment |
| `source_updated_at` | `datetime` có múi giờ `+07:00` | `timestamptz` | Từ `cap_nhat` / `updated_at` | cả hai |
| `dq_warnings` | `str` | — (không load) | Mã WARNING nối bằng `;`, rỗng nếu không có | cả hai |

## 5. Đầu ra Transform

```python
transform_students(raw_df, run_id) -> (valid_df, reject_df)
transform_payments(raw_df, valid_student_ids, run_id, *, now=None) -> (valid_df, reject_df)
```

- `valid_df`: các cột ở §4 của bảng tương ứng; khóa (`student_id` / `payment_id`) **duy nhất**; sắp theo `source_row_no`.
- `reject_df`: `run_id, source_name, source_row_no, rule_code, severity, error_message, raw_payload` — khớp `etl_reject_log`.
- **Mỗi dòng thô thuộc đúng một trong hai** (`valid_df` hoặc `reject_df`) — đúng điều kiện `load_batch` kiểm.
- Mỗi dòng bị loại có **một mã lỗi chính** (`DQ_<FIELD>_<NN>`, severity `ERROR`). WARNING không loại dòng và không ghi vào `etl_reject_log` (khóa bảng là `run_id + source_name + source_row_no`, ghi WARNING sẽ đụng khóa và lệch `rejected_count`). *(Đề xuất)*
- `now` (mặc định: giờ hiện tại `+07:00`) là mốc để kiểm `paid_at` tương lai; test truyền giá trị cố định để kết quả xác định.

## 6. Khóa và chính sách cập nhật

| Đích | Khóa | Chính sách | Trạng thái |
|---|---|---|---|
| `dim_student` | `student_id` | SCD1 — `source_updated_at` mới hơn thắng | Đề xuất (d1_kickoff #5) |
| `fact_payment` | `payment_id`; FK `student_id` | Insert; chỉ cập nhật `status`; `amount`/`paid_at` bất biến | Đề xuất (d1_kickoff #6) |

Trùng trong cùng một lần chạy được Transform xử lý trước khi load — xem [`dq_rules.md`](dq_rules.md) §3.

## 7. PII và an toàn

- `ho_ten`, `ngay_sinh`, `email` là PII nếu là dữ liệu thật. Repo chỉ chứa dữ liệu giả lập.
- `raw_payload` trong reject log chứa nguyên dòng thô → cũng là PII khi dùng dữ liệu thật; không xuất ra ảnh/báo cáo công khai.
- `error_message` có trích giá trị gây lỗi (ví dụ `'dung@'`) để soát lỗi; với dữ liệu thật cần che bớt.
