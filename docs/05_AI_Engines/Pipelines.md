# AI Engines Overview V2.1

---

## Purpose

**Mục đích**: Cung cấp bản đồ tổng quan về các AI engine phiên bản V2.1 và phương thức phối hợp giữa chúng để đạt được các chỉ số KPI trong phạm vi MVP.

## Scope

**Phạm vi**: Các engine trích xuất (extraction), tầng chuẩn hóa adapter nội bộ, engine kết xuất (render), cơ chế điều phối (orchestration) và các rào chắn độ tin cậy (reliability guardrails).

## Technical Decisions

**Quyết định kỹ thuật**:

- Ưu tiên tài nguyên CPU (CPU-first baseline) cho giai đoạn MVP.
- Quản lý tiến trình dựa trên snapshot/job để đảm bảo khả năng truy vết (traceability) hoàn thiện.
- Dữ liệu từ các nhà cung cấp (provider payload) được xử lý khép kín trong tầng adapter.

## Open Questions

**Câu hỏi mở**: Các câu hỏi còn mở liên quan pipeline policy, model/runtime pinning, hoặc release behavior được theo dõi tại [../09_Execution_Governance/Open_Questions_and_Decision_Log.md](../09_Execution_Governance/Open_Questions_and_Decision_Log.md).

## Dependencies

**Phụ thuộc**:

- [Four_Stage_Pipeline_V2.md](Four_Stage_Pipeline_V2.md)
- [MVP_Hardening_Decisions.md](../02_Architecture/MVP_Hardening_Decisions.md)
- [Enums_and_Error_Registry.md](../04_API_Contracts/Enums_and_Error_Registry.md)
- [Deployment.md](../07_Infrastructure_DevOps/Deployment.md)


---

## 1. Engine Layers

### A. Extraction Engines

- OCR và trích xuất nguyên bản (Native OCR/extraction).
- Trích xuất thông qua adapter từ các nhà cung cấp bên ngoài (External providers).

### B. Adapter Normalization Layer (Internal)

- Kiểm tra tính hợp lệ của dữ liệu (Validate payload).
- Chuẩn hóa các loại hình học, điểm neo và kiểu khối (Normalize geometry/anchor/block type).
- Phát tín hiệu cảnh báo/lỗi chuẩn hóa (Emit canonical warnings/errors).

### C. Render Composer

- Sử dụng `INPAINT_TELEA`, `INPAINT_NS` làm nền tảng cho MVP.
- Cơ chế dự phòng `SOLID_PATCH` (Fallback).
- `AI_GEN` là tùy chọn mở rộng, không bắt buộc cho MVP.

---

## 2. Execution Profiles

| Profile | Resource | Typical Use |
| :--- | :--- | :--- |
| Baseline CPU | 2 vCPU / 8GB RAM | MVP parse + render |
| Accelerated GPU | 4 vCPU / 16GB + GPU | Chế độ chất lượng cao tùy chọn (Optional high-fidelity) |

---

## 3. Reliability Model

1. Tính toàn vẹn của ánh xạ (Mapping integrity) là chốt chặn bắt buộc trước khi kết xuất.
2. Phân định rõ ràng ngữ nghĩa giữa Cảnh báo (`WARN_*`) và Lỗi (`ERROR_*`), không dùng lẫn lộn.
3. Mọi thay đổi về cấu trúc dữ liệu từ nhà cung cấp (provider schema change) chỉ được xử lý tập trung trong tầng adapter.
4. Mọi quyết định ngữ nghĩa nghiệp vụ của pipeline phải truy vết được qua `deterministic_manifest` phiên bản hóa.

---

## 4. MVP Priorities

1. Đảm bảo độ chính xác ánh xạ 100% cho các điểm neo hợp lệ (valid anchors).
2. Chỉ số p95 cho luồng E2E dưới 15 giây trên cấu hình CPU 8GB.
3. Sử dụng tính toán lại lũy tiến (Incremental recompute) kết hợp bộ nhớ đệm (cache) để duy trì trải nghiệm người dùng tương tác.
4. Tính tất định cho MVP được đánh giá theo ngữ nghĩa nghiệp vụ (mapping/fallback/warning/error/metadata), không chặn phát hành chỉ vì sai lệch từng pixel giữa các môi trường runtime.
5. Mọi cải tiến MVP phải giữ nguyên kiến trúc 4-stage + policy layer mỏng; tối ưu chủ yếu ở cấu hình, telemetry, retry, cache và guardrails, không thêm deep model mặc định.

---

## 5. MVP Hardening Principles

1. Một nguồn chuẩn duy nhất cho stage budgets và release thresholds.
2. Domain-specific tuning chỉ được thực hiện ở mức cấu hình phiên bản hóa (`UI`, `MANGA`) và không làm thay đổi public contracts.
3. Security baseline tối thiểu cho production gồm webhook signing, replay protection, idempotency scoping và log redaction.
4. Không phát hành nếu bất kỳ hạng mục nào trong MVP Fit Scorecard dưới `3.5/5` hoặc điểm trung bình dưới `4.2/5`.
