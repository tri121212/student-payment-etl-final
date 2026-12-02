# D4 evidence — Transform, validate, dedup (Đạo)

**Ngày:** 02/12/2026 · **Môi trường:** macOS, Python 3.12, pandas 2.x
**Đầu vào:** `data/raw/students.csv` (60 dòng) + `build_payments()` của `scripts/generate_data.py` (80 dòng, cùng nội dung `payments_seed.sql`). Chưa chạy qua MySQL/PostgreSQL thật.

## 1. Lệnh

```bash
PYTHONPATH=src python -m pytest -q tests/test_transform.py tests/test_validate.py tests/test_dedup.py tests/test_transform_blueprint.py
```

## 2. Kết quả

| Nguồn | Thô | Hợp lệ | Loại |
|---|---:|---:|---:|
| students | 60 | 45 | 15 |
| payments | 80 | 60 | 20 |
| **Tổng** | **140** | **105** | **35** |

- Quality gate: 35/140 = 25% ≤ 30% → qua.
- `student_id`, `payment_id` trong tập hợp lệ: duy nhất; mọi payment hợp lệ trỏ tới sinh viên hợp lệ.
- 12 sinh viên hợp lệ có WARNING `DQ_DOB_02` (ngày mơ hồ), vẫn được giữ.
- Ghép thử với `load_batch` của nhánh `feat/d4-postgresql-upsert` (mock engine): nhận đủ 45 + 60 dòng hợp lệ và 35 reject. Trên `main` test này tự bỏ qua vì loader D3 chưa nhận reject.

## 3. Soát 35 bản ghi bị loại

Đối chiếu với nhóm lỗi cố ý trong generator: dòng 46–52 (7 lỗi định dạng), 53–57 (5 trùng tuyệt đối), 6/8/59 (3 trùng xung đột) bên students; 61–68 (8 lỗi), 69–74 (6 trùng), 75–78 (4 mồ côi), 79–80 (2 tương lai) bên payments. **Không có dòng hợp lệ bị loại oan.**

