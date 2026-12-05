# Báo cáo nhóm — bản ghép nháp D7

> Bản làm việc, chưa phải bản nộp. Cần thống nhất cấu trúc, tránh lặp phần kết quả, bổ sung tài liệu tham khảo và thông tin môn học. Đức Anh bổ sung kết quả, so sánh và bằng chứng backup; cả nhóm xác nhận các quy tắc đang đề xuất.

---

# Bản nháp báo cáo — phần Trí: kiến trúc, triển khai và kết quả

> Bản nháp ghép báo cáo nhóm; tên trường, yêu cầu hình thức, tài liệu tham khảo và các quy tắc còn đề xuất cần cả nhóm xác nhận.

## 1. Bài toán và mục tiêu

Hồ sơ sinh viên được lưu trong CSV, còn giao dịch thanh toán nằm trong MySQL. Khi hai nguồn dùng định dạng mã sinh viên, ngày và giá trị nghiệp vụ khác nhau, việc đối chiếu thủ công dễ tốn thời gian và bỏ sót lỗi. Nhóm xây dựng pipeline ETL để trích xuất hai nguồn, chuẩn hóa và kiểm tra dữ liệu trước khi nạp sang PostgreSQL. Hệ thống lưu riêng các bản ghi bị loại cùng mã lỗi, đồng thời ghi nhật ký từng lượt chạy để đối soát.

Mục tiêu kiểm chứng là dữ liệu sạch được nạp có khóa và liên kết hợp lệ; khi chạy lại cùng dữ liệu trên cùng target, không có bản ghi đích mới hoặc cập nhật ngoài ý muốn. Dữ liệu dùng trong thí nghiệm là dữ liệu giả lập, không phải dữ liệu sinh viên thật.

## 2. Kiến trúc và luồng xử lý

```text
CSV sinh viên ─┐
               ├─ Extract → chuẩn hóa / validate / dedup → load transaction → PostgreSQL
MySQL payment ─┘                    │                         ├─ dim_student, fact_payment
                                    └─ reject theo mã lỗi     ├─ staging và reject log
                                                              └─ run log, SQL đối soát
```

CSV và MySQL được đọc cùng số thứ tự dòng nguồn để truy vết. Transform chuẩn hóa, kiểm tra và xác định bản ghi trùng; mỗi dòng được phân loại hợp lệ hoặc reject. CLI tính tỷ lệ reject và dừng trước load khi vượt 30%. Khi đạt quality gate, loader ghi staging, reject và bảng đích trong transaction, nạp sinh viên trước thanh toán để đáp ứng khóa ngoại. Run log ghi trạng thái và số dòng chèn, cập nhật, giữ nguyên. PostgreSQL dùng khóa và upsert; hệ thống được mô tả là chạy lại theo hướng idempotent, không khẳng định exactly-once.

## 3. Công nghệ và cách triển khai

Pipeline dùng Python, pandas, SQLAlchemy, PyMySQL và psycopg; Docker Compose cung cấp MySQL 8.4 nguồn và PostgreSQL 16 đích cho môi trường demo. Dữ liệu thanh toán MySQL có kiểu `DECIMAL(12,2)`; bản sửa PR #13 giữ kiểu `Decimal` từ extract để tránh chuyển qua float. Schema đích `chude02_etl` gồm hai bảng nghiệp vụ, staging, reject log và run log.

Quy trình thực nghiệm: dựng dịch vụ và dữ liệu giả lập; kiểm tra cấu hình; chạy `PYTHONPATH=src python -m etl.cli run --full`; lưu run ID, kết quả CLI và SQL. Lượt hai chạy cùng nguồn trên target đã có dữ liệu lượt đầu, không reset. Script SQL kiểm tra counts, khóa trùng, thanh toán mồ côi, hash nghiệp vụ và đối chiếu từng reject giữa hai run. Tệp `sql/README.md` hướng dẫn các lệnh cụ thể.

## 4. Kết quả thực nghiệm

| Chỉ số | Run 1 | Run 2 |
|---|---:|---:|
| Tổng nguồn | 140 | 140 |
| Hợp lệ | 105 | 105 |
| Reject | 35 | 35 |
| Insert / update / unchanged | 105 / 0 / 0 | 0 / 0 / 105 |

