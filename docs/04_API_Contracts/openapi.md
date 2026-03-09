# OpenAPI Contracts V2.1 (MVP)

---

## Purpose

**Mục đích**: Đặc tả các giao ước API phiên bản V2.1 theo định hướng ưu tiên giao ước (contract-first) cho quy trình từ phân tích -> bố cục -> kết xuất, sử dụng các điểm neo markdown chuẩn và các rào chắn kiểm soát trong giai đoạn MVP.

## Scope

**Phạm vi**: Các điểm cuối (endpoints) công khai thuộc `/v2/` dành cho việc phân tích, chỉnh sửa bố cục, truy xuất khối dữ liệu, kết xuất và kiểm tra trạng thái công việc. Các quy trình trích xuất nội bộ từ nhà cung cấp (internal provider ingestion) không nằm trong phạm vi giao ước công khai này.

## Technical Decisions

**Quyết định kỹ thuật**:

- Tất cả các lộ trình (routes) mới đều sử dụng tiền tố phiên bản `/v2/`.
- Tiêu đề `Idempotency-Key` là bắt buộc đối với phương thức `POST /v2/render`.
- `PATCH /v2/documents/{documentId}/layout` bắt buộc gửi `baseSnapshotId` để chặn stale overwrite.
- Bản ghi (Snapshot) ở trạng thái `DRAFT` phải được chuyển sang `LOCKED` trước khi công việc kết xuất chuyển sang trạng thái `RUNNING`.
- Mỗi document chỉ được có tối đa một active render job trong tập `PENDING|RUNNING`.
- API công khai chỉ cam kết các cấu trúc dữ liệu chuẩn (canonical schemas); cấu trúc dữ liệu từ nhà cung cấp (provider payload) là vấn đề xử lý nội bộ.

## Open Questions

**Câu hỏi mở**: Các câu hỏi còn mở liên quan contract threshold, callback security, hoặc release semantics được theo dõi tại [../09_Execution_Governance/Open_Questions_and_Decision_Log.md](../09_Execution_Governance/Open_Questions_and_Decision_Log.md).

## Dependencies

**Phụ thuộc**:

- [Schemas.md](Schemas.md)
- [MVP_Hardening_Decisions.md](../02_Architecture/MVP_Hardening_Decisions.md)
- [Enums_and_Error_Registry.md](Enums_and_Error_Registry.md)
- [Data_Flow_and_States.md](../02_Architecture/Data_Flow_and_States.md)


---

## 1. Global API Standards (Tiêu chuẩn API toàn cầu)

1. **Headers (Tiêu đề)**:
   - Authorization: `Bearer <REDACTED_TOKEN>`
   - `X-Workspace-Id: <uuid>`
   - `Idempotency-Key: <uuid>` (Bắt buộc cho `POST /v2/render`)
   - `X-Signature-Timestamp: <unix_ms>` (Bắt buộc cho webhook callback verification)
   - `X-Signature: <hmac_sha256>` (Bắt buộc cho webhook callback verification)
   - Mọi response public `/v2/` phải phát `X-TextBridge-Compatibility: backward-safe` như tín hiệu tương thích ngược mang tính thông tin, không đổi payload semantics.
2. **Response Envelope (Cấu trúc phản hồi)**:
     - Thành công: `{ "data": ..., "meta": ... }`
     - Lỗi: `{ "error": { "code": "ERROR_*", "message": "...", "details": {...} } }`
     - Header điều phối polling: `Retry-After: <seconds>` có thể xuất hiện trên `GET /v2/jobs/{jobId}` khi job còn `PENDING|RUNNING` hoặc khi backend cần dãn tải (backpressure).
     - Khi một endpoint `/v2/` bước vào giai đoạn deprecation, cả success và error responses phải phát `Deprecation`, `Sunset`, và `Link: <...>; rel="deprecation"` theo cùng lịch công bố.
3. **Canonical Anchor Contract (Giao ước điểm neo chuẩn)**:
   - Cú pháp markdown chỉnh sửa được: `[Text]{#block_id}`.
