# Data profile — bộ dữ liệu D2

> **Owner:** Đạo · **Cập nhật:** 02/12/2026
> Dữ liệu: `data/raw/students.csv` (60 dòng) và `build_payments()` trong `scripts/generate_data.py` (80 dòng, cùng nội dung `data/raw/payments_seed.sql`). Số liệu đo bằng pandas trên chính các file này.

## 1. `students.csv` — 60 dòng, 6 cột

| Cột | Rỗng | Giá trị khác nhau | Nhận xét |
|---|---:|---:|---|
| `ma_sv` | 0 | 52 | 8 giá trị lặp (5 trùng tuyệt đối + 3 trùng xung đột) |
| `ho_ten` | 1 | 55 | 1 dòng thiếu tên |
| `ngay_sinh` | 0 | 52 | 3 định dạng (bảng dưới) |
| `email` | 0 | 52 | 10 email cần trim/chữ thường; 1 email sai (`dung@`) |
| `lop` | 0 | 5 | Đã đồng nhất `CNTT-01..03`, `KT-01..02` |
| `cap_nhat` | 0 | 55 | Đều `YYYY-MM-DD HH:MM:SS` |

**Định dạng `ma_sv`:**

| Dạng | Số dòng | Chuẩn hóa |
|---|---:|---|
| `SVNNN` | 14 | `SV000NNN` |
| `SV_NNN` | 13 | `SV000NNN` |
| `NNN` | 13 | `SV000NNN` |
| ` sv-NNN ` | 13 | `SV000NNN` |
| `SVNNNNNN` | 4 | giữ nguyên |
| Sai: `SV_12A`, `12/001`, `SVABC` | 3 | `DQ_SID_01` |

**Định dạng `ngay_sinh`:** `yyyy-mm-dd` 21 · `dd/mm/yyyy` 21 · `dd-mm-yyyy` 18. Ngày không tồn tại: `31/02/2004`, `2004-13-01`. Có 12 dòng hợp lệ nhưng mơ hồ dd/mm ↔ mm/dd → WARNING `DQ_DOB_02`.

## 2. `payments` — 80 dòng, 8 cột

| Cột | NULL | Giá trị khác nhau | Nhận xét |
|---|---:|---:|---|
| `payment_id` | 1 | 73 | 6 giá trị lặp (trùng tuyệt đối dòng 69–74 với 1–6) |
| `student_code` | 0 | 49 | Đều dạng `SVNNNNNN`; 4 mã `SV99990x` không có trong students |
| `amount` | 0 | 38 | min −50 000, max 2 450 000; 3 dòng ≤ 0 |
| `paid_at` | 0 | 71 | 79 dạng ISO, 1 dạng `dd/mm/yyyy`; 2 không tồn tại; 2 ở năm 2030 |
| `method` | 0 | 3 | `CK` 30 · `TM` 25 · `MOMO` 25 |
| `status` | 0 | 5 | `TT` 32 · `CHO` 24 · `HUY` 22 · `UNKNOWN` 1 · `DONE` 1 |
| `updated_at` | 0 | 71 | DATETIME hợp lệ |

## 3. Đối chiếu blueprint (7 nhóm lỗi + 3 nhóm trùng)

| Nhóm | Có trong dữ liệu | Số dòng | Mã |
|---|---|---:|---|
| Lỗi mã sinh viên | ✅ | 3 | `DQ_SID_01` |
| Thiếu họ tên | ✅ | 1 | `DQ_NAME_01` |
| Ngày sinh sai | ✅ | 2 | `DQ_DOB_01` |
| Email sai | ✅ | 1 | `DQ_EMAIL_01` |
| Tiền ≤ 0 | ✅ | 3 | `DQ_AMOUNT_02` |
| Thời điểm thanh toán sai / tương lai | ✅ | 2 + 2 | `DQ_PAIDAT_01`, `DQ_PAIDAT_02` |
| Trạng thái lạ / thiếu mã thanh toán | ✅ | 2 + 1 | `DQ_STATUS_01`, `DQ_PAYID_01` |
| Trùng tuyệt đối | ✅ | 5 + 6 | `DQ_DUP_01` |
| Trùng xung đột (khác thời điểm) | ✅ | 3 | `DQ_DUP_02` |
| Thanh toán mồ côi | ✅ | 4 | `DQ_FK_01` |

Tổng: **140 thô → 105 hợp lệ (45 + 60) / 35 loại (15 + 20)**, khớp kế hoạch.

## 4. Khoảng trống của bộ dữ liệu

- Không có dòng thiếu lớp, sai `cap_nhat`, tiền không phải số, method lạ, hay trùng cùng thời điểm (`DQ_DUP_03`) — các rule này chỉ được phủ bằng unit test. Nếu muốn demo đủ, Trí có thể bổ sung vào generator (không đổi tổng 140 thì phải thay dòng khác).
- Trùng xung đột: 2/3 dòng "(conflict)" mới hơn nên **thắng** (SV000006, SV000008); SV000007 bản gốc mới hơn. Tức target sẽ có tên chứa "(conflict)" — đúng chính sách SCD1, cần lưu ý khi chụp ảnh demo.
