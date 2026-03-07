# MVP Hardening Decisions V2.1

---

## Purpose

**Mục đích**: Chuẩn hóa các quyết định hardening cho TextBridge V2.1 theo hướng MVP, đảm bảo hệ thống bền vững hơn nhưng không mở rộng scope quá mức cần thiết trước Go-Live.

## Scope

**Phạm vi**: Định nghĩa rõ nhóm hạng mục `Mandatory for MVP`, `Simplified for MVP`, `Deferred Post-MVP`, và cách đồng bộ giữa Product, Architecture, API, QA, và DevOps.

## Technical Decisions

**Quyết định kỹ thuật**:

- Hardening cho MVP phải ưu tiên tính đúng đắn và tính toàn vẹn mapping trước khi nâng cấp visual fidelity.
- Determinism được đánh giá theo ngữ nghĩa nghiệp vụ (mapping/fallback/warning/error/metadata), không dùng pixel-perfect làm blocker MVP.
- Các cơ chế reliability tối thiểu (idempotency scope, single-active-render-job/document, lease fencing, memory safety baseline) là bắt buộc cho release an toàn.
- Các năng lực nặng (deep inpaint default, typography fidelity nâng cao, full RTL/vertical) để sau MVP.

## Open Questions

**Câu hỏi mở**: Các câu hỏi còn mở liên quan hardening threshold, exception, hoặc rollout decision được theo dõi tại [../09_Execution_Governance/Open_Questions_and_Decision_Log.md](../09_Execution_Governance/Open_Questions_and_Decision_Log.md).

## Dependencies

**Phụ thuộc**:

- [PRD.md](../01_Product_Requirements/PRD.md)
- [MVP_Scope_and_Roadmap.md](../01_Product_Requirements/MVP_Scope_and_Roadmap.md)
- [System_Overview.md](System_Overview.md)
- [Data_Flow_and_States.md](Data_Flow_and_States.md)
- [Four_Stage_Pipeline_V2.md](../05_AI_Engines/Four_Stage_Pipeline_V2.md)
- [Schemas.md](../04_API_Contracts/Schemas.md)
- [openapi.md](../04_API_Contracts/openapi.md)
- [Enums_and_Error_Registry.md](../04_API_Contracts/Enums_and_Error_Registry.md)
- [Quality_Assurance.md](../08_Testing_QA/Quality_Assurance.md)
- [Stack_Risk_Register_MVP.md](../07_Infrastructure_DevOps/Stack_Risk_Register_MVP.md)


---

## 1. Why Hardening Still Fits MVP

1. Các hạng mục hardening trong tài liệu này là **minimum viable reliability**, không phải enterprise overbuild.
2. Mục tiêu trực tiếp là bảo vệ lời hứa cốt lõi của TextBridge MVP: mapping integrity, deterministic semantics, CPU p95, và immutable audit.
3. Mỗi hạng mục hardening đều phải trả lời được một trong ba câu hỏi:
   - Bảo vệ tính đúng đắn mapping/validator?
   - Bảo vệ release safety dưới tải thực tế?
   - Giảm drift giữa docs/contracts/implementation?
4. Nếu không đạt một trong ba tiêu chí trên, hạng mục đó phải để sang Post-MVP.

---

## 2. Mandatory for MVP (Bắt buộc trước Go-Live)