4. **Naming Convention (Quy ước đặt tên)**:
   - Public API payload dùng `camelCase` (ví dụ: `snapshotId`, `baseSnapshotId`, `claimVersion`, `eventType`).
   - Internal DB/queue fields dùng `snake_case` (ví dụ: `snapshot_id`, `base_snapshot_id`, `claim_version`, `event_type`).

---

## 2. Public vs Internal Boundary (Ranh giới Công khai và Nội bộ)

### Public (Giao diện ổn định)

- Các đối tượng: `BlockV2`, `LayoutDocumentV2`, `RenderJobV2`, `ErrorResponseV2`.

### Internal (Giao diện nội bộ - Không công khai)

- Dữ liệu OCR từ nhà cung cấp và các điểm cuối/hàng đợi trích xuất.
- Ví dụ lộ trình nội bộ: `POST /internal/v2/extraction/provider-ingest`.

**Quy tắc**: Các thay đổi về cấu trúc dữ liệu từ nhà cung cấp không được phép gây ra các thay đổi phá vỡ (breaking changes) đối với API công khai `/v2/`.

---

## 3. API Routes (Các lộ trình API)

### A. Parse Document (Phân tích tài liệu)

`POST /v2/documents/parse`

**Yêu cầu (Request)**:

```json
{
  "fileUrl": "https://storage.example.com/input.jpg",
  "options": {
    "forceOcr": true,
    "providerHint": "auto"
  }
}
```

**Hành vi (Behavior)**:

- Khởi tạo trạng thái tài liệu: `UPLOADED` -> `PARSING`.
- Nếu sử dụng OCR từ nhà cung cấp, quá trình chuẩn hóa sẽ diễn ra trong lộ trình adapter nội bộ.

### B. Upload Intake Contract (Lấy URL upload ký sẵn)

`POST /v2/documents/upload-urls`

**Yêu cầu (Request)**:

```json
{
  "filename": "input.jpg",
  "contentType": "image/jpeg",
  "sizeBytes": 5242880
}
```

**Hành vi (Behavior)**:

- Trả về URL upload ký sẵn + metadata object key để client upload trực tiếp lên object storage.
- Response tối thiểu gồm: `uploadUrl`, `objectKey`, `expiresAt`, `requiredHeaders`, `maxSizeBytes`, `allowedContentTypes`.
- Sai MIME/size hoặc context không hợp lệ phải bị reject theo canonical error response.
- Upload URL chỉ hợp lệ trong đúng workspace/actor context và phải có audit trace (`workspace_id`, `actor_id`, `object_key`, `expires_at`).

### C. Document Listing and History (Danh sách tài liệu và lịch sử)

`GET /v2/documents`

- Trả về danh sách tài liệu theo workspace hiện tại.
- Hỗ trợ `pagination` (`page`, `pageSize`) và `status` filter ở mức canonical document states.
- Không được trả dữ liệu cross-workspace.

`GET /v2/documents/{documentId}/history`

- Trả về snapshot history + job summary tối thiểu cho document.
- Dữ liệu trả về chỉ gồm fields public-safe; không expose lease token hoặc provider payload raw.

### D. Layout Management (Quản lý bố cục)

`GET /v2/documents/{documentId}/layout`

- Trả về bản ghi hiện tại (nội dung markdown, các điểm neo và cảnh báo).
- Tài liệu lớn có thể trả thêm metadata phân trang (`totalPages`, `loadedPageRange`) để client tối ưu windowing/virtualization.

`PATCH /v2/documents/{documentId}/layout`

**Yêu cầu (Request)**:

```json
{
  "baseSnapshotId": "snap_000",
  "markdown": "[Updated content]{#block_001}",
  "persistAsSnapshot": true
}
```

**Hành vi (Behavior)**:

