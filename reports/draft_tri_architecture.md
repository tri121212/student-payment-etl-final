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