Hai bảng đích có 45 sinh viên và 60 thanh toán; kiểm tra ghi nhận 0 khóa trùng và 0 thanh toán mồ côi. Trong cặp chính ngày 02–03/12, checksum hai bảng không đổi giữa hai lượt (`d5_run1_evidence.md`, `d6_run2_evidence.md`). Đạo ghi nhận soát 35 reject trên target dựng độc lập trong `dq_report.md`. Sau PR #13, nhóm chạy thêm hai lượt trên database kiểm thử riêng: số liệu nạp và reject khớp, checksum sau lượt hai khớp baseline cũ (`d6_post_decimal_verification.md`).

## 5. Hạn chế và bài học

Kết quả dựa trên dữ liệu giả lập 140 dòng; không suy rộng thành đánh giá hiệu năng hay chất lượng với dữ liệu thực. Quality gate 30% và một số quy tắc nghiệp vụ cần nhóm xác nhận khi trình bày. Raw payload số tiền giữa các phiên bản trước và sau PR #13 khác kiểu JSON; cần so sánh có xét phiên bản. Bằng chứng run ID, số đếm và checksum giúp phân biệt kết quả đã quan sát với mục tiêu dự kiến. Phần đánh giá công cụ, kiểm thử upsert/rollback chi tiết và tài liệu tham khảo do các thành viên phụ trách bổ sung.


---

# Báo cáo — phần Đạo: ETL, làm sạch, mapping, dedup, chất lượng dữ liệu

> **Owner:** Đạo · **Cập nhật:** 04/12/2026 · Bản nháp để Trí ghép vào báo cáo chung (Trí chốt bản cuối).
> Mọi số liệu lấy từ `reports/d5_run1_evidence.md`, `reports/d6_run2_evidence.md`, `reports/dq_report.md` — không có số ước lượng.
> Đánh số mục là gợi ý; Trí đổi theo khung báo cáo chung.

---

## 2. Cơ sở lý thuyết

### 2.1. Tích hợp dữ liệu và ETL

Tích hợp dữ liệu là đưa dữ liệu từ nhiều hệ thống nguồn độc lập về một nơi thống nhất để có **một phiên bản sự thật**. Trong đề tài, hai nguồn tách rời là hồ sơ sinh viên (file CSV) và giao dịch thanh toán (bảng MySQL); cùng một sinh viên có thể được ghi `SV001`, `sv-001` hay `001`, nên không thể nối hai nguồn trực tiếp.

**ETL** (Extract – Transform – Load) gồm ba bước:

| Bước | Ý nghĩa | Trong dự án |
|---|---|---|
| Extract | Đọc dữ liệu thô, không sửa | `extract.py` đọc CSV và MySQL, gắn `source_row_no` để truy vết từng dòng |
| Transform | Chuẩn hóa, kiểm tra, loại trùng | `transform.py`, `validate.py`, `dedup.py` |
| Load | Ghi vào kho đích | `load.py` ghi PostgreSQL trong một transaction |

**ETL và ELT.** ELT nạp dữ liệu thô vào kho trước rồi biến đổi bằng SQL ngay trong kho; phù hợp kho cloud mạnh (BigQuery, Snowflake). Nhóm chọn ETL vì: (1) dữ liệu nhỏ (140 dòng), (2) cần chặn dữ liệu bẩn **trước** khi chạm bảng nghiệp vụ, (3) logic chuẩn hóa viết bằng Python dễ kiểm thử đơn vị. Dù vậy pipeline vẫn giữ bảng staging thô (`stg_*_raw`) như ELT để có thể soát lại.

### 2.2. Chất lượng dữ liệu (Data Quality)

Nhóm đo chất lượng theo các chiều phổ biến:

| Chiều | Câu hỏi | Rule tương ứng |
|---|---|---|
| Đầy đủ (completeness) | Trường bắt buộc có giá trị? | `DQ_NAME_01`, `DQ_PAYID_01` |
| Hợp lệ (validity) | Đúng định dạng, miền giá trị? | `DQ_SID_01`, `DQ_EMAIL_01`, `DQ_AMOUNT_02`, `DQ_STATUS_01` |
| Chính xác/hợp lý (accuracy) | Giá trị có thật, hợp lý? | `DQ_DOB_01` (31/02), `DQ_PAIDAT_02` (thanh toán ở tương lai) |
| Duy nhất (uniqueness) | Mỗi thực thể một dòng? | `DQ_DUP_01/02/03` |
| Nhất quán (consistency) | Hai nguồn khớp nhau? | `DQ_FK_01` — thanh toán phải thuộc sinh viên hợp lệ |
| Kịp thời (timeliness) | Bản nào mới nhất? | `source_updated_at` quyết định bản thắng |