- Kích hoạt bộ kiểm tra điểm neo (anchor validator).
- Nếu không hợp lệ: Trả về lỗi `ERROR_MAPPING_FAILED` kèm thông tin chi tiết (missing/duplicate/orphan).
- Nếu `baseSnapshotId` không khớp draft hiện tại của server: Trả về lỗi `ERROR_SNAPSHOT_CONFLICT` và không ghi đè dữ liệu mới hơn.
- Nếu hợp lệ: Tạo một bản ghi `DRAFT` mới, ghi `baseSnapshotId` vào chain chỉnh sửa, và cập nhật `documents.current_snapshot_id` atomically.

**Quy tắc stale-write protection**:

1. `baseSnapshotId` là bắt buộc cho mọi patch đến editable layout state.
2. API chỉ chấp nhận patch khi `baseSnapshotId` trùng với snapshot hiện tại mà document đang cho phép edit.
3. Response conflict tối thiểu phải trả `expectedSnapshotId`, `providedBaseSnapshotId`, `latestSnapshotId` để client có thể refresh/merge.
4. Client nhiều tab hoặc session cũ không được phép ghi đè draft mới hơn của server.

### E. Block Retrieval (Truy xuất khối dữ liệu)

`GET /v2/documents/{documentId}/blocks`

- Trả về danh sách các khối `BlockV2` chuẩn (ưu tiên định dạng đa giác - polygon-first).
- Chỉ các khối `TEXT` được phép chỉnh sửa qua markdown anchors; các khối `FIGURE`, `TABLE`, `DECORATIVE` là chỉ đọc trong MVP.
- Hỗ trợ query params cho tài liệu lớn: `pageStart`, `pageEnd`, `pageSize` (server có quyền áp trần để bảo vệ bộ nhớ).

### F. Render Lifecycle (Vòng đời kết xuất)

`POST /v2/render`

**Yêu cầu (Request)**:

```json
{
  "snapshotId": "snap_001",
  "renderMode": "INPAINT_TELEA",
  "qualityMode": "FAST",
  "domainProfile": "UI",
  "webhookUrl": "https://example.com/webhook"
}
```

**Hành vi (Behavior)**:

1. Kiểm tra idempotency của yêu cầu kết xuất.
2. Nếu document đã có active render job ở trạng thái `PENDING` hoặc `RUNNING`, API không tạo job mới ngoài idempotent replay.
3. Nếu request có cùng idempotency scope/hash với job hiện hữu: trả lại cùng `jobId`.
4. Nếu document đã có active job nhưng request không khớp idempotency scope/hash hiện hữu: trả `ERROR_RENDER_ALREADY_IN_PROGRESS`.
5. Nếu hợp lệ để tạo mới: chuyển trạng thái bản ghi `DRAFT -> LOCKED` trong cùng boundary giao dịch với tạo `render_job`.
6. Công việc kết xuất chuyển qua `PENDING -> RUNNING -> COMPLETED|FAILED`.
7. Nếu kết xuất thành công: Chuyển bản ghi sang `ARCHIVED`.
8. Bắt buộc ghi `deterministic_manifest` vào metadata của job.
9. `worker_lease_token`, retry-internal traces, pressure flags chi tiết là internal-only; public API chỉ trả metadata an toàn như `claimVersion`, `warnings`, `error`, `progress`.

`GET /v2/jobs/{jobId}`

- Trả về trạng thái, tiến độ, các cảnh báo (`WARN_*`) và URL kết quả (nếu có).
- Nếu job còn `PENDING|RUNNING`, server có thể trả `Retry-After` để client xác định lần poll kế tiếp; client phải ưu tiên giá trị này thay vì cadence cục bộ.
- Khi hệ thống có queue/backpressure pressure, backend có thể tăng `Retry-After` tạm thời để giảm tải mà không thay đổi contract payload.
- Với account `OPERATOR`, response có thể chứa projection mở rộng dạng `operatorMetadata` (telemetry-safe diagnostics + deterministic manifest summary); account thường không nhận trường này.

### G. Edit-to-Render Overflow Sequence (Luồng edit -> render cho overflow)

