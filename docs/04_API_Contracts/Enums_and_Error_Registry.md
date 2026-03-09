# Enums and Error Registry V2

---

## Purpose

**Mục đích**: Cung cấp nguồn chuẩn duy nhất (single source of truth) cho các trạng thái, mã cảnh báo (warning), mã lỗi (error) và quy ước điểm neo (anchor) của TextBridge V2.1 MVP.

## Scope

**Phạm vi**: Áp dụng cho toàn bộ thư mục `docs/`, các hợp đồng API public `/v2/`, các dịch vụ backend, trình soạn thảo frontend, các chốt chặn QA (QA gates) và các chỉ số đo lường DevOps.

## Technical Decisions

**Quyết định kỹ thuật**:

- Trạng thái công việc bất đồng bộ (Async job status) cố định với 4 giá trị: `PENDING`, `RUNNING`, `COMPLETED`, `FAILED`.
- Trạng thái bản ghi (Snapshot status) cố định với 3 giá trị: `DRAFT`, `LOCKED`, `ARCHIVED`.
- Tất cả các mã lỗi public bắt buộc bắt đầu bằng tiền tố `ERROR_`; tất cả các cảnh báo bắt đầu bằng tiền tố `WARN_`.
- Điểm neo chuẩn (Anchor canonical) duy nhất: `[Text]{#block_id}`, trong đó `block_id` ánh xạ 1-1 tới một khối văn bản (`TEXT` block).

## Open Questions

**Câu hỏi mở**: Các câu hỏi còn mở liên quan enum/error/warning taxonomy hoặc release semantics được theo dõi tại [../09_Execution_Governance/Open_Questions_and_Decision_Log.md](../09_Execution_Governance/Open_Questions_and_Decision_Log.md).

## Dependencies

**Phụ thuộc**:

- [Schemas.md](Schemas.md)
- [openapi.md](openapi.md)
- [MVP_Hardening_Decisions.md](../02_Architecture/MVP_Hardening_Decisions.md)
- [Data_Flow_and_States.md](../02_Architecture/Data_Flow_and_States.md)
- [Quality_Assurance.md](../08_Testing_QA/Quality_Assurance.md)


---

## 1. Canonical Enums (Danh mục hằng số chuẩn)

### A. Render Job Status (Trạng thái công việc kết xuất)

| Enum | Ý nghĩa (Meaning) |
| :--- | :--- |
| `PENDING` | Công việc đã vào hàng đợi, chờ hệ thống (worker) xử lý. |
| `RUNNING` | Hệ thống đang trong quá trình xử lý. |
| `COMPLETED` | Xử lý thành công, kết quả có sẵn tại `resultUrl`. |
| `FAILED` | Xử lý thất bại sau khi đã áp dụng chính sách thử lại (retry policy). |

### B. Snapshot Status (Trạng thái bản ghi dữ liệu)

| Enum | Ý nghĩa (Meaning) | Khả năng thay đổi (Mutability) |
| :--- | :--- | :--- |
| `DRAFT` | Bản ghi đang trong quá trình chỉnh sửa. | Có thể ghi (Writable) |
| `LOCKED` | Bản ghi đang được sử dụng để kết xuất. | Chỉ đọc tạm thời (Read-only) |
| `ARCHIVED` | Kết xuất thành công và đã đưa vào chuỗi kiểm thử (audit chain). | Chỉ đọc vĩnh viễn (Read-only) |

### C. Document State (Trạng thái tài liệu)

| Enum | Ý nghĩa (Meaning) |
| :--- | :--- |
| `UPLOADED` | Tệp tin đã được tải lên thành công. |
| `PARSING` | Đang trong quá trình trích xuất và chuẩn hóa dữ liệu (adapter normalization). |
| `LAYOUT_READY` | Đã hoàn tất các khối chuẩn và tạo bản ghi nháp (snapshot draft). |
| `HAS_ACTIVE_RENDER_JOB` | Có ít nhất một công việc kết xuất đang ở trạng thái `PENDING` hoặc `RUNNING`. |
| `COMPLETED` | Có ít nhất một kết quả kết xuất thành công. |
| `FAILED` | Xảy ra lỗi nghiệp vụ trong quá trình phân tích, chuẩn hóa hoặc kết xuất. |

### D. Block Type (Loại khối dữ liệu)