Ba nguyên tắc nhóm áp dụng:

1. **Không vứt bỏ âm thầm.** Dòng bị loại được ghi vào `etl_reject_log` kèm mã lỗi, thông điệp và dòng thô gốc.
2. **Một dòng – một kết quả – một mã chính.** Mỗi dòng nguồn hoặc hợp lệ, hoặc bị loại với đúng một mã (rule đầu tiên vi phạm). Nhờ vậy luôn có `extracted = valid + rejected`.
3. **Cổng chất lượng (quality gate).** Nếu tỉ lệ loại > 30% thì dừng, không nạp — lỗi hàng loạt thường do nguồn hỏng chứ không phải dữ liệu bẩn lẻ tẻ.

### 2.3. Chuẩn hóa và ánh xạ (mapping)

Chuẩn hóa đưa nhiều cách viết của cùng một giá trị về **một dạng chuẩn duy nhất**; ánh xạ đổi mã riêng của nguồn sang từ vựng chung của kho đích. Hợp đồng dữ liệu (`docs/data_contract.md`) ghi rõ kiểu, ý nghĩa, ràng buộc của từng cột để ba thành viên làm song song mà không lệch nhau.

### 2.4. Phát hiện trùng lặp và giải quyết xung đột

- **Trùng tuyệt đối:** cùng khóa, cùng mọi giá trị → giữ một bản.
- **Trùng xung đột:** cùng khóa, khác giá trị → phải có luật chọn. Nhóm dùng **"bản cập nhật mới nhất thắng"**, tương ứng SCD loại 1 (ghi đè, không giữ lịch sử).
- **Không quyết được:** cùng khóa, khác giá trị, **cùng thời điểm cập nhật** → không đoán; cách ly (quarantine) mọi phiên bản để con người xử lý.

Yêu cầu quan trọng là **tính xác định (deterministic):** cùng đầu vào luôn cho cùng kết quả, không phụ thuộc thứ tự dòng trong file hay trong bảng. Đây là điều kiện để chạy lại pipeline mà không sinh khác biệt.

---

## 3. Thiết kế Transform và Data Quality

### 3.1. Bảng ánh xạ chính

| Nguồn | Đích | Ví dụ |
|---|---|---|
| `ma_sv`, `student_code` | `student_id` = `SV` + 6 số | ` sv-004 ` → `SV000004`; `003` → `SV000003` |
| `ngay_sinh` | `dob` ISO | `29/02/2004` → `2004-02-29`; `05/06/2004` → `2004-06-05` + cảnh báo |
| `email` | `email` chữ thường | ` Student005@Example.EDU.VN ` → `student005@example.edu.vn` |
| `lop` | `class_code` | `cntt1` → `CNTT-01` |
| `amount` | `amount` `Decimal`/`NUMERIC(12,2)` | `1200000` → `1200000.00` (không dùng float) |
| `method` | `CK/TM/MOMO` → `BANK_TRANSFER/CASH/EWALLET` | |
| `status` | `TT/CHO/HUY` → `SUCCESS/PENDING/CANCELLED` | |
| `cap_nhat`, `updated_at`, `paid_at` | `timestamptz` gắn `+07:00` | `2026-11-20 08:30:00` → `2026-11-20T08:30:00+07:00` |

Đầy đủ: `docs/mapping.md`.

**Ngày mơ hồ.** `05/06/2004` có thể là 5/6 hoặc 6/5. Nhóm quy ước đọc **ngày trước tháng** (chuẩn Việt Nam), vẫn giữ dòng nhưng gắn cảnh báo `DQ_DOB_02`. Run 1 có **12** sinh viên hợp lệ mang cảnh báo này — số liệu để cán bộ kiểm tra lại nếu cần, không làm mất dữ liệu.

### 3.2. Danh mục 18 rule

17 rule ERROR (loại dòng) + 1 rule WARNING (`DQ_DOB_02`). Danh sách đầy đủ ở Phụ lục A. Thứ tự kiểm cố định — sinh viên: mã → họ tên → ngày sinh → email → lớp → thời điểm cập nhật; thanh toán: mã giao dịch → mã SV → số tiền → thời điểm → phương thức → trạng thái → cập nhật. Sau đó mới xử lý trùng, cuối cùng kiểm khóa ngoại.

