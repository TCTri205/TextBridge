# Data Flow and States V2.1

---

## Purpose

**Mục đích**: Chuẩn hóa luồng dữ liệu đầu cuối (E2E) và các máy trạng thái (state machines) phiên bản V2.1 nhằm đảm bảo tính toàn vẹn của dữ liệu, quy định rõ ràng các ngữ nghĩa thử lại (retry) và duy trì sự nhất quán trong hành vi giữa các lớp API, Cơ sở dữ liệu, Giao diện và Kiểm thử.

## Scope

**Phạm vi**: Vòng đời của tài liệu (document), vòng đời của bản ghi (snapshot), vòng đời của công việc kết xuất (render job), các giai đoạn phụ của bộ chuyển đổi (adapter subphase) và các quy tắc xử lý lỗi/thử lại.

## Technical Decisions

**Quyết định kỹ thuật**:

- Quá trình chuẩn hóa adapter là một giai đoạn phụ nằm trong trạng thái `PARSING`, không làm phát sinh các trạng thái công khai (public state) mới.
- Trạng thái bản ghi (Snapshot state) duy trì 3 giá trị: `DRAFT`, `LOCKED`, `ARCHIVED`.
- Trạng thái công việc kết xuất (Render job state) duy trì 4 giá trị: `PENDING`, `RUNNING`, `COMPLETED`, `FAILED`.
- Chốt chặn kiểm tra (Validator gate) là bước bắt buộc trước khi thực hiện kết xuất.

## Open Questions

**Câu hỏi mở**: Các câu hỏi còn mở liên quan lifecycle, state semantics, hoặc release gating được theo dõi tại [../09_Execution_Governance/Open_Questions_and_Decision_Log.md](../09_Execution_Governance/Open_Questions_and_Decision_Log.md).

## Dependencies

**Phụ thuộc**:

- [Enums_and_Error_Registry.md](../04_API_Contracts/Enums_and_Error_Registry.md)
- [MVP_Hardening_Decisions.md](MVP_Hardening_Decisions.md)
- [Database_Schema.md](../03_Database_Design/Database_Schema.md)
- [Four_Stage_Pipeline_V2.md](../05_AI_Engines/Four_Stage_Pipeline_V2.md)


---

## 1. End-to-End Flow (Luồng xử lý đầu cuối)

1. **Upload file**: Tải tệp tin lên -> Tài liệu ở trạng thái `UPLOADED`.
2. **Parse start**: Bắt đầu phân tích -> Tài liệu chuyển sang `PARSING`.
3. **Adapter normalization**: Chuẩn hóa adapter (nếu có) được thực hiện như một giai đoạn phụ trong quá trình phân tích.
4. **Create snapshot draft**: Tạo bản ghi nháp -> Tài liệu chuyển sang `LAYOUT_READY`, bản ghi ở trạng thái `DRAFT`.
5. **User edit markdown**: Người dùng chỉnh sửa nội dung markdown -> Hệ thống tạo các phiên bản/bản ghi mới, vẫn giữ trạng thái `DRAFT`.
6. **Trigger render**: Kích hoạt kết xuất -> Bản ghi chuyển sang `LOCKED`, công việc kết xuất chuyển đổi qua `PENDING -> RUNNING`.
   - Nếu document đã có active render job (`PENDING` hoặc `RUNNING`) và request không thuộc idempotent replay cùng scope/hash -> trả `ERROR_RENDER_ALREADY_IN_PROGRESS`.
   - Nếu request thuộc idempotent replay cùng scope/hash -> trả lại `job_id` hiện hữu, không tạo job mới.
7. **Render success**: Kết xuất thành công -> Công việc chuyển sang `COMPLETED`, bản ghi chuyển sang `ARCHIVED`, tài liệu chuyển sang `COMPLETED`.
8. **Render fail**: Kết xuất thất bại -> Công việc chuyển sang `FAILED`, tài liệu có thể chuyển sang `FAILED` tùy theo chính sách xử lý.

### 1.1 Edit-to-Render Overflow Sequence (Luồng edit -> render cho overflow)

```mermaid
sequenceDiagram
  participant U as User
  participant A as API
  participant V as Validator
  participant R as RenderPipeline
  U->>A: PATCH /v2/documents/{documentId}/layout (baseSnapshotId, markdown)
  A->>V: validate anchors
  V-->>A: OK | ERROR_MAPPING_FAILED
  U->>A: POST /v2/render (snapshotId)
  A->>R: fit (keep size -> wrap -> shrink)
  R-->>A: COMPLETED + WARN_OVERFLOW_UNRESOLVED | FAILED + ERROR_RENDER_OVERFLOW
  U->>A: GET /v2/jobs/{jobId}
  A-->>U: status/progress/resultUrl/warnings[] | FAILED(error)
```

**Ghi chú**:

