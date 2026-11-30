# Dữ liệu mẫu

Chỉ chứa **dữ liệu giả lập** để smoke test D1. Không commit dữ liệu sinh viên thật.

| File | Mô tả |
|---|---|
| `students_sample.csv` | 5 dòng mẫu từ nguồn CSV, có lỗi/trùng có chủ đích |
| `payments_sample.sql` | 5 dòng mẫu cho bảng nguồn `payments` trong MySQL |

Dữ liệu đầy đủ 140 dòng sẽ được sinh ở D2 theo blueprint:

- 60 sinh viên: 45 valid, 7 lỗi định dạng, 5 trùng tuyệt đối, 3 trùng xung đột.
- 80 thanh toán: 60 valid, 10 lỗi, 6 trùng, 4 orphan.
