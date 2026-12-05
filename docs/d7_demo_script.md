# Kịch bản demo D7 — bản nháp

Mục tiêu: trình bày trong khoảng 7 phút. Chỉ dùng dữ liệu giả lập; thực hành lại trước khi bảo vệ. Chuẩn bị máy chạy, Docker và bản sao kết quả SQL không cần mạng.

## Phân công và thời gian

| Thời gian | Người | Nội dung |
|---|---|---|
| 0:00–0:45 | Trí | Bài toán: hồ sơ CSV và thanh toán MySQL cần được đối chiếu; kết quả 140 nguồn, 105 hợp lệ, 35 reject. |
| 0:45–1:45 | Trí | Giải thích luồng extract → chuẩn hóa, validate, dedup → quality gate → PostgreSQL; giới thiệu run log và reject log. |
| 1:45–3:00 | Đạo | Cho xem ví dụ ngày sai và thanh toán mồ côi; giải thích mã reject, 25% reject dưới ngưỡng 30%. |
| 3:00–4:15 | Trí | Chạy dry-run, chỉ ra `VALIDATED`, số bản ghi và quality gate. Không coi dry-run là bằng chứng load. |
| 4:15–5:45 | Đức Anh | Mở bằng chứng SQL của cặp chạy đã lưu: 105 insert rồi 105 unchanged; 45 sinh viên, 60 thanh toán, 0 trùng, 0 orphan, checksum trước/sau. |
| 5:45–6:30 | Đức Anh | Nêu backup, khôi phục và so sánh công cụ sau khi nhóm kiểm tra bằng chứng của bạn ấy. |
| 6:30–7:00 | Trí | Kết luận: dữ liệu giả lập, chạy lại theo hướng idempotent, giới hạn quy mô; mời Q&A. |

## Chuẩn bị và thao tác

1. Kiểm tra cấu hình `.env`, khởi động Docker theo README, xác nhận hai dịch vụ healthy. Dùng dữ liệu demo đã seed, **không reset target có bằng chứng**.
2. Trong môi trường Python của dự án, chạy `PYTHONPATH=src python -m etl.cli run --dry-run`. Chờ kết quả JSON, chỉ vào `status`, thống kê và quality gate.
3. Mở `reports/d5_run1_evidence.md`, `reports/d6_run2_evidence.md`, `reports/run_01_verify.txt` và `reports/run_02_verify.txt` để đối chiếu cặp gốc; giải thích checksum theo đúng cặp đó.
4. Nếu giới thiệu kết quả sau sửa Decimal, mở `reports/d6_post_decimal_verification.md`: checksum sau lượt hai khớp baseline cũ; không có snapshot giữa hai lượt mới.
5. Dùng `docs/qa_sheet.md` để tập trả lời. Không trình chiếu `.env`, mật khẩu hoặc dữ liệu thật.

## Dự phòng

Lưu sẵn các file evidence cùng bản PDF và ảnh chụp trên máy trình chiếu; thử mở khi ngắt mạng. Nếu Docker lỗi, dùng ảnh hoặc log đã lưu và nói rõ đó là kết quả đã chạy trước. Video dự phòng chỉ được coi là sẵn sàng khi đã quay và mở thử. Không chạy `make reset` hoặc seed lại trên môi trường chứa bằng chứng.