### 3.3. Thứ tự xử lý

```text
Dòng thô ──► kiểm từng dòng (14 rule) ──► loại trùng (DUP_01/02/03) ──► kiểm khóa ngoại (FK_01) ──► hợp lệ
                 │                              │                               │
                 └──────────────── etl_reject_log (1 dòng, 1 mã chính) ◄────────┘
```

Kiểm khóa ngoại **sau** dedup vì một sinh viên bị cách ly (`DQ_DUP_03`) thì thanh toán của họ cũng phải bị loại (`DQ_FK_01`) — có test riêng cho trường hợp này.

### 3.4. Kiểm thử

- 18 case trong `docs/test_matrix.md` (TC01–TC18), mỗi case trỏ tới test tự động.
- Test biên: ngày mơ hồ, ba phiên bản cùng khóa, bản mới hơn nhưng sai không thay được bản cũ đúng, chạy hai lần với thứ tự dòng khác nhau cho cùng kết quả.
- Test "bản thiết kế": chạy toàn bộ 140 dòng phải ra đúng 105 / 35 và đúng số lượng từng mã.
- CI GitHub Actions chạy lint + test trên Python 3.12, 3.13, 3.14 cho mỗi PR.

---

## 4. Kết quả chất lượng dữ liệu

### 4.1. Ba con số

| | |
|---|---|
| **140 → 105** | 140 bản ghi thô (60 sinh viên + 80 thanh toán), 105 bản ghi sạch vào kho (45 + 60) |
| **35** | 35 bản ghi sai/trùng bị chặn, mỗi bản có mã lỗi, tỉ lệ 25% < ngưỡng 30% |
| **0** | 0 khóa trùng, 0 thanh toán mồ côi; Run 2: 0 chèn, 0 cập nhật, 105 giữ nguyên |

### 4.2. Bảng điểm chất lượng (DQ scorecard) — Run 1

| Nguồn | Thô | Hợp lệ | Loại | Tỉ lệ hợp lệ |
|---|---:|---:|---:|---:|
| Sinh viên | 60 | 45 | 15 | 75,0% |
| Thanh toán | 80 | 60 | 20 | 75,0% |
| **Tổng** | **140** | **105** | **35** | **75,0%** |

| Nhóm lỗi | Mã | Sinh viên | Thanh toán | Tổng |
|---|---|---:|---:|---:|
| Sai định dạng / giá trị | `SID_01`, `NAME_01`, `DOB_01`, `EMAIL_01`, `PAYID_01`, `AMOUNT_02`, `PAIDAT_01`, `STATUS_01` | 7 | 8 | 15 |
| Trùng tuyệt đối | `DUP_01` | 5 | 6 | 11 |
| Trùng xung đột (bản cũ bị thay) | `DUP_02` | 3 | 0 | 3 |
| Thanh toán mồ côi | `FK_01` | — | 4 | 4 |
| Thanh toán ở tương lai | `PAIDAT_02` | — | 2 | 2 |
| **Tổng** | | **15** | **20** | **35** |

Chi tiết theo mã: sinh viên `SID_01` ×3, `DOB_01` ×2, `EMAIL_01` ×1, `NAME_01` ×1, `DUP_01` ×5, `DUP_02` ×3; thanh toán `AMOUNT_02` ×3, `DUP_01` ×6, `FK_01` ×4, `PAIDAT_01` ×2, `PAIDAT_02` ×2, `PAYID_01` ×1, `STATUS_01` ×2.

**Ba ví dụ lỗi thật** (từ `etl_reject_log`):

| Dòng | Giá trị thô | Mã | Vì sao |
|---|---|---|---|
| students #49 | `ngay_sinh = 31/02/2004` | `DQ_DOB_01` | Tháng 2 không có ngày 31 |
| payments #75 | `student_code = SV999901` | `DQ_FK_01` | Không có sinh viên này — nếu nạp sẽ thành khoản thu "không chủ" |
| students #6 | Cùng `SV000006` với dòng 58, dữ liệu khác, cập nhật cũ hơn | `DQ_DUP_02` | Bản mới hơn (dòng 58) thắng |

