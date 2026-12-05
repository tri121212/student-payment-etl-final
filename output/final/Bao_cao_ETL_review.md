# BÁO CÁO ĐỒ ÁN: TÍCH HỢP VÀ CHUẨN HÓA DỮ LIỆU THANH TOÁN SINH VIÊN

Nhóm: Trí - Đạo - Đức Anh | Môn: Nhập môn Tích hợp Hệ thống | 05/12/2026

Bản phục vụ rà soát nhóm: cần điền thông tin trường, lớp, giảng viên và xác nhận yêu cầu hình thức trước khi nộp. Không đưa dữ liệu sinh viên thật vào báo cáo.

## Tóm tắt

Nhóm xây dựng pipeline ETL tích hợp dữ liệu hồ sơ sinh viên từ CSV và thanh toán từ MySQL vào PostgreSQL. Trên bộ dữ liệu giả lập 140 dòng, hệ thống nhận 105 dòng hợp lệ và loại 35 dòng có mã lỗi. Với cặp kiểm thử ngày 05/12 sau sửa lỗi Decimal, lượt một thêm 105 dòng; lượt hai chạy cùng nguồn và cùng target cho 0 thêm, 0 cập nhật, 105 giữ nguyên. PostgreSQL có 45 sinh viên, 60 thanh toán, không có khóa trùng hoặc thanh toán mồ côi; checksum nghiệp vụ trước và sau lượt hai không đổi [1]. Kết quả mô tả thí nghiệm nhỏ, không phải đánh giá hiệu năng production.

## 1. Bài toán và mục tiêu

Hai nguồn độc lập có cách biểu diễn mã sinh viên, ngày và trạng thái khác nhau. Đối chiếu thủ công dễ thiếu liên kết hoặc nhầm giữa bản ghi hợp lệ và bản trùng. Mục tiêu là xây dựng một quy trình có thể chạy lại, chuẩn hóa hai nguồn, phân loại lỗi có thể truy vết và cung cấp kho đích với khóa chính, khóa ngoại. Bản ghi sai không bị xóa âm thầm mà lưu vào nhật ký từ chối. Dữ liệu dùng trong đồ án được sinh giả lập.

## 2. Kiến trúc và phạm vi

CSV sinh viên và bảng MySQL payments đi qua Extract, chuẩn hóa, xác thực, xử lý trùng, quality gate và Load sang PostgreSQL. Khi vượt ngưỡng từ chối 30%, CLI dừng trước khi ghi. Sau khi gate đạt, loader ghi dữ liệu thô vào staging, log từ chối và dữ liệu hợp lệ trong transaction; sinh viên được nạp trước thanh toán. Bảng etl_run_log ghi trạng thái và số lượng của từng lần chạy.

Công nghệ triển khai gồm Python, pandas, SQLAlchemy, PyMySQL, psycopg, MySQL 8.4 và PostgreSQL 16 chạy bằng Docker Compose. Đích có dim_student và fact_payment, cùng các bảng staging và nhật ký. Chi tiết schema và cách chạy có trong README và sql/postgresql/01_schema.sql [2].

## 3. Thiết kế dữ liệu và chất lượng

Mã sinh viên được đưa về dạng SV kèm 6 chữ số; ngày theo ISO sau khi ưu tiên ngày/tháng; số tiền dùng Decimal và NUMERIC(12,2). Mã phương thức và trạng thái được ánh xạ theo hợp đồng. Mỗi dòng có số thứ tự nguồn để truy vết. Quy tắc hiện thực trong code và các điểm còn cần nhóm xác nhận được nêu trong docs/dq_rules.md [3].

Các lỗi chính gồm mã hoặc ngày không hợp lệ, số tiền không hợp lệ, trùng tuyệt đối, xung đột và thanh toán không có sinh viên hợp lệ. Với trùng xung đột, bản mới hơn được chọn; trường hợp xung đột cùng thời điểm được cách ly theo quy tắc. Ngày mơ hồ được cảnh báo thay vì từ chối. Tổng hợp thử nghiệm có 12 cảnh báo ngày mơ hồ đối với sinh viên hợp lệ [4].

## 4. Kiểm thử và kết quả

Bộ kiểm thử tự động trên clone mới đạt 87 test. Clone được chạy trên hai container và cổng riêng để tránh tác động tới database bằng chứng đang có. Các bước gồm cài dependencies, seed dữ liệu demo, dry-run và hai lần full liên tiếp [1].

| Chỉ tiêu | Lượt 1 | Lượt 2 |
|---|---|---|
| Dòng nguồn | 140 | 140 |
| Hợp lệ | 105 | 105 |
| Từ chối | 35 | 35 |
| Thêm | 105 | 0 |
| Cập nhật | 0 | 0 |
| Giữ nguyên | 0 | 105 |

Cả hai lượt thành công, tỷ lệ reject 25% dưới ngưỡng 30%. Hai bảng đích có 45 và 60 dòng. Cả trước và sau lượt hai, số khóa trùng và thanh toán mồ côi đều bằng 0. Hash SHA-256 của dim_student là c8c84c29f566bcc7992cac39ea050ddc0f23797a3fd71ac8f509f7484e5605d9; của fact_payment là 66ae2f032d18b953a8599078464431c143beecb4bc5d7ff3777b8ca035ba4406 [1].

