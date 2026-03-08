# Database Schema Design V2.1 (MVP)

---

## Purpose

**Mục đích**: Định nghĩa cấu trúc cơ sở dữ liệu (CSDL) phiên bản V2.1 nhằm hỗ trợ các khối đa giác (polygon blocks), tính bất biến của bản ghi (snapshot immutability), các chốt chặn kiểm tra (validator gates) và khả năng truy vết (traceability) cho toàn bộ quy trình từ phân tích đến kết xuất.

## Scope

**Phạm vi**: Các bảng trong PostgreSQL, con trỏ lưu trữ đối tượng (object storage pointers), chiến lược đánh chỉ mục/ràng buộc (index/constraint) và chính sách lưu trữ dữ liệu (retention policy).

## Technical Decisions

**Quyết định kỹ thuật**:

- Lưu trữ đa giác chuẩn (Polygon canonical) dưới dạng dữ liệu `JSONB`.
- Các bản ghi ở trạng thái `ARCHIVED` bắt buộc phải là chỉ đọc (read-only).
- Duy trì chuỗi kiểm thử (audit chain) trong 7 năm, ưu tiên cho các bản ghi, phiên bản chỉnh sửa và công việc kết xuất.
- Dữ liệu thô từ nhà cung cấp (raw provider payload) được lưu trữ dưới dạng con trỏ đối tượng kèm mã băm (hash).

## Open Questions

**Câu hỏi mở**: Các câu hỏi còn mở liên quan schema invariant, index/trigger strategy, hoặc migration rollout được theo dõi tại [../09_Execution_Governance/Open_Questions_and_Decision_Log.md](../09_Execution_Governance/Open_Questions_and_Decision_Log.md).

## Dependencies

**Phụ thuộc**:

- [Schemas.md](../04_API_Contracts/Schemas.md)
- [Enums_and_Error_Registry.md](../04_API_Contracts/Enums_and_Error_Registry.md)
- [Data_Flow_and_States.md](../02_Architecture/Data_Flow_and_States.md)


---

## 1. Core Tables (Các bảng dữ liệu chính)

1. **`workspaces`**
   - Ranh giới phân quyền và dữ liệu (tenancy boundary).

2. **`documents`**
   - Lưu trữ thông tin tài liệu: `id`, `workspace_id`, `filename`, `status`, `current_snapshot_id` và các mốc thời gian.
   - `status` bắt buộc thuộc tập canonical: `UPLOADED`, `PARSING`, `LAYOUT_READY`, `HAS_ACTIVE_RENDER_JOB`, `COMPLETED`, `FAILED`.
   - Khuyến nghị bổ sung trường điều phối: `active_render_job_id`, `last_completed_snapshot_id`, `status_reason_code`.

3. **`document_pages`**
   - Chi tiết từng trang trong tài liệu: `id`, `document_id`, `page_number`, `width_px`, `height_px`.

4. **`document_blocks`**
    - Các khối dữ liệu trong tài liệu:
     - `block_type` (`TEXT`, `FIGURE`, `TABLE`, `DECORATIVE`)
     - `polygon` (`JSONB`, bắt buộc)
     - `bounding_box_json` (`JSONB`, dữ liệu dẫn xuất)
     - `normalized_box` (`JSONB`, tùy chọn)
     - `original_text` (`TEXT`)
      - `confidence`, `angle`, `reading_order`, `style_hints`, `warnings_json`.
      - Thông tin nguồn: `source_provider`, `source_chunk_id`, `source_type`.
   - Mô hình ownership bắt buộc cho MVP:
      - `document_blocks` là **canonical block layer** ở cấp document, được sinh từ normalized extraction đầu tiên.
      - `block_id`, geometry (`polygon`, `bounding_box_json`, `normalized_box`) và source metadata phải ổn định theo cùng input + deterministic manifest.
      - Snapshot **không clone toàn bộ block rows**; snapshot chỉ tham chiếu canonical block layer và lưu materialized layout text/anchor state tương ứng.
      - Nếu re-parse làm thay đổi canonical block identity/geometry, phải tạo chain phiên bản mới ở document level thay vì âm thầm mutate snapshot đã tồn tại.

