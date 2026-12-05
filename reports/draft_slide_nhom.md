# Slide nhóm — bản ghép nội dung nháp D7

> Đây là nội dung để dựng file trình chiếu, chưa phải slide hoàn chỉnh. Sắp xếp và đánh số lại sau khi ghép; bổ sung phần so sánh, kết quả và hình của Đức Anh.

---

# Nội dung nháp slide — phần Trí

> Nội dung để nhóm ghép vào bộ slide; chưa phải file trình chiếu hoàn chỉnh.

## Slide 1 — Vấn đề và kết quả
- Hồ sơ sinh viên CSV và thanh toán MySQL phân tán, định dạng chưa đồng nhất.
- ETL chuẩn hóa, phân loại và nạp dữ liệu demo sang PostgreSQL.
- Kết quả: 140 nguồn → 105 hợp lệ, 35 reject; chạy lại không thêm bản ghi đích.

## Slide 2 — Mục tiêu và phạm vi
- Hai nguồn, target có khóa và liên kết, nhật ký reject/run.
- Minh chứng chạy lại: 0 insert, 0 update, 105 unchanged.
- Dữ liệu giả lập; không trình bày đây là kết quả production.

## Slide 3 — Kiến trúc
- CSV sinh viên + MySQL payments → extract → chuẩn hóa, kiểm tra, dedup.
- Quality gate → PostgreSQL staging, reject log, dim_student, fact_payment, run log.
- SQL kiểm tra số lượng, duplicate, orphan và SHA-256 nghiệp vụ.

## Slide 4 — Cách triển khai
- Python/pandas/SQLAlchemy; MySQL 8.4 và PostgreSQL 16 qua Docker Compose.
- CLI có dry-run và full; từ PR #13, giữ Decimal khi đọc số tiền.
- Mỗi lượt có run ID; load transaction, sinh viên trước thanh toán.

## Slide 5 — Run 1 và Run 2
- Run 1: 140 nguồn, 105 hợp lệ, 35 reject, 105 insert.
- Run 2 cùng target: 0 insert, 0 update, 105 unchanged, 35 reject.
- 45 sinh viên + 60 thanh toán; 0 trùng khóa và 0 mồ côi; checksum ổn định ở cặp gốc.
- Nguồn: `d5_run1_evidence.md`, `d6_run2_evidence.md`.

## Slide 6 — Kiểm tra sau sửa Decimal
- Hai lượt trên database riêng, không reset giữa hai lượt: 105 insert rồi 105 unchanged.
- SQL xác nhận reject cùng nguồn/dòng/mã và đếm đúng; checksum sau lượt 2 khớp baseline cũ.
- Nguồn: `d6_post_decimal_verification.md`.

## Slide 7 — Bài học và giới hạn
- Dữ liệu giả lập nhỏ; không công bố kết quả này như benchmark production.
- Lưu bằng chứng và phiên bản xử lý; raw payload thay đổi kiểu JSON sau PR #13.
- Các đề xuất DQ và nội dung so sánh công cụ cần cả nhóm xác nhận.


---

# Slide 9–10 — nội dung (Đạo)

> Trí làm template; Đạo đưa nội dung. Số liệu từ Run 1/Run 2.

## Slide 9 — Làm sạch dữ liệu: 18 rule, 1 mã lỗi cho mỗi dòng

**Tiêu đề:** "Chặn 35 bản ghi lỗi — mỗi bản có lý do"

Trái — luồng 3 bước (1 hình):
`kiểm từng dòng` → `loại trùng` → `kiểm khóa ngoại` → 105 hợp lệ / 35 vào `etl_reject_log`

Phải — 3 ví dụ lỗi thật:

| Giá trị thô | Mã | |
|---|---|---|
| `31/02/2004` | `DQ_DOB_01` | Ngày không tồn tại |
| `SV999901` | `DQ_FK_01` | Thanh toán không có chủ |
| `SV000006` ×2, khác dữ liệu | `DQ_DUP_02` | Bản mới hơn thắng |

Chân slide: ` sv-004 ` → `SV000004` · `cntt1` → `CNTT-01` · `CK` → `BANK_TRANSFER`

**Lời nói (≈40 giây):** "Hai nguồn ghi mã sinh viên theo nhiều kiểu, nên bước đầu là chuẩn hóa. Sau đó mỗi dòng đi qua 18 rule; dòng sai bị chặn nhưng không mất — nó nằm trong reject log cùng mã lỗi và dòng gốc. Ví dụ ngày 31/02 bị chặn, thanh toán của sinh viên không tồn tại bị chặn, còn khi một sinh viên có hai bản khác nhau thì bản cập nhật mới hơn thắng."

## Slide 10 — Data quality scorecard

**Tiêu đề:** "140 → 105 sạch, 35 bị chặn, 0 trùng"

Biểu đồ cột ngang (hoặc bảng) — 35 reject theo nhóm:

| Nhóm | Số |
|---|---:|
| Sai định dạng / giá trị | 15 |
| Trùng tuyệt đối | 11 |
| Trùng xung đột | 3 |
| Thanh toán mồ côi | 4 |
| Thanh toán ở tương lai | 2 |

Ô số lớn: **75% hợp lệ** · **25% loại < ngưỡng 30%** · **12 cảnh báo ngày mơ hồ (giữ lại)**

Dòng cuối: "Run 1 và Run 2 loại đúng cùng 35 dòng — không loại oan, không nhân đôi log."

**Lời nói (≈30 giây):** "Đây là bảng điểm chất lượng. 35 bản ghi bị chặn đúng bằng 35 lỗi nhóm cố ý cài vào dữ liệu — em đã soát từng dòng, không có dòng tốt nào bị loại oan. Tỉ lệ loại 25%, dưới ngưỡng dừng 30%."


---

## Phần còn thiếu

- Kết quả và đối soát cuối, so sánh script/on-prem/cloud, hạn chế và backup — Đức Anh.
- Sơ đồ kiến trúc, hình evidence, phân công thuyết trình và file trình chiếu hoàn chỉnh.