Đạo đã ghi nhận đối chiếu các dòng reject trên target dựng riêng, với 15 reject sinh viên và 20 reject thanh toán; báo cáo DQ trình bày cách phân loại [4]. Các lượt thử này là các bộ bằng chứng khác nhau: không dùng checksum của cặp này làm snapshot giữa hai lượt chạy khác. Cặp ngày 04/12 không lưu checksum ở giữa hai lượt; cặp 05/12 đã lưu [1].

## 5. So sánh phương án tích hợp

Đây là so sánh định tính theo phạm vi đồ án, không phải benchmark hoặc báo giá. SSIS và AWS Glue chưa được nhóm triển khai trong thử nghiệm. SSIS là nền tảng tích hợp có công cụ đồ họa và quản lý package [5]. AWS Glue là dịch vụ tích hợp dữ liệu serverless, hỗ trợ xây dựng và theo dõi job [6].

| Tiêu chí | Python của nhóm | SSIS on-prem | AWS Glue |
|---|---|---|---|
| Môi trường | Máy và container do nhóm vận hành | Hạ tầng SQL Server tổ chức vận hành | Dịch vụ AWS serverless |
| Xây dựng | Python, SQL | Package, công cụ đồ họa và mở rộng code | Giao diện hoặc script job |
| Nguồn và đích | CSV, MySQL, PostgreSQL theo code | Nhiều nguồn/đích qua thành phần kết nối | Nhiều nguồn/đích qua kết nối Glue |
| Rule nghiệp vụ | Nhóm tự cài và kiểm thử | Dùng transformation và thành phần tùy biến | Dùng transformation và script |
| Lập lịch | Cần thiết lập ngoài pipeline hiện tại | Có thể tích hợp lịch chạy theo hạ tầng | Có lịch chạy, sự kiện và job |
| Giám sát | Run log và SQL của nhóm | SSIS Catalog và công cụ quản trị | Công cụ theo dõi job của AWS |
| Mở rộng | Phụ thuộc môi trường và code | Phụ thuộc cấu hình hạ tầng | Dịch vụ có khả năng mở rộng |
| Chi phí | Hạ tầng và công bảo trì do nhóm chịu | Phụ thuộc bản quyền và hạ tầng | Phụ thuộc mức sử dụng và dịch vụ liên quan |
| Vận hành | Nhóm tự cấu hình và sao lưu | Tổ chức vận hành máy chủ | Nhà cung cấp quản lý hạ tầng dịch vụ |
| Phù hợp | Demo nhỏ, rule minh bạch, dễ test | Môi trường đã có hệ sinh thái SQL Server | Nhu cầu tích hợp trong hệ sinh thái AWS |

Kết luận cho bài này: Python phù hợp phạm vi thử nghiệm nhỏ và cho phép nhóm giải thích từng bước. Việc chọn nền tảng thật cần thử nghiệm, đánh giá chi phí, vận hành, an toàn và yêu cầu thực tế; bảng trên chưa thay thế đánh giá đó.

## 6. Sao lưu, khôi phục và giới hạn

Hướng dẫn sao lưu PostgreSQL và khôi phục sang database mới nằm tại docs/d7_backup.md [7]. Đức Anh ghi nhận đã thử trên bộ demo dựng lại, nhưng dump và log nằm trên máy của bạn ấy; nhóm cần lấy và đối chiếu chúng trước khi coi backup trong bộ nộp đã được xác minh. Không đưa mật khẩu hoặc dữ liệu cá nhân thật vào repo.

Bộ dữ liệu nhỏ và tổng hợp; các ngưỡng và quy ước được cài cho demo cần nhóm xác nhận. Chưa đánh giá tải lớn, vận hành dài hạn hoặc hạ tầng cloud. Pipeline hướng tới chạy lại idempotent, không khẳng định exactly-once. Raw payload tiền giữa các phiên bản trước/sau sửa Decimal có khác biệt về kiểu JSON.

## 7. Kết luận và hướng phát triển

Đồ án thể hiện một luồng tích hợp hai nguồn có kiểm tra chất lượng, nhật ký từ chối, nạp có transaction và bằng chứng chạy lại. Hướng tiếp theo là xác nhận quy ước nghiệp vụ, kiểm tra dữ liệu và yêu cầu thực tế, cải thiện giám sát/lập lịch, rồi đánh giá hiệu năng và bảo mật trên môi trường phù hợp.

## Tài liệu tham khảo

[1] reports/d7_clean_clone_evidence.md; reports/d7_clean_clone_before.txt; reports/d7_clean_clone_after.txt.
[2] README.md; sql/postgresql/01_schema.sql; src/etl/cli.py; src/etl/load.py.
[3] docs/data_contract.md; docs/mapping.md; docs/dq_rules.md.
[4] reports/dq_report.md; docs/test_matrix.md.
[5] Microsoft, SQL Server Integration Services: https://learn.microsoft.com/en-us/sql/integration-services/sql-server-integration-services?view=sql-server-ver17
[6] AWS, What is AWS Glue?: https://docs.aws.amazon.com/glue/latest/dg/what-is-glue.html
[7] docs/d7_backup.md.