5. **`document_layout_snapshots`**
    - Các bản ghi bố cục (layout):
       - `markdown_content` (`TEXT`)
       - `anchor_map` (`JSONB`)
      - `status` (`DRAFT`, `LOCKED`, `ARCHIVED`)
      - `is_read_only` (`BOOLEAN`)
       - `validator_report_json` (Báo cáo về các điểm neo thiếu/trùng lặp/mồ côi).
       - Trường khuyến nghị bổ sung cho tính nhất quán trạng thái: `locked_at`, `archived_at`, `lock_reason`.
   - Nguồn chuẩn dữ liệu snapshot cho MVP:
      - `markdown_content` là **source of truth public-facing** cho editable layout state của snapshot.
      - `anchor_map` là projection/materialized mapping được suy ra từ `markdown_content` sau validator pass, tối ưu cho truy vấn và render preparation.
      - `validator_report_json` lưu kết quả validator cuối cùng áp dụng cho snapshot đó; không thay thế `anchor_map`.
      - `base_snapshot_id` nên được lưu để truy vết chain chỉnh sửa và hỗ trợ stale-write protection.

6. **`block_revisions`**
    - Lịch sử chỉnh sửa khối: `id`, `block_id`, `snapshot_id`, `previous_text`, `new_text`.
    - Nguồn chỉnh sửa (`edit_source`): `USER_MARKDOWN`, `API_PATCH`, `SYSTEM_NORMALIZATION`.
   - Vai trò bắt buộc cho MVP:
      - `block_revisions` là audit/event layer cho thay đổi text theo snapshot, **không phải** source of truth trực tiếp để rebuild public layout.
      - Mọi revision phải quy chiếu về đúng `snapshot_id` materialized và `block_id` canonical.
      - Có thể bổ sung `base_snapshot_id`, `actor_id`, `revision_group_id` để gom các thay đổi phát sinh từ một lần patch.

7. **`render_jobs`**
   - Các công việc kết xuất:
      - `status` (`PENDING`, `RUNNING`, `COMPLETED`, `FAILED`)
      - `render_mode`, `quality_mode`, `result_url`.
      - `domain_profile` (`UI`, `MANGA`).
      - Mã lỗi (`error_code`) và thông tin dự phòng (`fallback_applied`, `fallback_reason`).
       - Mã băm chống trùng lặp: `idempotency_key_hash`.
        - Manifest tất định: `deterministic_manifest_json`.
        - Điều phối ổn định: `lease_expires_at`, `last_heartbeat_at`, `attempt_count`.
        - Trường ownership/fencing: `worker_lease_token`, `claim_version`.
       - Trường scope bắt buộc để enforce duplicate handling: `workspace_id`, `document_id`, `snapshot_id`, `endpoint`, `actor_id`, `request_hash`.
       - Trường khuyến nghị cho API semantics: `superseded_by_job_id`, `terminal_written_at`, `last_claimed_at`.

---

## 2. Adapter and Trace Tables (Các bảng chuyển đổi và truy vết)

1. **`extraction_ingestions`**
   - Quản lý dữ liệu trích xuất từ nhà cung cấp:
     - `id`, `document_id`, `provider`, `provider_payload_version`.
      - `payload_url`, `payload_hash`.
      - Trường ngữ cảnh xử lý để cho phép reprocess có kiểm soát: `adapter_version`, `reprocess_reason`.
     - `normalization_status` (`COMPLETED`/`FAILED`).
     - `duration_ms`, `credit_usage`.

2. **`adapter_events`** (Khuyến nghị sử dụng)
   - Nhật ký sự kiện của bộ chuyển đổi: `id`, `ingestion_id`, `event_type`, `code`, `details_json`.

3. **`processing_cache_index`** (Chỉ mục bộ nhớ đệm nhẹ cho MVP)
   - Theo dõi các thành phần đệm: `snapshot_id`, `block_id`, `cache_key`, `cache_type`.
   - Dùng để quản lý các tạo tác (artifacts) như mặt nạ (mask), kết quả phục hồi (inpaint) hoặc gợi ý bố cục.
     - Trường khuyến nghị bổ sung cho MVP: `algo_version`, `expires_at`, `last_accessed_at`, `artifact_size_bytes`.
     - Trường khuyến nghị cho accounting/eviction deterministic: `workspace_id`, `document_id`, `eviction_priority`.