```mermaid
sequenceDiagram
  participant U as User
  participant A as API
  participant V as Validator
  participant R as RenderPipeline
  U->>A: PATCH /v2/documents/{documentId}/layout (markdown)
  A->>V: validate anchors
  V-->>A: OK | ERROR_MAPPING_FAILED
  U->>A: POST /v2/render (snapshotId)
  A->>R: fit (keep size -> wrap -> shrink)
  R-->>A: COMPLETED + WARN_OVERFLOW_UNRESOLVED | FAILED + ERROR_RENDER_OVERFLOW
  U->>A: GET /v2/jobs/{jobId}
  A-->>U: status/progress/resultUrl/warnings[] | FAILED(error)
```

**Ghi chú quy ước response**:

- `WARN_OVERFLOW_UNRESOLVED` xuất hiện qua `warnings[]` (thường tại `job.warnings`).
- `ERROR_RENDER_OVERFLOW` là terminal error, trả qua `ErrorResponseV2` hoặc qua trường `job.error` khi job ở trạng thái `FAILED`.
- Ví dụ payload chi tiết xem `Schemas.md` tại mục `Overflow Response Examples`.

---

## 4. Error Matrix (Danh mục lỗi)

| HTTP | Mã lỗi (Code) | Mô tả (Description) |
| :--- | :--- | :--- |
| 400 | `ERROR_MAPPING_FAILED` | Điểm neo markdown không khớp với bất kỳ khối hiện có nào. |
| 400 | `ERROR_INVALID_POLYGON` | Định dạng đa giác không hợp lệ. |
| 400 | `ERROR_PROVIDER_PAYLOAD_INVALID` | Dữ liệu từ nhà cung cấp sai cấu trúc (trong lộ trình nội bộ). |
| 400 | `ERROR_PROVIDER_GROUNDING_INVALID` | Thông tin định vị từ nhà cung cấp không hợp lệ. |
| 422 | `ERROR_PROVIDER_PAGE_DIMENSIONS_MISSING` | Thiếu kích thước trang để tính toán tỷ lệ khung bao. |
| 422 | `ERROR_ANCHOR_NORMALIZATION_FAILED` | Không thể chuẩn hóa điểm neo từ nhà cung cấp. |
| 422 | `ERROR_RENDER_OVERFLOW` | Văn bản không khớp và không thể tiếp tục quy trình kết xuất. |
| 422 | `ERROR_INPAINT_COMPLEXITY` | Cơ chế dự phòng không thể xử lý nền quá phức tạp. |
| 403 | `ERROR_CONTENT_POLICY_VIOLATION` | Tài liệu vi phạm các chính sách về nội dung. |
| 409 | `ERROR_IDEMPOTENCY_CONFLICT` | Trùng mã idempotency nhưng dữ liệu gửi lên khác nhau. |
| 409 | `ERROR_SNAPSHOT_CONFLICT` | Snapshot client đang sửa đã cũ hơn snapshot hiện tại trên server. |
| 409 | `ERROR_RENDER_ALREADY_IN_PROGRESS` | Tài liệu đã có render job đang xử lý nên request mới không được tạo job mới. |
| 500 | `ERROR_ADAPTER_NORMALIZATION_FAILED` | Lỗi hệ thống trong quá trình chuẩn hóa adapter. |

---

## 5. Warning Matrix (Danh mục cảnh báo)

Các cảnh báo có thể xuất hiện tại các trường `layout.warnings`, `blocks[].warnings` hoặc `job.warnings`:

- `WARN_LOW_CONFIDENCE`
- `WARN_MISSING_CONFIDENCE`
- `WARN_RECTANGULAR_POLYGON_INFERRED`
- `WARN_MISSING_PAGE_GROUNDING`
- `WARN_FIGURE_BLOCK_NON_EDITABLE`
- `WARN_COMPLEX_BG`
- `WARN_OVERFLOW_UNRESOLVED`

