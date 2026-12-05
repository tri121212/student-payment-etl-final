# D7 — Kiểm tra clone sạch và chạy lại sau sửa Decimal

Ngày 05/12/2026, clone từ GitHub tại commit `d5ca6c6`; tạo `.env` từ `.env.example`, môi trường ảo Python và cài `requirements.txt`. Dựng MySQL 8.4 và PostgreSQL 16, seed dữ liệu demo và chạy CLI theo README.

Để không ảnh hưởng container và target bằng chứng sẵn có trên máy, bản thử đổi riêng tên Compose project/container và cổng MySQL `13316`, PostgreSQL `55442` trong clone tạm. Vì vậy kết quả xác nhận quy trình trên môi trường tách biệt có chỉnh tên và cổng; không khẳng định đã kiểm thử nguyên xi tên/cổng mặc định trên máy trống.

- Hai container healthy; dry-run `VALIDATED`: 140 nguồn, 105 hợp lệ, 35 reject.
- Full run 1 `ff7f7bdc-31e9-4373-89d5-2e3fc22042f5`: `SUCCESS`, insert/update/unchanged = 105/0/0.
- Full run 2 `3a626dbd-2bdb-43ad-b30c-9eb575304ffd`: `SUCCESS`, cùng nguồn và target, không reset; insert/update/unchanged = 0/0/105; 35 reject.
- SQL trước run 2 và sau run 2: 45 sinh viên, 60 thanh toán, 0 khóa trùng, 0 orphan. Hash nghiệp vụ đều không đổi.
- `pytest -q`: 87 passed trong môi trường ảo mới.

| Bảng | SHA-256 trước và sau run 2 |
|---|---|
| `dim_student` | `c8c84c29f566bcc7992cac39ea050ddc0f23797a3fd71ac8f509f7484e5605d9` |
| `fact_payment` | `66ae2f032d18b953a8599078464431c143beecb4bc5d7ff3777b8ca035ba4406` |

Các snapshot SQL tổng hợp lưu ở `d7_clean_clone_before.txt` và `d7_clean_clone_after.txt`. Đây là cặp kiểm thử mới, khác với cặp ngày 04/12 trong `d6_post_decimal_verification.md`.
