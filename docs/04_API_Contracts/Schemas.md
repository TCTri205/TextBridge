# API Schemas V2.1 (MVP)

---

## Purpose

**Mục đích**: Định nghĩa các giao ước dữ liệu (data contracts) chuẩn cho TextBridge V2.1 MVP nhằm đảm bảo tính an toàn, nhất quán và khả năng mở rộng trong tương lai.

## Scope

**Phạm vi**: Áp dụng cho các API public phiên bản `/v2/`, các dịch vụ backend, trình soạn thảo frontend, các quy trình xử lý (worker pipelines) và các bộ dữ liệu kiểm thử (QA fixtures).

## Technical Decisions

**Quyết định kỹ thuật**:

- Sử dụng tọa độ điểm ảnh của đa giác (polygon pixel coordinates) làm định dạng hình học chuẩn.
- Điểm neo markdown chuẩn duy nhất: `[Text]{#block_id}`.
- Tách biệt rõ ràng giữa Cảnh báo (`WARN_*`) và Lỗi (`ERROR_*`).
- Dữ liệu thô từ nhà cung cấp (provider payload) là đầu vào nội bộ của bộ chuyển đổi, không phải giao ước ổn định công khai.

## Open Questions

**Câu hỏi mở**: Các câu hỏi còn mở liên quan schema semantics, payload evolution, hoặc release validation được theo dõi tại [../09_Execution_Governance/Open_Questions_and_Decision_Log.md](../09_Execution_Governance/Open_Questions_and_Decision_Log.md).

## Dependencies

**Phụ thuộc**:

- [Enums_and_Error_Registry.md](Enums_and_Error_Registry.md)
- [MVP_Hardening_Decisions.md](../02_Architecture/MVP_Hardening_Decisions.md)
- [openapi.md](openapi.md)
- [Four_Stage_Pipeline_V2.md](../05_AI_Engines/Four_Stage_Pipeline_V2.md)


---

## 1. Layered Schema Model (Mô hình Schema phân lớp)

TextBridge V2.1 sử dụng 3 lớp schema:

1. **ProviderRawExtractionPayload** (nội bộ): Dữ liệu trích xuất OCR thô theo từng nhà cung cấp.
2. **NormalizedExtractionDocument** (nội bộ): Dữ liệu đầu ra của bộ chuyển đổi (adapter) sau khi đã được chuẩn hóa.
3. **Canonical Public Contracts** (công khai): Các đối tượng `BlockV2`, `LayoutDocumentV2`, `RenderJobV2`, `ErrorResponseV2`.

**Quy tắc**: Giao diện người dùng (Frontend) và các ứng dụng khách công khai chỉ tiêu thụ các giao ước chuẩn (canonical contracts).

---

## 2. Internal Adapter Schemas (Schema nội bộ của bộ chuyển đổi)

### A. ProviderRawExtractionPayload (Nội bộ)

```json
{
  "chunks": [
    {
      "id": "chunk-1",
      "type": "text",
      "markdown": "Hello world",
      "grounding": {
        "page": 0,
        "box": { "left": 0.10, "top": 0.20, "right": 0.30, "bottom": 0.25 }
      }
    }
  ],
  "metadata": {
    "filename": "input.png",
    "page_count": 1,
    "duration_ms": 1500,
    "credit_usage": 2
  }
}
```

**Các quy tắc kiểm tra (Validation rules)**:

- Các tọa độ `left/top/right/bottom` phải nằm trong khoảng `[0,1]`.
- Cần có thông tin kích thước trang để chuyển đổi từ khung bao chuẩn hóa sang đa giác điểm ảnh.
- Nếu không thể tính toán tỷ lệ, hệ thống trả về lỗi `ERROR_PROVIDER_PAGE_DIMENSIONS_MISSING`.

### B. NormalizedExtractionBlock (Nội bộ)

```json
{
  "providerChunkId": "chunk-1",
  "blockId": "block_001",
  "page": 0,
  "blockType": "TEXT",
  "normalizedBox": { "left": 0.10, "top": 0.20, "right": 0.30, "bottom": 0.25 },
  "polygon": [[120, 240], [360, 240], [360, 300], [120, 300]],
  "boundingBox": { "x": 120, "y": 240, "w": 240, "h": 60 },
  "rawText": "Hello world",
  "confidence": 0.98,
  "warnings": [
    {
      "code": "WARN_RECTANGULAR_POLYGON_INFERRED",
      "message": "Polygon inferred from normalized box"
    }
  ],
  "source": {
    "provider": "external-ocr",
    "providerType": "chunkText",
    "providerPayloadVersion": "2026-01-01"
  }
}
```