4. **`document_transition_audit_logs`** (Bắt buộc cho MVP auditability)
   - Nhật ký chuyển trạng thái và quyết định nghiệp vụ quan trọng:
     - `id`, `workspace_id`, `document_id`, `snapshot_id`, `job_id`, `entity_type`, `entity_id`.
     - `from_state`, `to_state`, `event_code`, `reason_code`, `details_json`.
     - `actor_id`, `actor_type`, `claim_version`, `created_at`.
    - Bảng này là nguồn chuẩn cho audit/forensics về lifecycle; không thay bằng plain logs.

5. **`webhook_deliveries`** (Bắt buộc nếu bật callback)
   - Theo dõi vòng đời callback cho từng sự kiện webhook:
     - `id`, `workspace_id`, `document_id`, `job_id`, `event_type`, `callback_url`.
     - `status` (`PENDING`, `DELIVERING`, `DELIVERED`, `DEAD_LETTER`).
     - `payload_hash`, `signature_version`, `next_retry_at`, `delivered_at`, `dead_lettered_at`.
     - `max_attempts`, `attempt_count`, `last_error_code`, `last_error_message`.

6. **`webhook_delivery_attempts`** (Audit chi tiết retry)
   - Nhật ký từng lần gửi webhook:
     - `id`, `delivery_id`, `attempt_no`, `request_headers_json`, `request_body_hash`.
     - `response_status`, `response_body_redacted`, `network_error_code`, `duration_ms`.
     - `scheduled_at`, `sent_at`, `finished_at`, `decision` (`RETRY`, `DELIVERED`, `DEAD_LETTER`).
   - Bảng này dùng cho forensics và tuning retry policy; không expose trực tiếp qua public API.

---

## 3. Index and Constraints (Chỉ mục và Ràng buộc)

- Chỉ mục `documents(workspace_id)` để tối ưu truy vấn theo không gian làm việc.
- Ràng buộc kiểm tra `documents.status` chỉ nhận các enum canonical; transition bất hợp lệ phải bị chặn bằng trigger hoặc transition function tập trung.
- Ràng buộc duy nhất (Unique) cho `document_layout_snapshots(document_id, version)`.
- Chỉ mục duy nhất có điều kiện (Partial unique index): Đảm bảo tối đa 1 công việc kết xuất ở trạng thái `PENDING` hoặc `RUNNING` cho mỗi `document_id` trong cùng thời điểm orchestration.
- Nguồn chuẩn replay canonical: `workspace_id + endpoint + actor_id + request_hash`.
- Nguồn chuẩn key-reuse conflict detection: `workspace_id + endpoint + actor_id + idempotency_key_hash`.
- Ghi chú chuẩn hóa thuật ngữ: `request_hash` không đồng nghĩa với `idempotency_key_hash`; cả hai phải được lưu và kiểm theo mục đích khác nhau để tránh drift semantics.
- `actor_id` ở DB-level phải ánh xạ từ authenticated principal cuối cùng của API boundary; service actor nội bộ phải được materialize bằng principal riêng, không để `NULL` mơ hồ trong scope idempotency.
- Ràng buộc duy nhất cho ingestion dedupe có ngữ cảnh xử lý: `extraction_ingestions(document_id, payload_hash, adapter_version)`.
- Trigger ngăn chặn cập nhật/xóa dựa trên `status` (nguồn chuẩn), đồng thời đồng bộ `is_read_only` theo invariant.
- Trigger stale-write protection cho snapshot patch: request ghi mới chỉ hợp lệ khi `base_snapshot_id` hoặc `version` khớp draft hiện tại của document.
- Chỉ mục cho cache lookup: `processing_cache_index(snapshot_id, block_id, cache_type, algo_version)`.
- Ràng buộc unique cache key: `processing_cache_index(cache_key)` để tránh ghi trùng artifact.
- Chỉ mục cho lease/reaper: `render_jobs(status, lease_expires_at)`.
- Chỉ mục cho deterministic forensics: `render_jobs(document_id, created_at, domain_profile)`.
- Chỉ mục cho ownership fencing: `render_jobs(id, claim_version, worker_lease_token)`.
- Chỉ mục cho cache quota/accounting: `processing_cache_index(workspace_id, expires_at, last_accessed_at)`.
- Chỉ mục cho audit truy vết: `document_transition_audit_logs(document_id, created_at)` và `document_transition_audit_logs(job_id, created_at)`.
- Chỉ mục cho webhook scheduler: `webhook_deliveries(status, next_retry_at)`.
- Chỉ mục cho webhook audit: `webhook_delivery_attempts(delivery_id, attempt_no)`.