- `WARN_OVERFLOW_UNRESOLVED` đi qua `warnings[]` (thường tại `job.warnings`).
- `ERROR_RENDER_OVERFLOW` là terminal error khi render không thể hoàn tất và được trả qua `ErrorResponseV2` hoặc `job.error` khi job `FAILED`.
- Ví dụ payload xem `../04_API_Contracts/Schemas.md` tại mục `Overflow Response Examples`.
- Nếu `baseSnapshotId` stale so với draft hiện tại của server, trả `ERROR_SNAPSHOT_CONFLICT` và không ghi đè snapshot mới hơn.

---

## 2. State Machines (Các máy trạng thái)

### A. Document State (Trạng thái tài liệu)

| Trạng thái (State) | Mô tả (Description) |
| :--- | :--- |
| `UPLOADED` | Tệp tin đã được tải lên thành công. |
| `PARSING` | Đang trong quá trình trích xuất và chuẩn hóa dữ liệu. |
| `LAYOUT_READY` | Đã hoàn tất các khối chuẩn và tạo bản ghi nháp ban đầu. |
| `HAS_ACTIVE_RENDER_JOB` | Có ít nhất một công việc kết xuất đang ở trạng thái `PENDING` hoặc `RUNNING`. |
| `COMPLETED` | Có ít nhất một kết quả kết xuất thành công. |
| `FAILED` | Xảy ra lỗi nghiệp vụ trong quá trình phân tích, chuẩn hóa hoặc kết xuất. |

### B. Snapshot State (Trạng thái bản ghi)

| Trạng thái (State) | Mô tả (Description) |
| :--- | :--- |
| `DRAFT` | Bản ghi có thể được chỉnh sửa hoặc cập nhật (patch/edit). |
| `LOCKED` | Bản ghi đang trong quá trình kết xuất, tạm thời bị khóa. |
| `ARCHIVED` | Bản ghi chỉ đọc vĩnh viễn và đã được đưa vào chuỗi kiểm thử (audit chain). |

### C. Render Job State (Trạng thái công việc kết xuất)

| Trạng thái (State) | Mô tả (Description) |
| :--- | :--- |
| `PENDING` | Công việc đang chờ trong hàng đợi. |
| `RUNNING` | Công việc đang được hệ thống (worker) xử lý. |
| `COMPLETED` | Quá trình kết xuất đã hoàn tất thành công. |
| `FAILED` | Quá trình kết xuất gặp lỗi và đã dừng lại. |

### D. Render Job Ownership and Lease (Quyền sở hữu job và lease)

1. Worker nhận quyền xử lý job thông qua cơ chế claim có khóa giao dịch; job đang được claim phải ghi nhận `worker_lease_token` và tăng `claim_version`.
2. Heartbeat chỉ hợp lệ khi đi kèm đúng `worker_lease_token` hiện tại của job.
3. Khi `lease_expires_at` quá hạn, reaper có thể thu hồi job và cấp `worker_lease_token` mới cho worker khác.
4. Kết quả hoàn tất (completion/failure) chỉ được chấp nhận nếu `worker_lease_token` và `claim_version` khớp với phiên bản sở hữu mới nhất.
5. Worker cũ (stale worker) sau khi bị thu hồi lease không được phép ghi đè trạng thái job hoặc ghi đè metadata đầu ra.

### E. Transactional Checkpoints (Điểm chốt giao dịch bắt buộc)

1. `PATCH /layout`: validate `baseSnapshotId` -> validator pass -> create draft snapshot mới -> cập nhật `documents.current_snapshot_id` trong cùng transaction.
2. `POST /render`: kiểm tra active job + idempotency scope/hash -> lock snapshot `DRAFT -> LOCKED` -> create/render enqueue job trong cùng boundary giao dịch.
3. Completion path: chỉ worker owner hợp lệ được ghi terminal state -> cập nhật snapshot `ARCHIVED` (nếu success) và đồng bộ document state atomically.

### F. Queue Event Semantics and Dead-Letter Path (Ngữ nghĩa sự kiện queue và luồng dead-letter)

1. Sau checkpoint `POST /render`, API phải phát sự kiện `RENDER_JOB_CREATED` (kèm `event_version`) chứa tối thiểu `workspace_id`, `document_id`, `snapshot_id`, `job_id`, `claim_version`.
2. Worker khi nhận message phải kiểm tra ownership hiện tại bằng `claim_version`/lease token trước khi tiếp tục stage nặng.
3. Nếu xử lý thất bại do lỗi tạm thời, message được retry theo retry profile queue; mỗi lần retry phải ghi audit decision.
4. Nếu vượt ngưỡng retry, message chuyển vào DLQ và job xử lý theo recovery policy nội bộ (không tạo public state mới; public lifecycle vẫn giữ `PENDING|RUNNING|COMPLETED|FAILED`).
5. Re-drive từ DLQ chỉ hợp lệ khi qua runbook có owner; message cũ không được ghi đè terminal outcome mới hơn.
6. Các sự kiện callback nên tách riêng (`WEBHOOK_DELIVERY_SCHEDULED`) để lỗi webhook không làm ảnh hưởng flow render terminal.