| Enum | Ý nghĩa (Meaning) | Có thể chỉnh sửa (Editable) |
| :--- | :--- | :--- |
| `TEXT` | Khối văn bản, cho phép thay đổi nội dung. | Có |
| `FIGURE` | Khối hình ảnh hoặc đối tượng không phải văn bản. | Không |
| `TABLE` | Khối bảng biểu (Trong MVP hiện tại chỉ hỗ trợ xem). | Không |
| `DECORATIVE` | Khối trang trí, biểu tượng hoặc hình khối. | Không |

### E. Domain Profile (Hồ sơ miền dữ liệu)

| Enum | Ý nghĩa (Meaning) |
| :--- | :--- |
| `UI` | Tối ưu cho ảnh chụp giao diện và layout LTR tiêu chuẩn. |
| `MANGA` | Tối ưu cho bong bóng hội thoại Manga/Webtoon và thứ tự đọc ưu tiên từ extraction. |

### F. Internal Operational Status (Trạng thái vận hành nội bộ)

**Lưu ý**: Nhóm này phục vụ orchestration/runtime nội bộ, không phải public lifecycle enums của document/snapshot/render job.

| Enum | Ý nghĩa (Meaning) | Phạm vi |
| :--- | :--- | :--- |
| `DEAD_LETTER` | Message hoặc delivery đã vượt ngưỡng retry và bị đưa vào luồng xử lý DLQ. | Queue/Webhook internal |
| `DELIVERING` | Webhook delivery đang trong tiến trình gửi callback. | Webhook internal |
| `DELIVERED` | Callback đã gửi thành công và nhận response hợp lệ theo policy. | Webhook internal |
| `RETRY` | Quyết định thử lại cho delivery attempt sau lỗi tạm thời. | Queue/Webhook internal |

### G. Internal Event Types (Sự kiện nội bộ chuẩn)

**Lưu ý**: Nhóm này là orchestration/internal callback taxonomy, không phải public lifecycle enums.

| Enum | Ý nghĩa (Meaning) | Phạm vi |
| :--- | :--- | :--- |
| `RENDER_JOB_CREATED` | Sự kiện tạo render job mới sau checkpoint API. | Queue internal |
| `RENDER_JOB_RETRY_SCHEDULED` | Sự kiện lên lịch retry cho render job theo policy. | Queue internal |
| `WEBHOOK_DELIVERY_SCHEDULED` | Sự kiện lên lịch gửi webhook cho terminal render outcome. | Queue/Webhook internal |
| `RENDER.COMPLETED` | Loại sự kiện callback ra ngoài khi job hoàn tất thành công. | Webhook payload |
| `RENDER.FAILED` | Loại sự kiện callback ra ngoài khi job kết thúc thất bại. | Webhook payload |

### H. Naming Convention Rules (Quy tắc đặt tên)

1. Public API payload dùng `camelCase` (ví dụ: `snapshotId`, `baseSnapshotId`, `claimVersion`, `eventType`).
2. DB columns và queue internal payload ưu tiên `snake_case` (ví dụ: `snapshot_id`, `base_snapshot_id`, `claim_version`, `event_type`).
3. Mapping giữa public/internal naming phải được nêu rõ trong docs liên quan; không coi khác biệt casing là khác semantics.

---

## 2. Canonical Warning Codes (`WARN_*`) (Danh mục mã cảnh báo)

| Mã (Code) | Ý nghĩa (Meaning) | Đối tượng sử dụng (Consumer) |
| :--- | :--- | :--- |
| `WARN_LOW_CONFIDENCE` | Độ tin cậy OCR thấp hơn ngưỡng quy định. | UI, QA |
| `WARN_MISSING_CONFIDENCE` | Không nhận được thông tin độ tin cậy từ nguồn OCR/nhà cung cấp. | UI, QA |
| `WARN_RECTANGULAR_POLYGON_INFERRED` | Đa giác được suy luận dựa trên khung bao chuẩn hóa. | Backend, QA |
| `WARN_MISSING_PAGE_GROUNDING` | Thiếu thông tin định vị trang đầy đủ, đã sử dụng cơ chế dự phòng. | Backend |
| `WARN_FIGURE_BLOCK_NON_EDITABLE` | Khối hình ảnh đang ở chế độ không cho phép chỉnh sửa. | Frontend |
| `WARN_COMPLEX_BG` | Nền quá phức tạp, đã áp dụng cơ chế phục hồi nền dự phòng an toàn. | UI, QA |
| `WARN_OVERFLOW_UNRESOLVED` | Đã thực hiện quy tắc khớp văn bản nhưng vẫn còn tình trạng tràn chữ. | UI, QA |

