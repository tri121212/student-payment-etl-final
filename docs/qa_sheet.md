# Q&A — 12 câu chính

> **Owner:** Đạo · **Cập nhật:** 04/12/2026. Trả lời ngắn (≤ 30 giây), có số liệu. Người trả lời chính ghi trong ngoặc.

**1. Tại sao chọn ETL mà không phải ELT?** (Đạo)
Dữ liệu nhỏ và bẩn có chủ đích; nhóm muốn chặn lỗi *trước* khi chạm bảng nghiệp vụ và kiểm thử logic chuẩn hóa bằng unit test Python. Vẫn giữ staging thô như ELT để soát lại.

**2. Làm sao biết 35 bản ghi bị loại là đúng, không loại oan?** (Đạo)
Bộ sinh dữ liệu cố ý cài đúng 35 lỗi ở các dòng đã biết. Em đối chiếu từng dòng trong `etl_reject_log` với danh sách đó: 35/35 khớp, không thừa không thiếu (`reports/dq_report.md`). Có test tự động kiểm đúng số lượng từng mã.

**3. Chạy lại có tạo trùng không? Chứng minh thế nào?** (Đức Anh)
Không. Run 2 trên cùng kho: 0 chèn, 0 cập nhật, 105 giữ nguyên; 0 khóa trùng, 0 mồ côi; checksum SHA-256 hai bảng không đổi. Cơ chế: khóa chính + upsert + transaction + run log.

**4. "Idempotent" khác "exactly-once" thế nào?** (Đức Anh)
Idempotent: chạy lại nhiều lần cho cùng kết quả. Nhóm đảm bảo at-least-once + idempotent; không tuyên bố exactly-once vì không có cơ chế giao dịch phân tán giữa nguồn và đích.

**5. Hai bản ghi cùng mã sinh viên nhưng khác thông tin thì chọn bản nào?** (Đạo)
Bản có thời điểm cập nhật mới nhất thắng (SCD1), bản cũ vào reject log với `DQ_DUP_02`. Nếu trùng cả thời điểm thì không đoán — cách ly cả hai (`DQ_DUP_03`) để người xử lý.

**6. Kết quả có phụ thuộc thứ tự dòng không?** (Đạo)
Không. Dedup xác định: cùng đầu vào → cùng đầu ra; có test xáo trộn thứ tự dòng vẫn ra kết quả giống hệt.

**7. Ngày `05/06/2004` là 5/6 hay 6/5?** (Đạo)
Quy ước đọc ngày trước tháng (chuẩn Việt Nam), giữ dòng nhưng gắn cảnh báo `DQ_DOB_02`. Run 1 có 12 trường hợp như vậy để cán bộ soát nếu cần.

**8. Sao không đổi mã phương thức lạ thành `OTHER` cho đỡ mất dữ liệu?** (Đạo)
Đổi thành `OTHER` sẽ giấu lỗi nguồn. Loại với `DQ_METHOD_01` thì dòng vẫn còn trong reject log, nguồn biết để sửa. (Quyết định đang ở trạng thái đề xuất — nhóm chốt trước buổi bảo vệ.)

**9. Vì sao dùng `Decimal` cho tiền?** (Đạo)
Float sai số nhị phân (0.1 + 0.2 ≠ 0.3). Tiền dùng `Decimal` trong Python và `NUMERIC(12,2)` trong PostgreSQL; Extract cũng giữ `DECIMAL` từ MySQL (PR #13).

**10. Quality gate 30% để làm gì?** (Đạo)
Nếu nguồn hỏng hàng loạt (đổi định dạng file chẳng hạn), tỉ lệ loại vọt lên — pipeline dừng trước khi ghi thay vì nạp một kho thiếu nửa dữ liệu. Bộ hiện tại loại 25%, qua cổng.

**11. So với công cụ on-prem/cloud (SSIS, Talend, AWS Glue…) thì sao?** (Đức Anh)
Script Python: rẻ, minh bạch, dễ test, hợp quy mô nhỏ; thiếu giao diện, lập lịch, giám sát sẵn có. Công cụ on-prem/cloud mạnh khi dữ liệu lớn và nhiều nguồn nhưng tốn phí/học. Chi tiết ở bảng so sánh trong báo cáo (phần Đức Anh).

**12. Dữ liệu cá nhân xử lý thế nào?** (Trí)
Toàn bộ là dữ liệu giả lập; repo public không chứa `.env`, mật khẩu hay PII; CI quét secret bằng gitleaks. Nếu dùng dữ liệu thật phải che/mã hóa PII theo Nghị định 13/2023/NĐ-CP.

---

**Câu dự phòng:** *Nếu nguồn thêm sinh viên mới ở lần 3?* → Upsert chèn bản mới, các bản cũ giữ nguyên; run log ghi `inserted` > 0, `unchanged` = phần còn lại.