---

## 3. Canonical Public Schemas (Schema chuẩn công khai)

### A. `BlockV2`

```json
{
  "id": "block_001",
  "page": 0,
  "blockType": "TEXT",
  "polygon": [[10, 10], [100, 10], [100, 50], [10, 50]],
  "boundingBox": { "x": 10, "y": 10, "w": 90, "h": 40 },
  "normalizedBox": { "left": 0.01, "top": 0.02, "right": 0.10, "bottom": 0.08 },
  "originalText": "Sample",
  "confidence": 0.95,
  "readingOrder": 1,
  "angle": 0.0,
  "styleHints": {
    "fontSize": 12,
    "fontColor": "#222222",
    "isBold": false,
    "fontHint": null,
    "strokeHint": null,
    "shadowHint": null,
    "baseline": null,
    "direction": null
  },
  "warnings": [
    { "code": "WARN_LOW_CONFIDENCE", "message": "OCR confidence below threshold" }
  ],
  "source": {
    "provider": "internal",
    "providerChunkId": null,
    "providerType": null
  }
}
```

**Quy tắc**:

- `TEXT` là loại khối duy nhất cho phép chỉnh sửa nội dung trong markdown.
- Các khối `FIGURE`, `TABLE`, `DECORATIVE` không tạo điểm neo chỉnh sửa trong giai đoạn MVP.
- `polygon` là định dạng hình học chuẩn; `boundingBox` chỉ là trường dữ liệu bổ trợ.
- `id` (block_id) phải ổn định trên cùng input đã chuẩn hóa và cùng `deterministicManifest`; không được thay đổi chỉ do thứ tự runtime ngẫu nhiên.

### B. `LayoutDocumentV2`

```json
{
  "snapshotId": "snap_001",
  "documentId": "doc_001",
  "markdown": "[Hello world]{#block_001}",
  "anchors": [
    { "anchorId": "block_001", "blockId": "block_001" }
  ],
  "status": "DRAFT",
  "warnings": [
    { "code": "WARN_LOW_CONFIDENCE", "blockId": "block_001", "message": "Low OCR confidence" }
  ]
}
```

**Quy tắc về điểm neo (Anchor rules)**:

1. Cú pháp chuẩn: `[Text]{#block_id}`.
2. `anchorId` và `blockId` phải ánh xạ 1-1 cho tất cả các khối văn bản `TEXT` hợp lệ.
3. Nếu điểm neo bị thiếu, trùng lặp hoặc mồ côi, hệ thống phải trả lỗi `ERROR_MAPPING_FAILED`.

### C. `PatchLayoutRequestV2`

```json
{
  "baseSnapshotId": "snap_000",
  "markdown": "[Updated text]{#block_001}",
  "persistAsSnapshot": true
}
```

**Quy tắc**:

- `baseSnapshotId` là bắt buộc để chặn stale overwrite trong trường hợp multi-tab hoặc session cũ.
- Backend chỉ chấp nhận patch khi `baseSnapshotId` trùng snapshot draft hiện tại của document.
- Nếu không khớp, trả `ERROR_SNAPSHOT_CONFLICT` và không tạo snapshot mới.
- Khi patch hợp lệ và tạo snapshot mới, `baseSnapshotId` được lưu làm parent pointer trong chain chỉnh sửa; điều này không thay đổi vai trò precondition token ở API boundary.

### D. `PatchBlocksRequestV2`

```json
{
  "revisions": [
    {
      "blockId": "block_001",
      "newText": "Updated text",
      "styleOverrides": { "fontSize": 13 }
    }
  ]
}
```

### E. `RenderRequestV2`

```json
{
  "snapshotId": "snap_001",
  "renderMode": "INPAINT_TELEA",
  "qualityMode": "FAST",
  "domainProfile": "UI",
  "webhookUrl": "https://example.com/webhook"
}
```

**Hằng số (Enums)**:

- `renderMode`: `INPAINT_TELEA`, `INPAINT_NS`, `SOLID_PATCH`, `AI_GEN`.
- `qualityMode`: `FAST`, `ACCURATE`.
- `domainProfile`: `UI`, `MANGA`.

### E1. `WebhookDeliveryV2` (Nội bộ vận hành, không public endpoint trực tiếp)

```json
{
  "deliveryId": "wd_001",
  "eventType": "RENDER.COMPLETED",
  "jobId": "job_001",
  "status": "DELIVERING",
  "attemptCount": 1,
  "maxAttempts": 3,
  "nextRetryAt": null,
  "deadLetteredAt": null
}
```