**Quy tắc**: Các mã `WARN_*` chỉ mang tính chất thông báo về chất lượng, không thay thế cho mã `ERROR_*` khi xảy ra terminal error dẫn đến dừng quy trình; terminal errors được trả qua `ErrorResponseV2` hoặc `job.error` khi job ở trạng thái `FAILED`.

---

## 3. Canonical Error Codes (`ERROR_*`) (Danh mục mã lỗi)

### A. Validation and Mapping (Kiểm tra và Ánh xạ)

| HTTP | Mã (Code) | Ý nghĩa (Meaning) | Thử lại (Retry) |
| :--- | :--- | :--- | :--- |
| 400 | `ERROR_MAPPING_FAILED` | Điểm neo markdown không khớp với bất kỳ khối hiện có nào. | Không |
| 400 | `ERROR_INVALID_POLYGON` | Định dạng đa giác không hợp lệ (sai cấu trúc/số điểm/tự giao nhau). | Không |

### B. Provider Adapter (Bộ chuyển đổi nhà cung cấp)

| HTTP | Mã (Code) | Ý nghĩa (Meaning) | Thử lại (Retry) |
| :--- | :--- | :--- | :--- |
| 400 | `ERROR_PROVIDER_PAYLOAD_INVALID` | Dữ liệu từ nhà cung cấp sai cấu trúc hoặc thiếu trường bắt buộc. | Không |
| 400 | `ERROR_PROVIDER_GROUNDING_INVALID` | Thông tin định vị `grounding.box` hoặc `page` không hợp lệ. | Không |
| 422 | `ERROR_PROVIDER_PAGE_DIMENSIONS_MISSING` | Thiếu kích thước trang để tính toán tỷ lệ khung bao. | Tùy điều kiện |
| 422 | `ERROR_ANCHOR_NORMALIZATION_FAILED` | Không thể chuyển đổi điểm neo từ nhà cung cấp sang định dạng chuẩn. | Không |
| 500 | `ERROR_ADAPTER_NORMALIZATION_FAILED` | Lỗi hệ thống trong quá trình chuẩn hóa adapter. | Có |

### C. Render and Quality (Kết xuất và Chất lượng)

| HTTP | Mã (Code) | Ý nghĩa (Meaning) | Thử lại (Retry) |
| :--- | :--- | :--- | :--- |
| 422 | `ERROR_RENDER_OVERFLOW` | Nội dung không khớp sau khi áp dụng quy tắc và không thể tự giải quyết. | Thường là không |
| 422 | `ERROR_INPAINT_COMPLEXITY` | Nền quá phức tạp đối với chế độ phục hồi (inpaint) hiện tại. | Tùy chọn |

### D. Policy and Integrity (Chính sách và Tính toàn vẹn)

| HTTP | Mã (Code) | Ý nghĩa (Meaning) | Thử lại (Retry) |
| :--- | :--- | :--- | :--- |
| 403 | `ERROR_CONTENT_POLICY_VIOLATION` | Tài liệu bị chặn do vi phạm các chính sách tuân thủ nội dung. | Không |
| 409 | `ERROR_IDEMPOTENCY_CONFLICT` | Trùng lặp `Idempotency-Key` nhưng dữ liệu gửi lên khác nhau. | Không |
| 409 | `ERROR_SNAPSHOT_CONFLICT` | Bản nháp client đang sửa đã cũ so với snapshot hiện tại của server. | Không |
| 409 | `ERROR_RENDER_ALREADY_IN_PROGRESS` | Tài liệu đã có render job đang xử lý; request mới không tạo job mới. | Không |
| 429 | `ERROR_RATE_LIMIT_EXCEEDED` | Vượt ngưỡng request-rate cho endpoint parse/render; caller phải chờ trước khi gửi lại. | Có |
| 429 | `ERROR_QUOTA_EXCEEDED` | Workspace đã cạn quota parse/render cho chu kỳ hiện hành. | Không cho đến khi quota được cấp lại |

**Quy tắc idempotency cho MVP**:

