# System Overview and Architecture V2.1

---

## Purpose

**Mục đích**: Mô tả kiến trúc tổng thể V2.1 theo hướng CPU-first, snapshot-centric, và dễ mở rộng sau MVP mà không phá vỡ contracts.

## Scope

**Phạm vi**: API tier, worker tier, adapter isolation, storage, orchestration, observability.

## Technical Decisions

**Quyết định kỹ thuật**:

- CPU baseline 8GB cho toàn bộ xử lý MVP.
- Snapshot immutability phục vụ audit (`ARCHIVED` read-only).
- Standardized async lifecycle (`PENDING`, `RUNNING`, `COMPLETED`, `FAILED`).
- Policy and Validation Layer nằm giữa layout và render.

## Open Questions

**Câu hỏi mở**: Các câu hỏi còn mở liên quan runtime profile, orchestration, hoặc release architecture decisions được theo dõi tại [../09_Execution_Governance/Open_Questions_and_Decision_Log.md](../09_Execution_Governance/Open_Questions_and_Decision_Log.md).

## Dependencies

**Phụ thuộc**:

- [Data_Flow_and_States.md](Data_Flow_and_States.md)
- [MVP_Hardening_Decisions.md](MVP_Hardening_Decisions.md)
- [Schemas.md](../04_API_Contracts/Schemas.md)
- [Enums_and_Error_Registry.md](../04_API_Contracts/Enums_and_Error_Registry.md)
- [Four_Stage_Pipeline_V2.md](../05_AI_Engines/Four_Stage_Pipeline_V2.md)
- [Quality_Assurance.md](../08_Testing_QA/Quality_Assurance.md)
- [Database_Schema.md](../03_Database_Design/Database_Schema.md)


Cross-reference implementation notes:

- Deterministic Stage 2/3 algorithms, fallback thresholds, stage budgets, cache/invalidation, telemetry: [Four_Stage_Pipeline_V2.md](../05_AI_Engines/Four_Stage_Pipeline_V2.md).
- QA gates for stage-level budgets and deterministic checks: [Quality_Assurance.md](../08_Testing_QA/Quality_Assurance.md).
- Retry/backoff/jitter profile and consistency semantics: [Data_Flow_and_States.md](Data_Flow_and_States.md).
- Cache index fields, lookup indexes, TTL/eviction retention: [Database_Schema.md](../03_Database_Design/Database_Schema.md).

---

## 1. Core Components

### A. API and Editing

- `Document Ingestion Service`
- `Layout API Service`
- `Render API Service`

### B. Processing Workers

- Extraction workers
- Adapter normalization workers
- Inpaint/render workers
- Render ownership safety: claim/lease/heartbeat/reclaim với `worker_lease_token` + `claim_version` để chặn stale completion.

### C. Policy and Validation Layer (New MVP Gate)

- Anchor validator (missing/duplicate/orphan).
- Render pre-checks (overflow risk, complex background signal).
- Warning/error decision policy theo registry.
- Deterministic validator ordering theo `block_id asc` và `readingOrderConfidence` gate cho domain MANGA.
- Deterministic inpaint policy gồm `measurement_ring`, seam check formal, radius map theo `d`, và chuỗi fallback chốt cứng.

### D. Data Plane

- PostgreSQL: metadata canonical.
- Object storage: source/output/artifacts.
- Queue broker: orchestration async.
- Redis: idempotency + short-lived cache.

---

## 2. Data Contracts Through Layers

1. Provider payload (internal) -> adapter normalization.
2. Canonical blocks/layout -> frontend/backend APIs.
3. Snapshot + revision -> render job -> archived output.

Rule: Public boundary không expose provider-shaped schemas.

---

## 3. Incremental Processing Strategy

MVP không rerun full pipeline cho mỗi edit:

1. Edit block nào -> recompute block đó + vùng liên quan.
2. Cache theo `snapshot_id` + `block_id` cho mask/background/layout hints.
3. Preview mode ưu tiên latency; export mode ưu tiên quality.
4. Invalidation neighborhood phải theo công thức overlap canonical và danh sách block invalidated được sort `block_id asc`.

Implementation reference:

- Cache key and invalidation policy: [Four_Stage_Pipeline_V2.md](../05_AI_Engines/Four_Stage_Pipeline_V2.md).
- Cache schema/index/retention: [Database_Schema.md](../03_Database_Design/Database_Schema.md).

Deterministic governance reference:

- Manifest contract and version pinning: [Four_Stage_Pipeline_V2.md](../05_AI_Engines/Four_Stage_Pipeline_V2.md) (mục 7.1).

### 3.1 Runtime Boundaries and Backpressure Principles

**Mục đích**: Chốt ranh giới vận hành giữa lớp API và lớp worker để hệ thống giữ ổn định dưới tải biến thiên mà không làm lệch ngữ nghĩa vòng đời.

**Quy tắc**:

1. **Lớp API** chỉ xử lý contract validation, auth/workspace guard, idempotency checks, snapshot/job transitions hợp lệ và enqueue orchestration; không chạy Stage 3-4 trong request thread.
2. **Lớp worker** sở hữu toàn bộ xử lý nặng (`parse/normalize/inpaint/render`) và chịu trách nhiệm ghi telemetry theo stage.
3. Khi áp lực hàng đợi tăng liên tục (`queue age` hoặc `queue depth`), hệ thống ưu tiên giữ ngữ nghĩa kết quả ổn định thay vì tăng song song trong cùng worker profile.
4. **Backpressure** là cơ chế bắt buộc ở orchestration layer; retry không được khuếch đại tải hoặc tạo duplicate completion.
5. **Runtime load controls** không được tạo thêm public lifecycle enums ngoài tập canonical đã công bố.