**Quy tắc**:

- `eventType` cho webhook payload terminal chỉ nhận `RENDER.COMPLETED` hoặc `RENDER.FAILED`.
- `status` thuộc nhóm internal operational status: `PENDING`, `DELIVERING`, `DELIVERED`, `DEAD_LETTER`.
- API public vẫn dùng `camelCase`; trường nội bộ lưu DB/queue có thể materialize theo `snake_case` tương ứng (`event_type`, `claim_version`, `snapshot_id`).

### E2. `WebhookDeliveryAttemptV2` (Nội bộ vận hành)

```json
{
  "deliveryId": "wd_001",
  "attemptNo": 1,
  "responseStatus": 502,
  "durationMs": 820,
  "decision": "RETRY",
  "errorCode": "WEBHOOK_UPSTREAM_5XX"
}
```

### E3. `ApiAuditLogEventV2` (Operational/internal audit)

```json
{
  "request_id": "req_001",
  "actor_id": "actor_001",
  "workspace_id": "ws_001",
  "endpoint": "/v2/render",
  "result_code": 202,
  "decision": "allow",
  "reason": "guard_pass",
  "timestamp": "2026-03-09T10:00:00+00:00"
}
```

**Rules**:

- Required trace fields for every release-critical request are `request_id`, `actor_id`, `workspace_id`, `endpoint`, and `result_code`.
- `result_code` records the final HTTP outcome captured by the audit record, including reject paths such as `408`, `413`, `422`, and `429`.
- Optional audit context may include `decision`, `reason`, `error_code`, `retry_after_seconds`, and limit metadata (`limit_name`, `observed_value`, `limit_value`) when the request is rejected by a guardrail.
- This operational schema intentionally uses `snake_case` to match internal telemetry and evidence artifacts; it is not a public response envelope.

### F. `RenderJobV2`

```json
{
  "jobId": "job_001",
  "status": "RUNNING",
  "claimVersion": 3,
  "progress": 60,
  "resultUrl": null,
  "warnings": [
    {
      "code": "WARN_COMPLEX_BG",
      "blockId": "block_001",
      "message": "Complex background, fallback applied"
    }
  ],
  "fallbackApplied": true,
  "fallbackReason": "COMPLEX_BACKGROUND",
  "deterministicManifest": {
    "provider": "external-ocr",
    "providerModelVersion": "2026-01",
    "providerPayloadVersion": "2026-01-01",
    "adapterVersion": "2.1.0",
    "layoutPolicyVersion": "layout-ui-v2",
    "inpaintPolicyVersion": "inpaint-ui-v2",
    "renderPolicyVersion": "render-v1",
    "algoVersion": "tb-v2.1",
    "domainProfile": "UI",
    "runtimeFingerprint": "cpu-linux-opencv4.10"
  },
  "operatorMetadata": {
    "validatorReportSummary": {
      "missingAnchorsCount": 0,
      "duplicateAnchorsCount": 0,
      "orphanAnchorsCount": 0
    },
    "deterministicManifestSummary": {
      "layoutPolicyVersion": "layout-ui-v2",
      "inpaintPolicyVersion": "inpaint-ui-v2",
      "renderPolicyVersion": "render-v1",
      "algoVersion": "tb-v2.1",
      "runtimeFingerprint": "cpu-linux-opencv4.10"
    },
    "telemetrySafeDiagnostics": {
      "budgetPressure": false,
      "memoryPressure": false,
      "queuePressureClass": "normal"
    }
  }
}
```

**Quy tắc**:

- Trường `warnings[]` chỉ được phép chứa mã `WARN_*`.
- Terminal errors được trả về qua đối tượng `ErrorResponseV2` hoặc qua trường `job.error` khi trạng thái là `FAILED`.
- `deterministicManifest` là bắt buộc cho release candidate và phải chứa đủ version/fingerprint để kiểm soát drift.
- `claimVersion` là metadata public-safe để hỗ trợ truy vết reclaim; `worker_lease_token` là nội bộ và không expose qua public API.
- Dữ liệu `worker_lease_token`, retry-internal traces, và pressure flags chi tiết là internal-only; API công khai chỉ expose metadata an toàn ở mức cần thiết.
- `operatorMetadata` là projection theo quyền: chỉ trả khi caller có role `OPERATOR`; response cho role thông thường có thể không có trường này.
- `operatorMetadata` chỉ chứa telemetry-safe summary; không chứa raw provider payload, lease token, khóa bí mật, hoặc dữ liệu có thể bypass policy.
- Machine-readable contracts (`openapi.v2.1.full.yaml`, JSON Schema bundle) phải khai báo `operatorMetadata` là optional field của `RenderJobV2` để tránh drift với prose/FE typing.

