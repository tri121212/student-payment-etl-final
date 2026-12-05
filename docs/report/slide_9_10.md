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
