# D1 — Kickoff & chốt hợp đồng dữ liệu

> **Lịch gốc:** 27/11/2026
> **Thực hiện:** 30/11/2026 (D1 muộn — cần nén D1–D2)
> **Tham dự:** Trí, Đạo, Đức Anh
> **Mục tiêu:** khóa scope, contract, interface; repo, MySQL nguồn và PostgreSQL đích chạy được.

---

## 1. Agenda

1. Mục tiêu 10 ngày và tiêu chí “đủ để cạnh tranh học bổng”.
2. Chốt bài toán, phạm vi, những thứ **không làm**.
3. Chốt data contract sơ bộ và interface giữa 3 module.
4. Chốt khóa định danh, chính sách ngày, mã lỗi.
5. Kiểm tra repo/Docker; phân công D1–D2.
6. Thống nhất nhịp standup và quy trình Git.

---

## 2. Quyết định cần chốt

| # | Quyết định | Đề xuất | Trạng thái |
|---|---|---|---|
| 1 | Định dạng `student_id` | `SV` + 6 chữ số, regex `^SV\d{6}$` | Chờ 3 người xác nhận |
| 2 | Chính sách ngày | Ưu tiên `dd/mm/yyyy`; hỗ trợ ISO; ngày mơ hồ ghi warning | Chờ xác nhận |
| 3 | Khóa `payment_id` | Trim + uppercase; giữ nguyên phần số | Chờ xác nhận |
| 4 | Khóa target | `dim_student.student_id`, `fact_payment.payment_id` | Chờ xác nhận |
| 5 | Cập nhật sinh viên | SCD1; `source_updated_at` mới hơn thắng | Chờ xác nhận |
| 6 | Cập nhật thanh toán | Insert + update status; amount/paid_at bất biến | Chờ xác nhận |
| 7 | Trùng cùng timestamp khác data | Quarantine, không tự chọn | Chờ xác nhận |
| 8 | Ngưỡng quality gate | Reject > 30% thì dừng load | Chờ xác nhận |
| 9 | Ai merge `main` | Trí | Chờ xác nhận |
| 10 | Giờ standup | 20:30 hằng ngày | Chờ xác nhận |
| 11 | CSDL đích | PostgreSQL, schema `chude02_etl`; MySQL chỉ là nguồn | **Đã chốt** |

> Ghi chú: các quyết định trên lấy từ kế hoạch 10 ngày; cần chốt trong chat trước khi Đạo/Đức Anh code sâu.

---

## 3. Interface contract

```python
extract_students(csv_path: str) -> pd.DataFrame
extract_payments(engine) -> pd.DataFrame

transform_students(raw_df: pd.DataFrame, run_id: str) -> tuple[pd.DataFrame, pd.DataFrame]
transform_payments(
    raw_df: pd.DataFrame,
    valid_student_ids: set[str],
    run_id: str,
) -> tuple[pd.DataFrame, pd.DataFrame]

load_students(valid_df: pd.DataFrame, run_id: str) -> LoadMetrics
load_payments(valid_df: pd.DataFrame, run_id: str) -> LoadMetrics
```

**Quy ước cột trung gian:**

`student_id`, `full_name`, `dob`, `email`, `class_code`, `payment_id`, `amount`, `paid_at`, `method`, `status`, `source_updated_at`, `run_id`, `source_row_no`.

**Quy ước lỗi:**

- Mỗi bản ghi bị loại có **một mã lỗi chính**.
- Mã lỗi dạng `DQ_<FIELD>_<NN>`; ví dụ `DQ_DOB_01`, `DQ_FK_01`.
- `severity`: `ERROR` hoặc `WARNING`.
- Reject log phải có `run_id`, `source_name`, `source_row_no`, `rule_code`, `raw_payload`.

---

## 4. Phân công D1

| Thành viên | Việc | Output | Trạng thái |
|---|---|---|---|
| **Trí** | Repo, README, `.gitignore`, `.env.example`, `requirements.txt`, Docker MySQL nguồn + PostgreSQL đích, project board mirror, 5 dòng mẫu mỗi nguồn | Repo + Docker skeleton | **Đã xong** |
| **Đạo** | Data contract v1, mapping v0, 15 rule DQ v0 | `docs/data_contract.md`, `docs/mapping.md`, `docs/dq_rules.md` | Chờ |
| **Đức Anh** | Schema đích v1 PostgreSQL: dim, fact, staging, reject/run log; khóa, FK, update policy | `sql/postgresql/01_schema.sql` | **Đã xong** |
| **Cả nhóm** | Xác nhận 11 quyết định mục 2 | Biên bản chat | Chờ |

---

## 5. Gate G1

- [x] Repo có README 3 bước chạy.
- [x] `docker compose config` hợp lệ.
- [x] MySQL container chạy và healthy.
- [x] PostgreSQL container chạy và healthy.
- [x] Có 5 dòng mẫu mỗi nguồn.
- [ ] Data contract v1 được Đạo hoàn thiện.
- [x] Schema v1 PostgreSQL được Đức Anh hoàn thiện.
- [ ] 3 người xác nhận quyết định mục 2.

> Gate G1 chỉ đóng khi 2 mục còn lại hoàn tất. Trí và Đức Anh đã xong phần hạ tầng/schema; Đạo cần hoàn tất data contract và cả nhóm xác nhận quyết định.

---

## 6. Privacy & an toàn

- Chỉ dùng dữ liệu giả lập; không dùng họ tên/email/mã sinh viên thật.
- Không commit `.env`, token, mật khẩu, file dump có PII.
- Repo đang public; trước khi push kiểm tra `git diff --staged`.
- Nếu dùng dữ liệu thật ở môi trường khác, phải mã hóa/che PII và tuân thủ Nghị định 13/2023/NĐ-CP.

---

## 7. Open questions

1. Nguồn `payments` có cần tách database riêng trong MySQL không, hay dùng chung `integrated_db` cho demo?
2. Có cần giữ lịch sử thay đổi sinh viên (SCD2) không, hay SCD1 là đủ?
3. Có bắt buộc demo cloud thật không, hay chỉ so sánh kiến trúc?
4. Thời lượng báo cáo/demo chính thức là bao nhiêu?
5. Có yêu cầu nộp kèm video không?

---

## 8. Standup format

Mỗi người gửi 3 dòng:

```text
Hôm qua: ...
Hôm nay: ...
Blocker: ... (hoặc "không")
```