| Group | Requirement | Canonical Reference |
| :--- | :--- | :--- |
| Mapping integrity | Anchor validator (missing/duplicate/orphan) bắt buộc trước render | [Four_Stage_Pipeline_V2.md](../05_AI_Engines/Four_Stage_Pipeline_V2.md), [Data_Flow_and_States.md](Data_Flow_and_States.md) |
| Deterministic identity | `block_id` phải ổn định trong cùng input + config, không được phụ thuộc thứ tự runtime ngẫu nhiên | [Schemas.md](../04_API_Contracts/Schemas.md), [Four_Stage_Pipeline_V2.md](../05_AI_Engines/Four_Stage_Pipeline_V2.md) |
| Concurrency safety | Tối đa một active render job (`PENDING` hoặc `RUNNING`) mỗi document | [Data_Flow_and_States.md](Data_Flow_and_States.md), [openapi.md](../04_API_Contracts/openapi.md) |
| Ownership safety | Lease fencing với `worker_lease_token` + `claim_version`, chặn stale completion | [Data_Flow_and_States.md](Data_Flow_and_States.md), [openapi.md](../04_API_Contracts/openapi.md) |
| Idempotency | Scope bắt buộc: `workspace + endpoint + actor + request_hash`; conflict trả `ERROR_IDEMPOTENCY_CONFLICT` | [openapi.md](../04_API_Contracts/openapi.md), [Enums_and_Error_Registry.md](../04_API_Contracts/Enums_and_Error_Registry.md) |
| Deterministic manifest | Mọi run release bắt buộc có `deterministic_manifest` đầy đủ | [Four_Stage_Pipeline_V2.md](../05_AI_Engines/Four_Stage_Pipeline_V2.md), [Quality_Assurance.md](../08_Testing_QA/Quality_Assurance.md) |
| Memory safety baseline | Profile CPU 8GB: `worker_concurrency=1`, `queue_prefetch=1`, deterministic degrade, OOM-safe retry | [Four_Stage_Pipeline_V2.md](../05_AI_Engines/Four_Stage_Pipeline_V2.md), [Quality_Assurance.md](../08_Testing_QA/Quality_Assurance.md) |
| Observability minimum | Stage latency + fallback/cache/idempotency/memory telemetry tối thiểu | [System_Overview.md](System_Overview.md), [Four_Stage_Pipeline_V2.md](../05_AI_Engines/Four_Stage_Pipeline_V2.md) |
| Regression baseline | Golden-set MVP quy mô nhỏ cho UI + MANGA và deterministic semantic checks | [Quality_Assurance.md](../08_Testing_QA/Quality_Assurance.md), [Evaluation_Datasets.md](../08_Testing_QA/Evaluation_Datasets.md) |

---

## 3. Simplified for MVP (Làm bản rút gọn)

1. Determinism đánh giá theo semantic parity, không block release bởi sai khác pixel nhỏ giữa runtime.
2. Domain scope khóa ở `UI` và `MANGA`; không mở rộng domain mới trong MVP.
3. Text support cho MVP ưu tiên Latin, tiếng Việt có dấu, CJK ngang cơ bản; các trường hợp full RTL/vertical để cho Post-MVP.
4. Failure testing cho MVP tập trung 4 nhóm bắt buộc: worker crash mid-run, duplicate submit, lease reclaim race, storage/network timeout.
5. Inpaint tiếp tục ưu tiên CV cổ điển + fallback chain tất định thay vì deep inpaint default.

---

## 4. Explicitly Deferred Post-MVP

1. Deep inpainting làm chế độ mặc định cho mọi trường hợp.
2. Font family auto-classifier và style reconstruction đầy đủ (stroke/shadow fidelity cao).
3. Full RTL/vertical/curved text warping ở cấp độ production-wide.
4. Enterprise compliance nâng cao (các profile đặc thù ngoài baseline MVP) nếu chưa có nhu cầu release trước mắt.

---

## 5. Cross-Document Ownership (Nguồn chuẩn theo chủ đề)

1. State lifecycle, retry, lease reclaim: [Data_Flow_and_States.md](Data_Flow_and_States.md).
2. Stage budgets, deterministic policy Stage 2/3, cache/invalidation: [Four_Stage_Pipeline_V2.md](../05_AI_Engines/Four_Stage_Pipeline_V2.md).
3. Public status/warning/error taxonomy: [Enums_and_Error_Registry.md](../04_API_Contracts/Enums_and_Error_Registry.md).
4. Public contract behavior: [openapi.md](../04_API_Contracts/openapi.md) và [Schemas.md](../04_API_Contracts/Schemas.md).
5. Release gates và must-have suites: [Quality_Assurance.md](../08_Testing_QA/Quality_Assurance.md).
6. Production risk posture: [Stack_Risk_Register_MVP.md](../07_Infrastructure_DevOps/Stack_Risk_Register_MVP.md).

---

## 6. Release Interpretation Rules (Quy tắc diễn giải cho Go/No-Go)

1. Các hạng mục trong mục 2 là bắt buộc; thiếu bất kỳ hạng mục nào -> No-Go.
2. Các hạng mục trong mục 3 được phép triển khai mức tối thiểu trong MVP, nhưng không được vi phạm contracts và release gates canonical.
3. Các hạng mục mục 4 không được đưa vào critical path trước Go-Live MVP.
4. Nếu xuất hiện xung đột giữa tài liệu, ưu tiên theo thứ tự: Registry/API Contracts -> Data Flow/State -> Pipeline -> QA -> Product summary docs.
