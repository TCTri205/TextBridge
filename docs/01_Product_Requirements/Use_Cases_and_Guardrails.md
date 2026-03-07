# Use Cases and Guardrails V2.1

---

## Purpose

**Mục đích**: Định nghĩa use cases hợp lệ cho MVP và guardrails an toàn/compliance cho toàn bộ parse-edit-render workflow.

## Scope

**Phạm vi**: Domain boundaries, prohibited actions, policy errors, và operational guardrails.

## Technical Decisions

**Quyết định kỹ thuật**:

- Chỉ tập trung UI Screenshots và Manga/Webtoon trong MVP.
- High-risk content bị chặn bởi policy gate.
- Anchor validator là gate bắt buộc trước render.

## Open Questions

**Câu hỏi mở**: Các câu hỏi còn mở liên quan use-case boundary, guardrail, hoặc policy exception được theo dõi tại [../09_Execution_Governance/Open_Questions_and_Decision_Log.md](../09_Execution_Governance/Open_Questions_and_Decision_Log.md).

## Dependencies

**Phụ thuộc**:

- [openapi.md](../04_API_Contracts/openapi.md)
- [Enums_and_Error_Registry.md](../04_API_Contracts/Enums_and_Error_Registry.md)
- [Data_Flow_and_States.md](../02_Architecture/Data_Flow_and_States.md)


---

## 1. Valid MVP Use Cases

### A. UI Screenshots

- Chỉnh sửa text trên giao diện để tạo tài liệu hướng dẫn/trình bày.
- Ưu tiên độ chính xác polygon và không làm vỡ bố cục giao diện.

### B. Manga/Webtoon

- Dịch và thay thế text trong speech bubbles.
- Ưu tiên reading order hợp lý, fit policy, và inpaint không lộ vết rõ.

---

## 2. Prohibited Actions

Hệ thống bắt buộc block với `ERROR_CONTENT_POLICY_VIOLATION` cho:

1. Giấy tờ tài chính (bank statements, invoices, receipts).
2. Giấy tờ định danh (ID, passport, driving license).
3. Tài liệu pháp lý có nguy cơ tampering.

---

## 3. Workflow Guardrails

1. Không cho render nếu anchor mapping invalid (`ERROR_MAPPING_FAILED`).
2. Nếu nền phức tạp, ưu tiên fallback + warning (`WARN_COMPLEX_BG`) trước khi fail hard.
3. `FIGURE`, `TABLE`, `DECORATIVE` blocks không trở thành editable markdown anchors trong MVP.

---

## 4. Compliance and Audit

1. Snapshot render thành công -> `ARCHIVED` + read-only.
2. Canonical audit trail giữ tối thiểu 7 năm.
3. Raw payload operational artifacts theo TTL 30-90 ngày (trừ compliance override).
4. Mỗi render job phải ghi deterministic manifest để audit drift theo version nguồn/adapter/policy/algo/runtime.

---

## 5. Policy Error Response Example

```json
{
  "error": {
    "code": "ERROR_CONTENT_POLICY_VIOLATION",
    "message": "Processing blocked by content policy",
    "details": {
      "detectedClass": "BANK_STATEMENT",
      "confidence": 0.99
    }
  }
}
```