**Quy tắc**: Trường `warnings[]` chỉ được phép chứa các mã `WARN_*`, không chứa các mã `ERROR_*`; terminal errors được trả qua `ErrorResponseV2` hoặc `job.error` khi job `FAILED`.

---

## 6. Idempotency and Lifecycle Rules (Quy tắc idempotency và vòng đời)

1. Gửi cùng một `Idempotency-Key` kèm cùng một dữ liệu yêu cầu kết xuất -> Trả về cùng một `jobId` trong vòng 24 giờ.
2. Gửi cùng một `Idempotency-Key` nhưng khác dữ liệu yêu cầu -> Trả về lỗi `ERROR_IDEMPOTENCY_CONFLICT`.
3. Một tài liệu chỉ được phép có tối đa một active render job ở trạng thái `PENDING` hoặc `RUNNING` tại cùng một thời điểm.
4. Nếu document đã có active job và request mới không thuộc idempotent replay hợp lệ -> trả `ERROR_RENDER_ALREADY_IN_PROGRESS`.
5. Bản ghi ở trạng thái `ARCHIVED` là bất biến (immutable); trạng thái là nguồn chuẩn và `is_read_only` phải đồng bộ theo policy vòng đời.
6. Idempotency ở tầng API không thay thế cho yêu cầu deterministic của pipeline; tiêu chí deterministic của pipeline được kiểm theo QA gates.
7. Scope replay canonical bắt buộc: `workspace + endpoint + actor + request_hash`; cùng key nhưng khác scope được coi là request khác.
8. Trong cùng tenant scope (`workspace + endpoint + actor`), cặp (`Idempotency-Key`, `request_hash`) là source-of-truth cho replay outcome và phải trả cùng `jobId`.
9. Trong cùng tenant scope, reuse cùng `Idempotency-Key` với `request_hash` khác phải trả `ERROR_IDEMPOTENCY_CONFLICT` (key-reuse conflict).
10. Cam kết idempotency ở đây là cam kết **idempotent creation outcome** cho API; không phải cam kết exactly-once transport ở tầng queue/network.

## 6.1 Layout Patch Conflict Rules (Quy tắc conflict cho patch layout)

1. `PATCH /v2/documents/{documentId}/layout` bắt buộc gửi `baseSnapshotId` theo snapshot mà client đang chỉnh sửa.
2. Nếu `baseSnapshotId` không khớp snapshot draft hiện tại của document, API trả `ERROR_SNAPSHOT_CONFLICT`.
3. `ERROR_SNAPSHOT_CONFLICT` là conflict nghiệp vụ do stale client state; không được fallback sang silent overwrite.
4. Response conflict phải đủ dữ kiện để client refresh hoặc mở merge flow cục bộ.
5. Nếu snapshot đã bị `LOCKED` do render vừa bắt đầu, patch cũng phải bị reject theo cùng nhóm semantics conflict/read-only.

## 6.2 Lease Ownership and Reclaim Rules (Quy tắc ownership lease và reclaim)

1. Job `RUNNING` phải có ownership hợp lệ thông qua `worker_lease_token` và `claim_version`.
2. Heartbeat chỉ hợp lệ khi kèm đúng `worker_lease_token` hiện tại.
3. Khi lease quá hạn, reaper được phép reclaim job và cấp ownership mới (tăng `claim_version`).
4. Chỉ owner hiện tại mới được phép ghi terminal state (`COMPLETED`/`FAILED`) cho job.
5. Stale worker sau reclaim không được phép ghi đè kết quả hoặc metadata đầu ra.
6. Các tín hiệu `memory_pressure` và `budget_pressure` là telemetry nội bộ trong MVP, không mở mã lỗi public mới.

## 6.3 Webhook Security Rules (Quy tắc bảo mật webhook)

1. Callback receiver bắt buộc verify `X-Signature` (HMAC-SHA256) và `X-Signature-Timestamp`.
2. Timestamp ngoài cửa sổ cho phép (khuyến nghị 5 phút) phải bị từ chối để chống replay.
3. Signature invalid hoặc thiếu header bảo mật phải trả về lỗi xác thực callback.
4. Không ghi toàn bộ payload callback vào plain logs nếu chứa thông tin nhạy cảm.

