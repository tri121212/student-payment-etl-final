# Checklist bàn giao D7

Đánh dấu sau khi kiểm tra thực tế, không dựa riêng vào tài liệu dự kiến.

## Kỹ thuật và evidence

- [x] Chạy thử README từ bản clone mới với tên container và cổng thử riêng; xem `reports/d7_clean_clone_evidence.md`.
- [x] Có evidence Run 1/Run 2, SQL counts, duplicate, orphan và checksum: `reports/d5_run1_evidence.md`, `reports/d6_run2_evidence.md`, `reports/run_01_verify.txt`, `reports/run_02_verify.txt`.
- [x] Có kiểm thử riêng sau sửa Decimal: `reports/d6_post_decimal_verification.md` (không có snapshot giữa hai lượt mới).
- [ ] Đức Anh cung cấp dump và log restore; kiểm tra mở được, checksum/SQL khớp và lưu bản dự phòng an toàn.
- [ ] Rà repo, log, ảnh và gói bàn giao để không lộ mật khẩu hoặc dữ liệu cá nhân thật.

## Báo cáo và trình bày

- [ ] Ghép báo cáo, bổ sung kết quả, hạn chế, nguồn tham khảo và bảng so sánh script/on-prem/cloud của Đức Anh; thống nhất các quy tắc đề xuất.
- [ ] Hoàn thiện slide; điền phần còn thiếu, thống nhất số liệu và xuất PDF.
- [ ] Mở thử PDF báo cáo, slide và evidence trên máy khác hoặc tài khoản khác.
- [ ] Diễn tập demo và Q&A; kiểm tra thời lượng; chuẩn bị ảnh hoặc video dự phòng.

## Bàn giao

- [ ] Chốt phiên bản sau review, tạo tag `v1.0` và đóng gói theo yêu cầu môn học.
- [ ] Nộp khi cổng mở, kiểm tra nộp thành công và lưu biên nhận.
