# D7 Sao lưu và khôi phục PostgreSQL

Trước khi sao lưu target demo, lưu kết quả `03_verify.sql` cùng hai run ID của bộ bằng chứng cần giữ. Dùng cặp UUID đã ghi trong báo cáo tương ứng. [Bằng chứng Run 2](../reports/d6_run2_evidence.md) · [Kiểm thử sau sửa Decimal](../reports/d6_post_decimal_verification.md)

## Tạo bản sao lưu

Trong PowerShell, sau khi cấu hình kết nối PostgreSQL, thay tên database và đường dẫn cục bộ trong ví dụ. Dùng bộ công cụ PostgreSQL phù hợp với phiên bản máy chủ. Bản dump chứa toàn bộ schema ETL, gồm dữ liệu thô và nhật ký, nên lưu cùng bằng chứng ở máy.

```powershell
pg_dump --dbname=chude02 --schema=chude02_etl --format=custom --file=chude02_etl.dump
Get-FileHash -LiteralPath .\chude02_etl.dump -Algorithm SHA256
pg_restore --list chude02_etl.dump
```

## Khôi phục và đối soát

Chọn một tên database mới và trống trên máy thử. Chạy từng lệnh và chỉ tiếp tục nếu lệnh trước thành công. Dùng `--single-transaction` để rollback toàn bộ restore nếu có lỗi.

```powershell
psql -X -v ON_ERROR_STOP=1 --dbname=postgres -c "CREATE DATABASE chude02_restore_check"
pg_restore --dbname=chude02_restore_check --single-transaction --no-owner --no-privileges chude02_etl.dump
psql -X -v ON_ERROR_STOP=1 --dbname=chude02_restore_check -f sql/postgresql/03_verify.sql
psql -X -v ON_ERROR_STOP=1 --dbname=chude02_restore_check -v "run_1_id=$env:RUN_1_ID" -v "run_2_id=$env:RUN_2_ID" -f sql/postgresql/checks/verify_run_pair.sql
```

Đặt `RUN_1_ID` và `RUN_2_ID` bằng UUID đã lưu trước khi chạy kiểm tra cặp lượt. Với bộ demo, đối chiếu **45 sinh viên**, **60 thanh toán**, **0 khóa trùng**, **0 thanh toán thiếu sinh viên**, **35 reject mỗi lượt** và `run_pair_matches = t`. Hai mã SHA-256 nghiệp vụ sau restore phải khớp snapshot trước dump. Giữ cả kết quả đối soát và SHA-256 của file dump trong bộ bàn giao cục bộ.