1. Scope nghiệp vụ bắt buộc: `workspace + endpoint + actor + request_hash`.
2. Cùng `Idempotency-Key` và cùng `request_hash` trong cùng scope phải trả cùng `job_id`.
3. Cùng `Idempotency-Key` nhưng khác `request_hash` trong cùng scope phải trả `ERROR_IDEMPOTENCY_CONFLICT`.
4. Các tín hiệu áp lực tài nguyên (`memory_pressure`, `budget_pressure`) là telemetry nội bộ trong MVP, không mở thêm mã lỗi public mới.
5. API idempotency cam kết outcome tạo job nhất quán theo scope canonical; không định nghĩa thêm mã lỗi cho transport-level duplicate delivery.

**Quy tắc snapshot conflict cho MVP**:

1. `PATCH /v2/documents/{documentId}/layout` bắt buộc gửi `baseSnapshotId` theo snapshot mà client đang chỉnh sửa.
2. Nếu `baseSnapshotId` không trùng với draft hiện tại của server, API trả `ERROR_SNAPSHOT_CONFLICT` và không ghi đè dữ liệu.
3. Conflict details tối thiểu gồm `expectedSnapshotId`, `providedBaseSnapshotId`, `latestSnapshotId`.

**Quy tắc active render cho MVP**:

1. Khi tài liệu đã có job `PENDING` hoặc `RUNNING`, API không được tạo thêm job mới cho cùng document.
2. Nếu request render không thể được hợp nhất theo idempotency scope/hash của job hiện hữu, API trả `ERROR_RENDER_ALREADY_IN_PROGRESS`.
3. Nếu request có cùng idempotency scope/hash với job hiện hữu, API trả lại cùng `job_id` theo idempotent creation outcome.

**Quy tắc rate-limit/quota guard cho MVP**:

1. `POST /v2/documents/parse` và `POST /v2/render` phải đánh giá rate-limit/quota trước khi admit parse/render work hoặc enqueue job mới.
2. Vượt rate-limit trả HTTP `429` với `ERROR_RATE_LIMIT_EXCEEDED`; nếu public-safe thì có thể kèm `retryAfterSeconds`.
3. Vượt workspace quota trả HTTP `429` với `ERROR_QUOTA_EXCEEDED`.
4. Reject path phải ghi audit/telemetry nội bộ đủ để truy vết theo `request_id`, `workspace_id`, `endpoint`, và `decision`, nhưng không lộ rule state nội bộ ra public payload.

---

## 4. Canonical Anchor Contract (Giao ước điểm neo chuẩn)

1. Cú pháp duy nhất được chấp nhận: `[Text]{#block_id}`.
2. `block_id` phải ánh xạ 1-1 tới một khối loại `TEXT` trong bản ghi snapshot.
3. Các khối loại `FIGURE`, `TABLE`, `DECORATIVE` không được phép tạo điểm neo chỉnh sửa trong giai đoạn MVP.
4. Trường hợp điểm neo bị hỏng, thiếu hoặc trùng lặp sẽ trả về lỗi `ERROR_MAPPING_FAILED` và chặn quy trình kết xuất.

---

## 5. Governance Rules (Quy chuẩn quản trị)

1. Mọi tài liệu định nghĩa về trạng thái, cảnh báo, lỗi và điểm neo phải tham chiếu tới tệp tin này.
2. Tuyệt đối không tự ý bổ sung các định nghĩa mới ở các tệp tin khác khi chưa cập nhật vào danh mục chuẩn này.
3. Mọi thay đổi bắt buộc phải được đồng bộ hóa tối thiểu tại các tài liệu sau:
   - [openapi.md](openapi.md)
   - [Schemas.md](Schemas.md)
   - [Data_Flow_and_States.md](../02_Architecture/Data_Flow_and_States.md)
   - [Quality_Assurance.md](../08_Testing_QA/Quality_Assurance.md)
4. API công khai chỉ cam kết các giao ước chuẩn; các biến động về dữ liệu từ nhà cung cấp là vấn đề xử lý nội bộ của tầng adapter.
5. Ngưỡng phát hành MVP bắt buộc: không hạng mục nào trong scorecard dưới `3.5/5`, điểm trung bình `>= 4.2/5`.
6. Mọi run phát hành phải có `deterministic_manifest` đầy đủ các version quan trọng (`provider/model/payload/adapter/policy/algo/runtime`).
7. Determinism cho MVP được đánh giá theo ngữ nghĩa nghiệp vụ; không dùng pixel-perfect output làm chuẩn pass/fail của registry governance.