### G. `ErrorResponseV2`

```json
{
  "error": {
    "code": "ERROR_MAPPING_FAILED",
    "message": "Anchor mapping failed",
    "details": {
      "missingAnchors": ["block_010"],
      "duplicateAnchors": ["block_001"],
      "orphanAnchors": ["unknown_block"]
    }
  }
}
```

### H. `SnapshotConflictErrorResponseV2`

```json
{
  "error": {
    "code": "ERROR_SNAPSHOT_CONFLICT",
    "message": "Client snapshot is stale",
    "details": {
      "expectedSnapshotId": "snap_010",
      "providedBaseSnapshotId": "snap_009",
      "latestSnapshotId": "snap_010"
    }
  }
}
```

### I. `RenderAlreadyInProgressErrorResponseV2`

```json
{
  "error": {
    "code": "ERROR_RENDER_ALREADY_IN_PROGRESS",
    "message": "An active render job already exists for this document",
    "details": {
      "documentId": "doc_001",
      "activeJobId": "job_123",
      "activeJobStatus": "RUNNING"
    }
  }
}
```

### J. `RateLimitExceededErrorResponseV2`

```json
{
  "error": {
    "code": "ERROR_RATE_LIMIT_EXCEEDED",
    "message": "Rate limit exceeded for this endpoint",
    "details": {
      "requestId": "req_001",
      "retryAfterSeconds": 30
    }
  }
}
```

### K. `QuotaExceededErrorResponseV2`

```json
{
  "error": {
    "code": "ERROR_QUOTA_EXCEEDED",
    "message": "Workspace quota exceeded for this endpoint",
    "details": {
      "requestId": "req_002"
    }
  }
}
```

### J. Overflow Response Examples (Ví dụ response cho overflow)

**Render completed with unresolved overflow warning**:

```json
{
  "jobId": "job_002",
  "status": "COMPLETED",
  "progress": 100,
  "resultUrl": "https://cdn.example.com/render/job_002.png",
  "warnings": [
    {
      "code": "WARN_OVERFLOW_UNRESOLVED",
      "blockId": "block_001",
      "message": "Text still overflows after fit policy"
    }
  ],
  "fallbackApplied": false,
  "fallbackReason": null
}
```

**Render failed with terminal overflow error**:

```json
{
  "error": {
    "code": "ERROR_RENDER_OVERFLOW",
    "message": "Content does not fit after render policy",
    "details": {
      "snapshotId": "snap_001",
      "blockId": "block_001"
    }
  }
}
```

---

## 4. MVP Safety-Gate Payload Semantics (Ngữ nghĩa dữ liệu chốt chặn an toàn)

1. **Validator Gate**: Quá trình phân tích markdown bắt buộc phải trả về đầy đủ ngữ cảnh ánh xạ (bao gồm các điểm neo bị thiếu, trùng lặp hoặc mồ côi).
2. **Overflow Policy**: Nếu quy tắc khớp văn bản thất bại, hệ thống ưu tiên phát cảnh báo `WARN_OVERFLOW_UNRESOLVED`. Chỉ nâng cấp lên lỗi `ERROR_RENDER_OVERFLOW` khi quy trình kết xuất không thể hoàn tất.
3. **Idempotent Creation Outcome**: API đảm bảo outcome tạo job idempotent theo scope canonical, nhưng không cam kết exactly-once transport ở mức hạ tầng mạng/hàng đợi.
4. **Complex Background**: Đối với nền phức tạp, ưu tiên phát cảnh báo `WARN_COMPLEX_BG` kèm cơ chế dự phòng; chỉ trả lỗi `ERROR_INPAINT_COMPLEXITY` nếu cơ chế dự phòng cũng thất bại.
5. **Deterministic Manifest**: Các payload liên quan tới render/job phải cho phép truy vết đầy đủ `provider/model/policy/algo/runtime` để phục vụ semantic regression.
6. **Snapshot Conflict Safety**: Patch layout bắt buộc đi kèm `baseSnapshotId`; mismatch phải trả `ERROR_SNAPSHOT_CONFLICT` thay vì silent overwrite.
7. **Active Render Safety**: Khi document đã có active job `PENDING|RUNNING`, request render mới phải idempotent replay hoặc trả `ERROR_RENDER_ALREADY_IN_PROGRESS`.
8. **Reference Alignment**: Luồng trạng thái xem `../02_Architecture/Data_Flow_and_States.md` mục `1.1`; hành vi endpoint xem `openapi.md` mục `Edit-to-Render Overflow Sequence`.
9. **Large Document Fetching**: Với tài liệu lớn, server có thể trả metadata `totalPages/loadedPageRange` và yêu cầu fetch blocks theo cửa sổ trang để tránh full hydrate.
10. **Endpoint Guardrails**: `POST /v2/documents/parse` và `POST /v2/render` phải fail-fast với HTTP `429` khi rate-limit hoặc workspace quota đã cạn, dùng canonical codes `ERROR_RATE_LIMIT_EXCEEDED` hoặc `ERROR_QUOTA_EXCEEDED`.
11. **Guardrail Auditability**: Reject path cho rate-limit/quota phải giữ audit context tối thiểu `requestId`, `workspace`, `endpoint`, và `decision` trong telemetry nội bộ; public payload không được lộ rule internals ngoài `requestId` và `retryAfterSeconds` public-safe khi có.

