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
