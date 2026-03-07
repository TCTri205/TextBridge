# Developer Onboarding and System Quickstart V2.1

---

## Purpose

**Mục đích**: Giúp kỹ sư mới nắm toàn cảnh hệ thống TextBridge V2.1 trong 15-20 phút, hiểu các nguyên tắc bất biến của MVP và biết thứ tự tài liệu cần đọc sâu tiếp theo.

## Scope

**Phạm vi**: Tổng quan sản phẩm, kiến trúc, luồng E2E, lifecycle/state machine, contracts, vận hành MVP, và lộ trình đọc theo vai trò.

## Technical Decisions

**Quyết định kỹ thuật**:

- Onboarding doc chỉ tóm tắt và trỏ về tài liệu canonical để tránh drift.
- MVP theo hướng CPU-first (baseline 8GB) và snapshot-centric.
- Determinism ở mức semantic determinism (không phải pixel-perfect across runtimes).
- Public contracts không lộ provider-shaped schemas.

## Open Questions

**Câu hỏi mở**: Các câu hỏi vận hành hoặc quyết định ảnh hưởng onboarding/release cần được theo dõi tại [../09_Execution_Governance/Open_Questions_and_Decision_Log.md](../09_Execution_Governance/Open_Questions_and_Decision_Log.md).

## Dependencies

**Phụ thuộc**:

- [PRD.md](../01_Product_Requirements/PRD.md)
- [System_Overview.md](../02_Architecture/System_Overview.md)
- [Data_Flow_and_States.md](../02_Architecture/Data_Flow_and_States.md)
- [openapi.md](../04_API_Contracts/openapi.md)
- [Schemas.md](../04_API_Contracts/Schemas.md)
- [Enums_and_Error_Registry.md](../04_API_Contracts/Enums_and_Error_Registry.md)
- [Four_Stage_Pipeline_V2.md](../05_AI_Engines/Four_Stage_Pipeline_V2.md)
- [Database_Schema.md](../03_Database_Design/Database_Schema.md)
- [Quality_Assurance.md](../08_Testing_QA/Quality_Assurance.md)
- [Deployment.md](../07_Infrastructure_DevOps/Deployment.md)


---

## 1. TextBridge là gì trong MVP?

1. TextBridge V2.1 là nền tảng **Structured Visual Text Replacement**: trích xuất bố cục + text, cho phép edit có cấu trúc, sau đó render lại output.
2. Product promise của MVP tập trung vào `UI` và `MANGA` với ưu tiên **mapping integrity** trước visual fidelity tuyệt đối.
3. MVP được thiết kế CPU-first (baseline 8GB), không mở rộng sang enterprise-hardening đầy đủ ngoài phạm vi release hiện tại.
4. Các trường hợp ngoài operating envelope (vd full RTL, curved/perspective phức tạp) được phép degrade có kiểm soát qua warning/error semantics.

Nguồn chuẩn: [PRD.md](../01_Product_Requirements/PRD.md), [MVP_Scope_and_Roadmap.md](../01_Product_Requirements/MVP_Scope_and_Roadmap.md), [Use_Cases_and_Guardrails.md](../01_Product_Requirements/Use_Cases_and_Guardrails.md).

---

## 2. Kiến trúc tổng quan 1 trang

### 2.1 Các khối chính

1. **API tier**: ingestion/layout/render endpoints, enforce contracts và lifecycle.
2. **Worker tier**: extraction, adapter normalization, inpaint/render workers.
3. **Policy + Validation gate**: validator bắt buộc trước render (anchor mapping, overflow risk, policy decision).
4. **Data plane**: PostgreSQL (metadata canonical), object storage (artifacts), queue broker (async orchestration), Redis (idempotency + short-lived cache).

### 2.2 Nguyên tắc kiến trúc cần nhớ

1. Snapshot archived là immutable để đảm bảo audit chain.
2. Public API boundary phải dùng canonical schema, không expose provider payload shape.
3. Async lifecycle và error taxonomy phải đồng bộ với registry canonical.
4. Hệ thống ưu tiên reliability tối thiểu cho MVP: idempotency scope, lease ownership, stale completion guard.