## 6.4 Webhook Delivery and Retry Semantics (Ngữ nghĩa giao webhook và thử lại)

1. Khi `webhookUrl` được cấu hình, backend phải tạo delivery record riêng cho từng event terminal (`RENDER.COMPLETED`, `RENDER.FAILED`).
2. Retry policy mặc định cho MVP: exponential backoff với jitter, `max_attempts = 3`; khi vượt ngưỡng phải chuyển trạng thái `DEAD_LETTER`.
3. Webhook failure không được làm đảo ngược terminal state của render job; delivery pipeline độc lập với render lifecycle.
4. Mỗi lần gửi callback phải có `deliveryId`, `attemptNo`, `eventType`, `jobId` trong payload hoặc metadata kèm theo để phục vụ idempotent receiver.
5. Callback response body lưu ở hệ thống chỉ được lưu bản redacted; dữ liệu nhạy cảm không đi vào plain logs.
6. DLQ re-drive chỉ thực hiện qua runbook có kiểm soát, không bypass signature policy hoặc audit trail.

## 6.6 Polling Backpressure Contract (Hợp đồng polling khi quá tải)

1. `Retry-After` trên `GET /v2/jobs/{jobId}` là server hint chuẩn cho cadence poll, đơn vị giây.
2. Nếu có `Retry-After`, client phải dùng giá trị này làm `nextPollInMs`; chỉ fallback cadence cục bộ khi header vắng mặt.
3. `Retry-After` không thay đổi semantics vòng đời job (`PENDING|RUNNING|COMPLETED|FAILED`), chỉ điều phối tần suất truy vấn.
4. Backend được phép tăng/giảm `Retry-After` theo queue pressure nhưng vẫn phải đảm bảo khả năng quan sát trạng thái gần thời gian thực cho UX.

---

## 6.7 Compatibility and Deprecation Header Contract

1. Tất cả response public thuộc `/v2/` phải phát `X-TextBridge-Compatibility: backward-safe` để khẳng định thay đổi runtime hiện tại vẫn giữ backward-safe semantics cho client đang dùng V2.1.
2. Header compatibility này chỉ mang tính thông tin; client không được coi việc thiếu header như lý do để đổi semantics của payload hoặc flow.
3. Khi một route `/v2/` được đưa vào lộ trình deprecation, response phải bổ sung `Deprecation: @<unix_epoch_seconds>` và `Sunset: <HTTP-date GMT>`.
4. `Sunset` phải luôn muộn hơn `Deprecation` để bảo toàn warning window trước khi chấm dứt hỗ trợ.
5. Response deprecation phải kèm `Link: <...>; rel="deprecation"; type="text/markdown"` trỏ đến migration guidance hoặc release notes chuẩn.
6. Chính sách header phải nhất quán giữa success và error flows để client/proxy không cần suy luận khác nhau theo status code.

---

## 6.5 Out-of-Scope Expectations for MVP (Các kỳ vọng ngoài phạm vi MVP)

1. API không cam kết xử lý hoàn hảo mọi layout/script phức tạp vượt envelope MVP.
2. API không cam kết pixel-perfect output consistency giữa mọi môi trường runtime.
3. Hành vi ngoài envelope được xử lý theo warning/error contracts chuẩn, không mở contract đặc thù ngoài registry.

---

## 7. Webhook Example (Ví dụ phản hồi Webhook)

```json
{
  "eventType": "RENDER.COMPLETED",
  "deliveryId": "wd_001",
  "attemptNo": 1,
  "payload": {
    "jobId": "job_001",
    "snapshotId": "snap_001",
    "resultUrl": "https://cdn.example.com/render/job_001.png",
    "warnings": [
      {
        "code": "WARN_COMPLEX_BG",
        "blockId": "block_010",
        "message": "Fallback applied"
      }
    ]
  }
}
```