### 3.1 Foreign Key and Delete Policy Matrix (Ma trận khóa ngoại và ON DELETE)

1. `documents.workspace_id -> workspaces.id` dùng `ON DELETE RESTRICT` để ngăn xóa workspace khi còn document.
2. `document_pages.document_id -> documents.id` dùng `ON DELETE CASCADE` vì page rows là dữ liệu phụ thuộc trực tiếp của document.
3. `document_blocks.document_id -> documents.id` dùng `ON DELETE RESTRICT` để bảo vệ canonical block layer phục vụ audit/rebuild.
4. `document_layout_snapshots.document_id -> documents.id` dùng `ON DELETE RESTRICT` do snapshot nằm trong audit chain.
5. `block_revisions.snapshot_id -> document_layout_snapshots.id` dùng `ON DELETE RESTRICT` để tránh đứt chuỗi chỉnh sửa.
6. `block_revisions.block_id -> document_blocks.id` dùng `ON DELETE RESTRICT` để giữ tính truy vết revision.
7. `render_jobs.document_id -> documents.id` và `render_jobs.snapshot_id -> document_layout_snapshots.id` dùng `ON DELETE RESTRICT` để bảo toàn forensics render.
8. `processing_cache_index.snapshot_id -> document_layout_snapshots.id` dùng `ON DELETE CASCADE` cho artifact cache mang tính ephemeral.
9. `document_transition_audit_logs.document_id -> documents.id` và `document_transition_audit_logs.job_id -> render_jobs.id` dùng `ON DELETE RESTRICT`.
10. `webhook_deliveries.job_id -> render_jobs.id` và `webhook_deliveries.document_id -> documents.id` dùng `ON DELETE RESTRICT`.
11. `webhook_delivery_attempts.delivery_id -> webhook_deliveries.id` dùng `ON DELETE CASCADE` để dọn attempt rows khi delivery record bị purge theo retention policy.

**Nguyên tắc tổng quát**:

- Dữ liệu thuộc audit/lifecycle chain (`snapshots`, `revisions`, `jobs`, `audit logs`, `webhook deliveries`) ưu tiên `RESTRICT`.
- Dữ liệu ephemeral/cache hoặc child-log gắn 1-1 với parent purge policy có thể dùng `CASCADE` có kiểm soát.

### 3.2 Hot-path Query and Locking Notes (Ghi chú truy vấn nóng và khóa)

1. Các truy vấn nóng của MVP gồm: tra cứu idempotency cho `POST /v2/render`, tra cứu trạng thái job cho `GET /v2/jobs/{jobId}`, và các luồng claim/reclaim/heartbeat trên `render_jobs`.
2. Các transaction claim/reclaim phải giữ phạm vi cập nhật tối thiểu và tránh giữ lock lâu trên cùng job row.
3. Polling trạng thái job từ API không nên kéo toàn bộ payload debug/internal fields; chỉ đọc các cột public-safe cần thiết.
4. Cache trạng thái ngắn hạn ở Redis chỉ là lớp giảm tải đọc; nguồn chuẩn lifecycle vẫn là PostgreSQL.
5. Mọi tối ưu read-path không được làm suy yếu các invariant DB-level cho idempotency, snapshot immutability, và stale-completion protection.
6. Transaction `POST /v2/render` phải khóa tối thiểu `documents` row tương ứng trước khi quyết định tạo job mới, trả lại job cũ, hoặc trả `ERROR_RENDER_ALREADY_IN_PROGRESS`.
7. Transaction `PATCH /layout` phải xác minh `base_snapshot_id`/version trước khi materialize snapshot mới để chặn multi-tab overwrite.

### 3.3 SQL Reference Templates (Mẫu SQL tham chiếu triển khai)

1. Partial unique index cho single-active-render-job:

```sql
CREATE UNIQUE INDEX uq_render_jobs_active_per_document
ON render_jobs (document_id)
WHERE status IN ('PENDING', 'RUNNING');
```

2. Canonical replay uniqueness:

```sql
CREATE UNIQUE INDEX uq_render_jobs_replay_scope
ON render_jobs (workspace_id, endpoint, actor_id, request_hash);
```