### 4.3. Soát từng bản ghi bị loại

Đạo dựng lại kho trên máy riêng, chạy Run 1 rồi Run 2 không reset, rồi đối chiếu **từng dòng** `etl_reject_log` (`reports/dq_report.md`):

- 35/35 dòng bị loại đúng là 35 dòng lỗi cố ý của bộ sinh dữ liệu → **không loại oan, không lọt lỗi**.
- Run 1 và Run 2 loại cùng 35 dòng, cùng mã, cùng thông điệp, cùng dòng thô → reject **xác định**, không nhân đôi log.
- Checksum SHA-256 của `dim_student` và `fact_payment` trùng với lượt chạy của Trí → kết quả **tái lập được** trên máy khác.

---

## Phụ lục A — 18 rule chất lượng dữ liệu

| # | Mã | Nguồn | Severity | Điều kiện vi phạm |
|---|---|---|---|---|
| 1 | `DQ_SID_01` | cả hai | ERROR | Mã SV không chuẩn hóa được về `SV` + 6 số |
| 2 | `DQ_NAME_01` | SV | ERROR | Họ tên rỗng |
| 3 | `DQ_DOB_01` | SV | ERROR | Ngày sinh rỗng, sai dạng, không tồn tại |
| 4 | `DQ_DOB_02` | SV | WARNING | Ngày sinh mơ hồ dd/mm ↔ mm/dd (giữ dòng) |
| 5 | `DQ_EMAIL_01` | SV | ERROR | Email rỗng/sai dạng |
| 6 | `DQ_CLASS_01` | SV | ERROR | Mã lớp rỗng/sai dạng |
| 7 | `DQ_UPDATED_01` | cả hai | ERROR | Thời điểm cập nhật rỗng/sai dạng |
| 8 | `DQ_PAYID_01` | TT | ERROR | Mã giao dịch rỗng |
| 9 | `DQ_AMOUNT_01` | TT | ERROR | Số tiền không phải số, > 2 số lẻ, vượt `NUMERIC(12,2)` |
| 10 | `DQ_AMOUNT_02` | TT | ERROR | Số tiền ≤ 0 |
| 11 | `DQ_PAIDAT_01` | TT | ERROR | Thời điểm thanh toán rỗng/sai/không tồn tại |
| 12 | `DQ_PAIDAT_02` | TT | ERROR | Thời điểm thanh toán ở tương lai |
| 13 | `DQ_METHOD_01` | TT | ERROR | Phương thức không có trong bảng ánh xạ |
| 14 | `DQ_STATUS_01` | TT | ERROR | Trạng thái không có trong bảng ánh xạ |
| 15 | `DQ_DUP_01` | cả hai | ERROR | Trùng tuyệt đối — giữ dòng nguồn nhỏ nhất |
| 16 | `DQ_DUP_02` | cả hai | ERROR | Trùng xung đột — bản cũ hơn bị loại |
| 17 | `DQ_DUP_03` | cả hai | ERROR | Trùng xung đột cùng thời điểm — cách ly mọi bản |
| 18 | `DQ_FK_01` | TT | ERROR | Thanh toán của sinh viên không hợp lệ/không tồn tại |

## Phụ lục B — Tài liệu liên quan trong repo

`docs/data_contract.md` · `docs/mapping.md` · `docs/dq_rules.md` · `docs/data_profile.md` · `docs/test_matrix.md` · `docs/data_dictionary.md` · `reports/dq_report.md`

## Phụ lục C — Quyết định còn ở trạng thái đề xuất

Cần ghi rõ trong báo cáo nếu nhóm chưa chốt: (1) mã phương thức lạ bị loại thay vì đổi sang `OTHER`; (2) cảnh báo không ghi vào `etl_reject_log`; (3) mã lớp dạng `CNTT-01`; (4) giờ nguồn `+07:00`; (5) ngưỡng quality gate 30%.


---

## Phần cần bổ sung trước khi nộp

- Kết quả kiểm thử upsert/rollback, đối soát cuối và bảng so sánh script/on-prem/cloud — Đức Anh.
- Bằng chứng sao lưu và khôi phục, tài liệu tham khảo, hình minh họa và định dạng theo yêu cầu môn học.
- Soát số liệu theo đúng cặp run và phiên bản; thống nhất cách đánh số mục, sửa trùng lặp, xuất và kiểm tra PDF.