### 3.2 Queue Contract and DLQ Ownership (Hợp đồng message queue và quyền sở hữu DLQ)

1. API sau khi hoàn tất transactional checkpoint phải enqueue message orchestration có `event_type` chuẩn, không gửi payload provider-shaped.
2. Message tối thiểu cho render orchestration gồm: `event_type`, `event_version`, `workspace_id`, `document_id`, `snapshot_id`, `job_id`, `idempotency_scope_hash`, `claim_version`.
3. `event_type` khuyến nghị cho MVP: `RENDER_JOB_CREATED`, `RENDER_JOB_RETRY_SCHEDULED`, `WEBHOOK_DELIVERY_SCHEDULED`.
4. Worker consumer phải xử lý idempotent theo `job_id + claim_version`; duplicate delivery không được tạo terminal outcome trùng.
5. Retry policy tại queue layer phải có backoff+jitter và giới hạn attempts; quá ngưỡng phải đi vào DLQ với metadata lý do.
6. DLQ ownership thuộc runtime operations (SRE/Ops) phối hợp cùng backend owner; việc re-drive phải có runbook và audit trail.
7. DLQ re-drive không được bypass lease fencing hoặc stale-completion guard ở backend.
8. Queue contract versioning phải explicit (`event_version`) để rollout an toàn giữa API và worker release không đồng bộ.
9. Quy ước đặt tên: queue/internal events dùng `snake_case` fields (`event_type`, `event_version`, `snapshot_id`, `claim_version`); webhook payload gửi ra ngoài dùng `camelCase` (`eventType`, `snapshotId`, `claimVersion`).

---

## 4. Observability Model

Bắt buộc log theo:

- `document_id`, `snapshot_id`, `block_id`, `job_id`
- stage latency
- warning/error codes
- fallback decisions theo chuỗi dự phòng tất định

Quy tắc cardinality cho MVP:

- Metrics chỉ dùng nhãn (labels) cardinality thấp theo `stage`, `domain_profile`, `render_mode`, `quality_mode`.
- `document_id`, `snapshot_id`, `block_id`, `job_id` phải đi qua logs/traces, không đưa vào metric labels để tránh nổ cardinality.

Metric checklist reference:

- `stage_latency_ms{stage}`
- `fallback_applied_rate`
- `solid_patch_block_ratio`
- `cache_hit_rate{artifact_type}`
- `anchor_validator_fail_rate`
- `threshold_boundary_rate`
- `budget_pressure_rate`
- `worker_peak_rss_mb`
- `artifact_bytes_inflight`
- `cache_eviction_count`
- `oom_near_miss_count`
- `idempotency_conflict_rate`
- `job_reclaim_count`

Nguồn metric canonical: [Four_Stage_Pipeline_V2.md](../05_AI_Engines/Four_Stage_Pipeline_V2.md) và [Quality_Assurance.md](../08_Testing_QA/Quality_Assurance.md).

Mục tiêu: debug nhanh và không mơ hồ nguyên nhân fail.

---

## 5. Security and Compliance Guardrails

1. Content policy gate trong parse phase (`ERROR_CONTENT_POLICY_VIOLATION`).
2. Snapshot archived là immutable trong audit chain.
3. Không log full provider raw payload ở plain logs.
4. Webhook callbacks bắt buộc verify HMAC signature + timestamp window chống replay.
5. Idempotency scope cần ràng buộc tối thiểu theo `workspace + endpoint + actor + request_hash`.
6. Resource pressure signals (`memory_pressure`, `budget_pressure`) là telemetry nội bộ trong MVP, không mở error code public mới.

---

## 6. MVP Release Governance

1. Ngưỡng release chung cho MVP Fit Scorecard: `min >= 3.5/5`, `avg >= 4.2/5`.
2. Nguồn chuẩn duy nhất cho stage budgets là [Four_Stage_Pipeline_V2.md](../05_AI_Engines/Four_Stage_Pipeline_V2.md).
3. Nếu docs drift (state/error/warning/KPI) giữa các file canonical, release tự động No-Go.
4. No-Go nếu race/lease/idempotency suite hoặc memory pressure/OOM safety suite không đạt.

---

## 7. Why This Hardening Is Still MVP-Aligned

1. Các cơ chế như validator gate, idempotency scope, lease fencing, và memory safety baseline là lớp **minimum viable reliability** để bảo vệ release, không phải mở rộng feature scope.
2. MVP cam kết tính tất định theo ngữ nghĩa nghiệp vụ, không dùng pixel-perfect output làm điều kiện bắt buộc.
3. Scope hỗ trợ vẫn khóa ở `UI` và `MANGA`; các năng lực nặng được để Post-MVP theo [MVP_Hardening_Decisions.md](MVP_Hardening_Decisions.md).
4. Mọi thay đổi kiến trúc phải tôn trọng nguyên tắc Keep/Simplify/Defer đã chuẩn hóa trong decision record.

---

## 8. Cross-Document Ownership Mapping

1. Lifecycle, retry semantics, lease/reclaim: [Data_Flow_and_States.md](Data_Flow_and_States.md).
2. Stage policy, budgets, cache/invalidation, deterministic manifest: [Four_Stage_Pipeline_V2.md](../05_AI_Engines/Four_Stage_Pipeline_V2.md).
3. Public enums/warnings/errors: [Enums_and_Error_Registry.md](../04_API_Contracts/Enums_and_Error_Registry.md).
4. Public API behavior and payload contracts: [openapi.md](../04_API_Contracts/openapi.md), [Schemas.md](../04_API_Contracts/Schemas.md).
5. QA gates and release blockers: [Quality_Assurance.md](../08_Testing_QA/Quality_Assurance.md).