---

## 3. Validator Gate Rules (Quy tắc chốt chặn kiểm tra)

Trước khi thực hiện kết xuất, hệ thống bắt buộc thực hiện các kiểm tra sau:

1. Kiểm tra cú pháp của các điểm neo `[Text]{#block_id}`.
2. Kiểm tra ánh xạ 1-1 giữa các khối văn bản `TEXT` và các điểm neo.
3. Nếu kiểm tra thất bại -> Trả về lỗi `ERROR_MAPPING_FAILED` và không khởi tạo công việc kết xuất.

---

## 4. Adapter Subphase Rules (Quy tắc giai đoạn phụ Adapter)

1. Không tạo thêm các trạng thái công khai mới như `NORMALIZING`.
2. Mọi đoạn dữ liệu (chunk) hợp lệ từ nhà cung cấp phải được ánh xạ về mã khối (block id) một cách ổn định.
3. Các khối loại Figure, Table và Decorative không được tạo điểm neo markdown có thể chỉnh sửa trong giai đoạn MVP.
4. Nếu thiếu thông tin kích thước để tính toán tỷ lệ khung bao đã chuẩn hóa -> Trả về lỗi `ERROR_PROVIDER_PAGE_DIMENSIONS_MISSING`.

---

## 5. Failure and Retry Semantics (Ngữ nghĩa xử lý lỗi và thử lại)

### A. Validation Failures (Lỗi kiểm tra - Không thử lại)

Các lỗi do dữ liệu đầu vào không hợp lệ sẽ không được hệ thống tự động thử lại:

- `ERROR_PROVIDER_PAYLOAD_INVALID`
- `ERROR_PROVIDER_GROUNDING_INVALID`
- `ERROR_ANCHOR_NORMALIZATION_FAILED`
- `ERROR_MAPPING_FAILED`

### B. System Failures (Lỗi hệ thống - Có giới hạn thử lại)

Các lỗi mang tính chất nhất thời sẽ được áp dụng chính sách thử lại có giới hạn:

- `ERROR_ADAPTER_NORMALIZATION_FAILED`
- Các lỗi hạ tầng hoặc mạng nhất thời (transient errors).
- Lỗi quá áp lực tài nguyên tạm thời (near-OOM/resource pressure).

**Hành vi xử lý (Behavior)**:

- Thử lại có giới hạn theo chính sách của hàng đợi (queue policy).
- Nếu vượt quá giới hạn thử lại -> Đánh dấu trạng thái là `FAILED`.
- Lỗi callback/webhook delivery phải theo pipeline retry riêng và có DLQ path riêng; không rollback terminal render outcome đã xác nhận.

**Retry profile bắt buộc cho MVP (chuẩn hóa để tránh drift môi trường)**:

1. `ERROR_ADAPTER_NORMALIZATION_FAILED`:
   - `max_attempts = 3`
   - Backoff lũy thừa: `base = 500 ms`, nhân đôi theo lần retry (`500 -> 1000 -> 2000`).
   - Jitter ngẫu nhiên: `+-20%`.
2. Lỗi hạ tầng/mạng nhất thời:
    - `max_attempts = 4`
    - Backoff lũy thừa: `base = 300 ms`.
    - Jitter: `+-30%`.
3. Lỗi quá áp lực tài nguyên (near-OOM/resource pressure):
   - `max_attempts = 2`
   - Backoff lũy thừa: `base = 1000 ms`.
   - Mỗi lần retry bắt buộc chạy ở cấu hình bảo thủ hơn (giảm mức song song, tăng fallback bảo vệ budget).
4. Điều kiện dừng sớm (no more retry):
   - Nhận mã lỗi thuộc nhóm validation (`ERROR_MAPPING_FAILED`, `ERROR_PROVIDER_PAYLOAD_INVALID`, `ERROR_PROVIDER_GROUNDING_INVALID`, `ERROR_ANCHOR_NORMALIZATION_FAILED`).
   - Job đã quá tổng thời gian xử lý p99 cho tài liệu đó.
5. Mỗi lần retry bắt buộc ghi audit event gồm: `job_id`, `attempt`, `error_code`, `backoff_ms`, `decision`, `claim_version`.
6. Retry jitter chỉ được phép ảnh hưởng thời gian chờ; không được làm thay đổi ngữ nghĩa kết quả (`warnings/errors/fallbackReason/validator_report`).
7. Nếu lỗi OOM lặp lại sau mức retry tối đa, job phải chuyển `FAILED` với metadata nội bộ về áp lực tài nguyên; không được retry vô hạn.