| Nguồn | Dòng | Mã | Thông điệp |
|---|---:|---|---|
| students | 6 | `DQ_DUP_02` | Trùng khóa, khác dữ liệu, cũ hơn bản ghi thắng: student_id=SV000006, thua dòng 58 |
| students | 8 | `DQ_DUP_02` | Trùng khóa, khác dữ liệu, cũ hơn bản ghi thắng: student_id=SV000008, thua dòng 60 |
| students | 46 | `DQ_SID_01` | Mã sinh viên rỗng hoặc không chuẩn hóa được về SV + 6 số: 'SV_12A' |
| students | 47 | `DQ_SID_01` | Mã sinh viên rỗng hoặc không chuẩn hóa được về SV + 6 số: '12/001' |
| students | 48 | `DQ_SID_01` | Mã sinh viên rỗng hoặc không chuẩn hóa được về SV + 6 số: 'SVABC' |
| students | 49 | `DQ_DOB_01` | Ngày sinh rỗng, sai định dạng hoặc không tồn tại: '31/02/2004' |
| students | 50 | `DQ_DOB_01` | Ngày sinh rỗng, sai định dạng hoặc không tồn tại: '2004-13-01' |
| students | 51 | `DQ_EMAIL_01` | Email rỗng hoặc sai định dạng: 'dung@' |
| students | 52 | `DQ_NAME_01` | Họ tên rỗng |
| students | 53 | `DQ_DUP_01` | Trùng tuyệt đối với bản ghi có source_row_no nhỏ hơn: student_id=SV000001, giống dòng 1 |
| students | 54 | `DQ_DUP_01` | Trùng tuyệt đối với bản ghi có source_row_no nhỏ hơn: student_id=SV000002, giống dòng 2 |
| students | 55 | `DQ_DUP_01` | Trùng tuyệt đối với bản ghi có source_row_no nhỏ hơn: student_id=SV000003, giống dòng 3 |
| students | 56 | `DQ_DUP_01` | Trùng tuyệt đối với bản ghi có source_row_no nhỏ hơn: student_id=SV000004, giống dòng 4 |
| students | 57 | `DQ_DUP_01` | Trùng tuyệt đối với bản ghi có source_row_no nhỏ hơn: student_id=SV000005, giống dòng 5 |
| students | 59 | `DQ_DUP_02` | Trùng khóa, khác dữ liệu, cũ hơn bản ghi thắng: student_id=SV000007, thua dòng 7 |
| payments | 61 | `DQ_AMOUNT_02` | Số tiền nhỏ hơn hoặc bằng 0: -50000 |
| payments | 62 | `DQ_AMOUNT_02` | Số tiền nhỏ hơn hoặc bằng 0: 0 |
| payments | 63 | `DQ_AMOUNT_02` | Số tiền nhỏ hơn hoặc bằng 0: -1 |
| payments | 64 | `DQ_STATUS_01` | Trạng thái thanh toán không có trong bảng ánh xạ: 'UNKNOWN' |
| payments | 65 | `DQ_STATUS_01` | Trạng thái thanh toán không có trong bảng ánh xạ: 'DONE' |
| payments | 66 | `DQ_PAIDAT_01` | Thời điểm thanh toán rỗng, sai định dạng hoặc không tồn tại: '2026-13-01 10:00:00' |
| payments | 67 | `DQ_PAIDAT_01` | Thời điểm thanh toán rỗng, sai định dạng hoặc không tồn tại: '31/02/2026 10:00:00' |
| payments | 68 | `DQ_PAYID_01` | Mã thanh toán rỗng |
| payments | 69 | `DQ_DUP_01` | Trùng tuyệt đối với bản ghi có source_row_no nhỏ hơn: payment_id=PAY000001, giống dòng 1 |
| payments | 70 | `DQ_DUP_01` | Trùng tuyệt đối với bản ghi có source_row_no nhỏ hơn: payment_id=PAY000002, giống dòng 2 |
| payments | 71 | `DQ_DUP_01` | Trùng tuyệt đối với bản ghi có source_row_no nhỏ hơn: payment_id=PAY000003, giống dòng 3 |
| payments | 72 | `DQ_DUP_01` | Trùng tuyệt đối với bản ghi có source_row_no nhỏ hơn: payment_id=PAY000004, giống dòng 4 |
| payments | 73 | `DQ_DUP_01` | Trùng tuyệt đối với bản ghi có source_row_no nhỏ hơn: payment_id=PAY000005, giống dòng 5 |
| payments | 74 | `DQ_DUP_01` | Trùng tuyệt đối với bản ghi có source_row_no nhỏ hơn: payment_id=PAY000006, giống dòng 6 |
| payments | 75 | `DQ_FK_01` | Thanh toán trỏ tới sinh viên không có trong tập hợp lệ: SV999901 |
| payments | 76 | `DQ_FK_01` | Thanh toán trỏ tới sinh viên không có trong tập hợp lệ: SV999902 |
| payments | 77 | `DQ_FK_01` | Thanh toán trỏ tới sinh viên không có trong tập hợp lệ: SV999903 |
| payments | 78 | `DQ_FK_01` | Thanh toán trỏ tới sinh viên không có trong tập hợp lệ: SV999904 |
| payments | 79 | `DQ_PAIDAT_02` | Thời điểm thanh toán ở tương lai so với lúc chạy: 2030-01-01T10:00:00+07:00 |
| payments | 80 | `DQ_PAIDAT_02` | Thời điểm thanh toán ở tương lai so với lúc chạy: 2030-01-02T10:00:00+07:00 |

Trùng xung đột: SV000006 và SV000008 lấy bản "(conflict)" vì mới hơn (dòng gốc 6, 8 bị loại); SV000007 giữ bản gốc (dòng 59 cũ hơn bị loại).

File CSV đầy đủ có thể xuất bằng `etl.validate.write_reject_csv(...)` ra `reports/02_transform_rejected.csv` (bị `.gitignore`).