Nguồn chuẩn: [System_Overview.md](../02_Architecture/System_Overview.md), [MVP_Hardening_Decisions.md](../02_Architecture/MVP_Hardening_Decisions.md).

---

## 3. Luồng E2E nhanh

1. Upload file -> document `UPLOADED`.
2. Parse + adapter normalization -> document `PARSING`.
3. Tạo snapshot đầu tiên -> document `LAYOUT_READY`, snapshot `DRAFT`.
4. User edit markdown anchor-based (`[Text]{#block_id}`) -> tạo revision/snapshot mới.
5. Trigger render -> snapshot `LOCKED`, job `PENDING -> RUNNING`.
6. Render thành công -> job `COMPLETED`, snapshot `ARCHIVED`, document `COMPLETED`.
7. Render thất bại -> job `FAILED` + error semantics theo contracts.

Nguồn chuẩn: [Data_Flow_and_States.md](../02_Architecture/Data_Flow_and_States.md), [openapi.md](../04_API_Contracts/openapi.md), [Schemas.md](../04_API_Contracts/Schemas.md).

---

## 4. Lifecycle và state machine cần thuộc lòng

1. **Document states**: `UPLOADED`, `PARSING`, `LAYOUT_READY`, `HAS_ACTIVE_RENDER_JOB`, `COMPLETED`, `FAILED`.
2. **Snapshot states**: `DRAFT`, `LOCKED`, `ARCHIVED`.
3. **Render job states**: `PENDING`, `RUNNING`, `COMPLETED`, `FAILED`.
4. Không tạo enum công khai lệch chuẩn (`PROCESSING`, `NORMALIZING`) trong API/contracts.

Nguồn chuẩn: [Enums_and_Error_Registry.md](../04_API_Contracts/Enums_and_Error_Registry.md), [Data_Flow_and_States.md](../02_Architecture/Data_Flow_and_States.md).

---

## 5. Contracts và ranh giới bất biến

1. Contract markdown anchor canonical: `[Text]{#block_id}`.
2. Error/warning/state public phải dùng đúng tên trong registry canonical.
3. Provider variability chỉ xử lý trong adapter layer nội bộ.
4. Public payload shape phải đồng bộ giữa `openapi.md` và `Schemas.md`.

Nguồn chuẩn: [Enums_and_Error_Registry.md](../04_API_Contracts/Enums_and_Error_Registry.md), [openapi.md](../04_API_Contracts/openapi.md), [Schemas.md](../04_API_Contracts/Schemas.md).

---

## 6. Vận hành MVP cần biết ngay

1. **Idempotency**: scope bắt buộc `workspace + endpoint + actor + request_hash`; conflict phải ra `ERROR_IDEMPOTENCY_CONFLICT`.
2. **Lease ownership**: worker claim job bằng `worker_lease_token` + `claim_version`; stale completion phải bị chặn.
3. **Retry semantics**: chia nhỏ theo nhóm lỗi, giới hạn attempt, backoff + jitter có kiểm soát.
4. **Observability**: log/traces bắt buộc `document_id`, `snapshot_id`, `block_id`, `job_id`; metric labels giữ cardinality thấp.
5. **Release guardrails**: scorecard `min >= 3.5/5`, `avg >= 4.2/5`; No-Go nếu drift docs contracts hoặc fail deterministic/lease/idempotency/OOM suites.

Nguồn chuẩn: [Data_Flow_and_States.md](../02_Architecture/Data_Flow_and_States.md), [Four_Stage_Pipeline_V2.md](../05_AI_Engines/Four_Stage_Pipeline_V2.md), [Quality_Assurance.md](../08_Testing_QA/Quality_Assurance.md), [Deployment.md](../07_Infrastructure_DevOps/Deployment.md).

---

## 7. Đọc tiếp theo theo vai trò

1. **Backend/API engineer**:
   - [openapi.md](../04_API_Contracts/openapi.md)
   - [Schemas.md](../04_API_Contracts/Schemas.md)
   - [Data_Flow_and_States.md](../02_Architecture/Data_Flow_and_States.md)

2. **AI/Processing engineer**:
   - [Four_Stage_Pipeline_V2.md](../05_AI_Engines/Four_Stage_Pipeline_V2.md)
   - [Pipelines.md](../05_AI_Engines/Pipelines.md)
   - [MVP_Hardening_Decisions.md](../02_Architecture/MVP_Hardening_Decisions.md)