---

## 4.1 Deterministic and Security Extensions (Mở rộng tất định và bảo mật cho MVP)

1. `webhookUrl` nếu được cung cấp phải được xác minh ở tầng callback bằng HMAC signature và timestamp window.
2. `domainProfile` là trường bắt buộc ở API boundary cho mọi `RenderRequestV2`; backend không nhận request thiếu trường này.
3. Idempotency phải được áp dụng theo scope nghiệp vụ (`workspace/actor/endpoint/request_hash`) cho replay outcome, đồng thời dùng `idempotency_key_hash` để phát hiện key-reuse conflict trong cùng scope.
4. Ownership của job phải được bảo vệ bằng lease fencing (`worker_lease_token`, `claim_version`) ở tầng backend; stale worker không được ghi terminal state.
5. Các tín hiệu `memory_pressure` và `budget_pressure` là telemetry nội bộ MVP; không định nghĩa thành mã lỗi public mới trong schema hiện tại.
6. Webhook delivery attempts phải có `deliveryId` + `attemptNo` để receiver và backend đều có thể truy vết idempotent callback handling.

## 4.2 Persistence Alignment Notes (Ghi chú đồng bộ với mô hình lưu trữ)

1. `LayoutDocumentV2.markdown` tương ứng source of truth public-facing của snapshot (`document_layout_snapshots.markdown_content`).
2. `anchors` trong payload là projection từ `anchor_map` đã qua validator, không phải provider-native structure.
3. `block_id` trong `BlockV2` phải quy chiếu tới canonical block layer ở cấp document; snapshot chỉ materialize trạng thái layout/text theo thời điểm.
4. `block_revisions` là audit trail cho thay đổi text theo snapshot, không thay thế payload public của `LayoutDocumentV2`.

---

## 5. Transformation Example (Ví dụ chuyển đổi Provider -> Canonical)

### Dữ liệu đầu vào từ nhà cung cấp (Internal)

```json
{
  "chunks": [
    {
      "id": "chunk-abc",
      "type": "text",
      "markdown": "Name: A",
      "grounding": {
        "page": 0,
        "box": { "left": 0.1, "top": 0.2, "right": 0.2, "bottom": 0.25 }
      }
    }
  ]
}
```

### Dữ liệu đầu ra chuẩn (Canonical)

```json
{
  "blocks": [
    {
      "id": "block_001",
      "page": 0,
      "blockType": "TEXT",
      "polygon": [[80, 200], [160, 200], [160, 250], [80, 250]],
      "boundingBox": { "x": 80, "y": 200, "w": 80, "h": 50 },
      "originalText": "Name: A",
      "warnings": [
        {
          "code": "WARN_RECTANGULAR_POLYGON_INFERRED",
          "message": "Polygon inferred from normalized box"
        }
      ]
    }
  ],
  "layout": {
    "markdown": "[Name: A]{#block_001}",
    "anchors": [
      { "anchorId": "block_001", "blockId": "block_001" }
    ],
    "status": "DRAFT"
  }
}
```

---

## 6. Non-goals for MVP (Các mục tiêu ngoài phạm vi MVP)

- Không bao gồm việc tự động nhận diện bộ phông chữ.
- Không bao gồm việc suy luận đầy đủ về nét chữ và bóng đổ.
- Không hỗ trợ kỹ thuật uốn cong văn bản mức độ cao.

*Lưu ý: Các trường tùy chọn (optional fields) đã được định vị sẵn trong `styleHints` để có thể mở rộng sau giai đoạn MVP mà không làm phá vỡ giao ước dữ liệu hiện tại.*
