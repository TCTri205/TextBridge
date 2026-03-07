# Bilingual Style Guide and Documentation Standards

---

## Purpose

**Mục đích**: Định nghĩa tiêu chuẩn viết tài liệu kỹ thuật theo hướng dev-first để toàn bộ team (Product, Engineering, QA, DevOps) duy trì tính nhất quán.

## Scope

**Phạm vi**: Áp dụng cho toàn bộ thư mục `docs/` của dự án TextBridge.

## Technical Decisions

**Quyết định kỹ thuật**:

- Sử dụng GitHub Flavored Markdown (GFM).
- Song ngữ tối ưu: tiếng Việt là nội dung chính; tiếng Anh chỉ giữ ở phần abstract ngắn đầu tài liệu hoặc khi cần cho đối tác ngoài team.
- Tất cả tài liệu chính phải có đủ 5 block chuẩn: Purpose, Scope, Technical Decisions, Open Questions, Dependencies.

## Open Questions

**Câu hỏi mở**: Nếu có câu hỏi vận hành hoặc quyết định liên tài liệu, theo dõi tập trung tại [../09_Execution_Governance/Open_Questions_and_Decision_Log.md](../09_Execution_Governance/Open_Questions_and_Decision_Log.md).

## Dependencies

**Phụ thuộc**: None.

---

## 1. Nguyên tắc biên soạn

1. **Tiếng Việt là nguồn chính**; tiếng Anh chỉ cần một abstract ngắn ở đầu tài liệu hoặc tại mục bắt buộc giao tiếp liên team/quốc tế.
2. **Ưu tiên dễ đọc cho kỹ sư**: rõ ràng, trực tiếp, tránh mơ hồ.
3. **Mỗi tài liệu có phần mở đầu chuẩn** với 5 block bắt buộc, nhưng không lặp bản dịch Anh cho từng block nếu không cần.

## 2. Quy tắc thuật ngữ

- Không dùng các từ mang hàm ý giả mạo như: `fake`, `làm giả`, `giả mạo`, `sửa chứng từ`.
- Dùng thuật ngữ chuẩn:
  - `Extraction`: Trích xuất thông tin.
  - `Structured Editing`: Chỉnh sửa có cấu trúc.
  - `Rendering / Reconstruction`: Kết xuất / tái tạo hiển thị.
  - `Revision`: Phiên bản chỉnh sửa.

## 3. Quy tắc định dạng

- Ví dụ code, JSON schema, API contract viết bằng tiếng Anh.
- Khi mô tả lỗi/trạng thái phải nêu tường minh mã và hành vi, ví dụ: `Returns 400 Bad Request with ERROR_MAPPING_FAILED`.

## 4. Governance cho Enum / Warning / Error

- Mọi enum trạng thái, warning code, error code public phải được cập nhật ở [Enums_and_Error_Registry.md](../04_API_Contracts/Enums_and_Error_Registry.md) trước khi merge.
- Không tạo tên lệch chuẩn ở nơi khác (`RUNNING` vs `PROCESSING`, `ERROR_*` vs non-prefixed).
- Khi thay đổi enum/warning/error, bắt buộc đồng bộ ít nhất các file:
  - [openapi.md](../04_API_Contracts/openapi.md)
  - [Schemas.md](../04_API_Contracts/Schemas.md)
  - [Data_Flow_and_States.md](../02_Architecture/Data_Flow_and_States.md)
  - [Quality_Assurance.md](../08_Testing_QA/Quality_Assurance.md)

## 5. Chuẩn tiếng Việt có dấu

- Toàn bộ phần tiếng Việt trong tài liệu chuẩn phải dùng tiếng Việt có dấu.
- Chỉ dùng không dấu khi bị ràng buộc kỹ thuật bởi nguồn dữ liệu bên ngoài hoặc literal bắt buộc.

## 6. Consistency Gate trước khi merge

- Mọi thay đổi docs liên quan state, enum, warning, error, anchor syntax, KPI phải chạy cross-check thủ công ít nhất các file:
  - [Enums_and_Error_Registry.md](../04_API_Contracts/Enums_and_Error_Registry.md)
  - [Schemas.md](../04_API_Contracts/Schemas.md)
  - [openapi.md](../04_API_Contracts/openapi.md)
  - [Data_Flow_and_States.md](../02_Architecture/Data_Flow_and_States.md)
  - [Quality_Assurance.md](../08_Testing_QA/Quality_Assurance.md)
- Không merge nếu có một trong các drift sau:
  - `ERROR_*` được dùng như warning.
  - Anchor syntax không thống nhất (`[Text]{#block_id}` contract mismatch).
  - KPI cùng tên nhưng khác định nghĩa (vd `p95` vs `average`).
  - State/job lifecycle không trùng với registry canonical.
- Khuyến nghị chạy checker tự động trước khi merge:
  - `python scripts/check_docs_consistency.py`
  - Nếu checker trả `DOC CONSISTENCY: FAIL` thì phải sửa hết drift trước khi mở hoặc cập nhật PR.

---

## 7. Release Scorecard Governance

- Mọi bộ tài liệu phục vụ release MVP phải thống nhất ngưỡng scorecard:
  - Không hạng mục nào dưới `3.5/5`.
  - Điểm trung bình tổng `>= 4.2/5`.
- Nguồn chuẩn cho stage budgets phải tham chiếu [Four_Stage_Pipeline_V2.md](../05_AI_Engines/Four_Stage_Pipeline_V2.md), không tự sao chép số liệu khác biệt.
- Mọi tài liệu API/security phải dùng placeholder an toàn (`<REDACTED_TOKEN>` hoặc biến thể redacted do hệ thống masking tạo ra như `[REDACTED_TOKEN_*]`), không chứa chuỗi giống secret thật.