3. **Frontend engineer**:
   - [Component_Architecture.md](../06_Frontend_Design/Component_Architecture.md)
   - [Use_Cases_and_Guardrails.md](../01_Product_Requirements/Use_Cases_and_Guardrails.md)
   - [Schemas.md](../04_API_Contracts/Schemas.md)

4. **QA/Release owner**:
   - [Quality_Assurance.md](../08_Testing_QA/Quality_Assurance.md)
   - [Evaluation_Datasets.md](../08_Testing_QA/Evaluation_Datasets.md)
   - [MVP_Scope_and_Roadmap.md](../01_Product_Requirements/MVP_Scope_and_Roadmap.md)

5. **DevOps/SRE**:
   - [Deployment.md](../07_Infrastructure_DevOps/Deployment.md)
   - [Stack_Risk_Register_MVP.md](../07_Infrastructure_DevOps/Stack_Risk_Register_MVP.md)
   - [Monorepo_Dependency_Matrix.md](../07_Infrastructure_DevOps/Monorepo_Dependency_Matrix.md)

---

## 8. Checklist ngày đầu cho dev mới

1. Đọc file này trước để nắm map hệ thống tổng quan.
2. Đọc bộ ba canonical cho role của bạn (mục 7).
3. Xác nhận các enum/state/error đang dùng đúng registry canonical.
4. Khi sửa docs liên quan contracts/lifecycle, chạy:

```bash
python scripts/check_docs_consistency.py
```

5. Nếu thấy drift giữa docs, sửa tại nguồn canonical trước khi cập nhật các file tóm tắt.

---

## 8.1 Checklist tuần đầu theo vai trò

1. **Backend/API engineer**:
   - Ngày 1-2: đọc `openapi.md`, `Schemas.md`, `Enums_and_Error_Registry.md`, map endpoint -> state transition.
   - Ngày 3-4: trace 1 luồng idempotency + 1 luồng retry từ request đến `job_id` terminal.
   - Ngày 5: tự review 3 tình huống lỗi chuẩn (`ERROR_MAPPING_FAILED`, `ERROR_IDEMPOTENCY_CONFLICT`, overflow semantics) và đối chiếu contract.

2. **AI/Processing engineer**:
   - Ngày 1-2: đọc Stage 1-4 pipeline, deterministic/fallback policy, cache + invalidation.
   - Ngày 3-4: trace 1 case edit incremental (1 block) và ghi rõ artifact nào bị invalidated.
   - Ngày 5: kiểm lại stage budget và metric kỳ vọng trong QA gates.

3. **Frontend engineer**:
   - Ngày 1-2: đọc component architecture + schema payload cho layout/edit/render job polling.
   - Ngày 3-4: trace UI state cho `DRAFT -> LOCKED -> ARCHIVED` và warning/error presentation.
   - Ngày 5: verify anchor editing contract `[Text]{#block_id}` không lệch parser/API.

4. **QA/Release owner**:
   - Ngày 1-2: đọc QA strategy + evaluation datasets + release guardrails.
   - Ngày 3-4: dựng test checklist cho deterministic, lease/reclaim, idempotency, memory pressure.
   - Ngày 5: chạy dry-run release scorecard với ngưỡng `3.5/5` và `4.2/5`.

5. **DevOps/SRE**:
   - Ngày 1-2: đọc deployment baseline CPU 8GB, queue/worker constraints, observability requirements.
   - Ngày 3-4: kiểm tra log fields bắt buộc và metric cardinality policy.
   - Ngày 5: diễn tập 1 tình huống reclaim job quá lease + xác nhận stale completion bị chặn.

---

## 9. Anti-drift notes cho tác giả docs

1. Không copy nguyên bảng KPI/stage budgets/error lists vào onboarding; chỉ tóm tắt và trích link canonical.
2. Mọi thay đổi về state/enum/warning/error phải ưu tiên cập nhật [Enums_and_Error_Registry.md](../04_API_Contracts/Enums_and_Error_Registry.md).
3. `docs/README.md` là auto-generated index; khi thêm file mới, cần sync index script.