### C. Duplicate Submit and Idempotency (Gửi trùng và tính idempotent)

1. Cùng `Idempotency-Key` và cùng `request_hash` trong cùng phạm vi nghiệp vụ (`workspace + endpoint + actor`) phải trả về cùng `job_id` đã tồn tại.
2. Cùng `Idempotency-Key` nhưng khác `request_hash` trong cùng phạm vi phải trả `ERROR_IDEMPOTENCY_CONFLICT`.
3. Quy tắc idempotency chỉ ngăn tạo job trùng; không thay thế ràng buộc "một active job (`PENDING|RUNNING`) cho mỗi document".
4. Nếu document đã có active job nhưng request mới không thuộc idempotent replay hợp lệ, API trả `ERROR_RENDER_ALREADY_IN_PROGRESS`.

### C1. Layout Patch Conflict (Xung đột patch layout)

1. `PATCH /v2/documents/{documentId}/layout` bắt buộc có `baseSnapshotId`.
2. Nếu `baseSnapshotId` không khớp với draft hiện tại của document, trả `ERROR_SNAPSHOT_CONFLICT`.
3. Stale patch không được phép silent overwrite, kể cả trong trường hợp client giữ local draft cũ hoặc multi-tab.

### D. Runtime Pressure Handling (Xử lý áp lực runtime)

1. Khi `queue depth` hoặc `queue age` tăng liên tục, tầng orchestration phải ưu tiên giữ tính đúng đắn của lifecycle/idempotency trước khi tối ưu throughput.
2. API không được chuyển áp lực sang request thread bằng cách chạy các stage nặng; cơ chế giảm tải phải đi qua policy hàng đợi/backpressure.
3. Retry profile chỉ dùng để phục hồi lỗi tạm thời theo policy canonical; không được tạo retry burst gây xung đột lease hoặc terminal outcome trùng lặp.
4. Dù ở chế độ pressure, hệ thống vẫn phải giữ invariant "một active job (`PENDING|RUNNING`) cho mỗi document" và cơ chế chặn stale completion.

---

## 6. Consistency Rules (Quy tắc nhất quán)

1. Bản ghi ở trạng thái `ARCHIVED` tuyệt đối không được cập nhật hoặc xóa bỏ.
2. Một tài liệu chỉ được phép có tối đa một active render job ở trạng thái `PENDING` hoặc `RUNNING` tại cùng một thời điểm.
3. Nhật ký kiểm thử (Audit log) bắt buộc phải chứa các thông tin: `document_id`, `snapshot_id`, `job_id` và mã kết quả (`code`).
4. Khả năng truy vết dữ liệu từ nhà cung cấp (Provider payload traceability) được thực hiện thông qua mã băm `payload_hash`; cơ chế này không thay thế cho chuỗi bản ghi chuẩn (canonical snapshot chain).
5. Các quyết định fallback và retry phải mang tính tất định theo cùng đầu vào/cấu hình; nếu có thành phần random (jitter), chỉ ảnh hưởng thời gian retry, không ảnh hưởng ngữ nghĩa kết quả (`warnings/errors/fallbackReason`).
6. Mỗi job phải lưu `deterministic_manifest` chứa các version quan trọng (`provider/model/payload/adapter/policy/algo/runtime`).
7. Hệ thống phải có cơ chế lease + heartbeat cho job `RUNNING`; nếu quá thời gian lease mà không heartbeat thì chuyển vào quy trình reaper để tránh treo vô hạn.
8. Hệ thống phải chặn stale completion bằng `worker_lease_token` hoặc `claim_version`; chỉ owner hiện tại mới được ghi kết quả cuối cùng.

9. Mục tiêu `exactly-once` trong MVP được hiểu ở mức **business outcome** (không tạo kết quả terminal trùng hoặc mâu thuẫn), không phải cam kết exactly-once transport ở mức hạ tầng queue/network.
10. Khi triển khai cần có internal transactional checkpoints để đảm bảo chỉ `ARCHIVED` sau khi trạng thái DB và artifact terminal đã nhất quán; checkpoints này không tạo public states mới.
11. Stale snapshot patch phải luôn trả semantics conflict chuẩn (`ERROR_SNAPSHOT_CONFLICT`), không được degrade thành update-best-effort.

---

## 7. Release Threshold Alignment (Đồng bộ ngưỡng phát hành)

1. Ngưỡng scorecard bắt buộc: không hạng mục nào dưới `3.5/5`, điểm trung bình `>= 4.2/5`.
2. Ngân sách hiệu năng p95 theo stage lấy từ nguồn chuẩn duy nhất: [Four_Stage_Pipeline_V2.md](../05_AI_Engines/Four_Stage_Pipeline_V2.md).