2b. Key-reuse conflict detection uniqueness:

```sql
CREATE UNIQUE INDEX uq_render_jobs_idempotency_key_scope
ON render_jobs (workspace_id, endpoint, actor_id, idempotency_key_hash);
```

3. Snapshot version uniqueness theo document:

```sql
CREATE UNIQUE INDEX uq_layout_snapshot_version
ON document_layout_snapshots (document_id, version);
```

4. Stale-write guard pattern (pseudo-trigger):

```sql
-- reject patch if base_snapshot_id != documents.current_snapshot_id
-- emit domain conflict mapped to ERROR_SNAPSHOT_CONFLICT at API layer
```

5. Document status enum check (pseudo-constraint):

```sql
CHECK (status IN ('UPLOADED', 'PARSING', 'LAYOUT_READY', 'HAS_ACTIVE_RENDER_JOB', 'COMPLETED', 'FAILED'))
```

6. Webhook deliveries active scheduling index:

```sql
CREATE INDEX idx_webhook_deliveries_next_retry
ON webhook_deliveries (status, next_retry_at)
WHERE status IN ('PENDING', 'DELIVERING');
```

7. Webhook attempt uniqueness per delivery:

```sql
CREATE UNIQUE INDEX uq_webhook_attempt_no
ON webhook_delivery_attempts (delivery_id, attempt_no);
```

---

## 4. Integrity Rules (Quy tắc toàn vẹn dữ liệu)

1. Mọi khối văn bản `TEXT` trong một bản ghi hợp lệ bắt buộc phải có thông tin ánh xạ điểm neo (anchor mapping).
2. Các khối `FIGURE`, `TABLE`, `DECORATIVE` không tham gia vào việc tạo điểm neo chỉnh sửa trong giai đoạn MVP.
3. Đa giác (`polygon`) là định dạng hình học chuẩn và không được phép để trống (null).
4. Nếu quá trình phân tích hoặc chuyển đổi thất bại, hệ thống không được phép tạo bản ghi ở trạng thái `LAYOUT_READY`.
5. Mọi dữ liệu từ nhà cung cấp trích xuất bắt buộc phải đi kèm mã băm `payload_hash`.
6. `render_jobs.deterministic_manifest_json` là bắt buộc với mọi run thuộc release candidate.
7. Nếu `status = RUNNING` và `lease_expires_at` quá hạn mà không có heartbeat hợp lệ, job phải vào quy trình reaper theo policy.
8. Chỉ worker có `worker_lease_token` hiện tại mới được phép heartbeat hoặc ghi trạng thái kết thúc cho job.
9. `claim_version` phải tăng đơn điệu khi job được reclaim để chặn stale completion.
10. Tại mọi thời điểm, document chỉ được có tối đa một active render job ở tập trạng thái `PENDING` hoặc `RUNNING`.
11. Snapshot mới được tạo từ patch chỉ hợp lệ khi dựa trên draft hiện tại của document; nếu không phải reject ở DB/API boundary với semantics conflict chuẩn.

### Invariants bắt buộc cho vòng đời document (MVP)

1. `documents.status` chỉ được phép chuyển theo luồng chuẩn: `UPLOADED -> PARSING -> LAYOUT_READY -> HAS_ACTIVE_RENDER_JOB -> COMPLETED|FAILED`.
2. `HAS_ACTIVE_RENDER_JOB` chỉ hợp lệ khi `active_render_job_id` trỏ tới job đang ở `PENDING` hoặc `RUNNING`.
3. Khi active job đi vào terminal state, `active_render_job_id` phải được xóa hoặc cập nhật atomically trong cùng transaction điều phối.
4. `current_snapshot_id` luôn phải trỏ tới draft hiện hành hoặc archived snapshot mới nhất theo policy lifecycle; không được trỏ tới snapshot không cùng `document_id`.
5. Nếu render thành công, `last_completed_snapshot_id` phải trỏ tới snapshot vừa `ARCHIVED`.

### Invariants bắt buộc cho vòng đời snapshot (MVP)

1. Nguồn chuẩn cho vòng đời là `status`; `is_read_only` phải luôn đồng bộ với `status` qua trigger DB.
2. Ánh xạ mutability bắt buộc:
   - `DRAFT` -> `is_read_only = false`
   - `LOCKED` -> `is_read_only = true`
   - `ARCHIVED` -> `is_read_only = true`
3. Chuyển trạng thái chỉ hợp lệ theo chiều tiến: `DRAFT -> LOCKED -> ARCHIVED`.
4. Không cho phép rollback từ `LOCKED/ARCHIVED` về `DRAFT`; không cho phép `ARCHIVED -> LOCKED`.
5. Trạng thái `ARCHIVED` là bất biến vĩnh viễn: chặn update/delete với payload nghiệp vụ.

---

## 5. Retention Policy (Chính sách lưu trữ dữ liệu)

### Chuỗi kiểm thử chuẩn (Lưu trữ 7 năm)

- Các bản ghi đã lưu trữ (archived snapshots).
- Lịch sử chỉnh sửa khối (block revisions).
- Siêu dữ liệu của công việc kết xuất (render job metadata).
- Nhật ký chuyển đổi và kiểm thử (transition/audit logs).
- Metadata webhook deliveries (`delivery_id`, `event_type`, `job_id`, `status`, `delivered_at`, `dead_lettered_at`, `signature_version`).

### Các tạo tác vận hành (Lưu trữ 30-90 ngày)

- Dữ liệu thô từ nhà cung cấp (raw provider payload objects).
- Các tạo tác gỡ lỗi tạm thời (temporary debug artifacts).
- Các dữ liệu trong bộ nhớ đệm (cache artifacts).

**Chi tiết retention cho webhook delivery artifacts (MVP bắt buộc)**:

- `webhook_deliveries`: metadata lifecycle giữ 7 năm theo chuỗi audit; payload/debug fields chi tiết chỉ giữ tối thiểu 90 ngày.
- `webhook_delivery_attempts`: giữ 30-90 ngày tùy khối lượng; response body chỉ lưu bản redacted.
- Bản ghi `DEAD_LETTER` không được xóa trước khi có audit export hoặc hết retention window.

**Chi tiết retention cho cache artifacts (MVP bắt buộc)**:

- Preview cache: TTL 24 giờ.
- Export cache: TTL 72 giờ.
- Eviction policy: ưu tiên loại bỏ artifact có `expires_at` nhỏ hơn hiện tại, sau đó theo `last_accessed_at` cũ nhất.
- Khi `algo_version` thay đổi, artifact cũ được xem là hết hiệu lực logic và không được tái sử dụng.
- Bổ sung quota tối thiểu cho MVP: giới hạn tổng `artifact_size_bytes` theo `workspace_id` để tránh noisy-neighbor.

*Lưu ý: Các quy định về tuân thủ có thể kéo dài thời gian lưu trữ đối với một số dữ liệu vận hành tùy theo hợp đồng cụ thể.*

### 5.1 Operational Review Notes (Ghi chú review vận hành)

1. Định kỳ rà soát tình trạng index cho các bảng nóng: `render_jobs`, `document_layout_snapshots`, `processing_cache_index`.
2. Theo dõi tăng trưởng dữ liệu audit và transition logs để tránh ảnh hưởng truy vấn nghiệp vụ nóng.
3. Khi mở rộng retention hoặc thêm forensic fields, phải đánh giá tác động tới write amplification và kế hoạch archive/partition phù hợp.
4. `document_transition_audit_logs` nên được partition theo thời gian khi khối lượng tăng vượt ngưỡng vận hành để giữ ổn định query nóng.

---

## 6. MVP vs Post-MVP (Các tính năng hiện tại và tương lai)

**Bắt buộc trong giai đoạn MVP**:

- Triển khai đầy đủ các bảng và chỉ mục được mô tả trong các mục 1 đến 3.
- Ràng buộc "một active render job" (`PENDING|RUNNING`) cho mỗi document.
- Các trigger đảm bảo tính bất biến của bản ghi.
- Lưu trữ bền vững các báo cáo từ bộ kiểm tra (validator report).
- Lưu trữ bền vững audit/transition logs ở nguồn chuẩn DB.

**Hạng mục sau giai đoạn MVP**:

- Nâng cấp các thao tác hình học bằng PostGIS.
- Bố sung các bảng hồ sơ phong cách (style profiling) chi tiết hơn.
- Cơ chế điều phối bộ nhớ đệm nâng cao (advanced cache orchestration).
