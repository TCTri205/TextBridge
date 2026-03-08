# MVP Scope and Roadmap V2.1

---

## Purpose

**Mục đích**: Khóa phạm vi MVP V2.1 theo hướng tối ưu thực dụng: chất lượng đủ dùng, latency thấp trên CPU, và ít phức tạp để ship nhanh.

## Scope

**Phạm vi**: Hai domain MVP (`UI`, `MANGA`), toàn bộ `/v2/` public contracts, snapshot workflow, và policy/validator gates.

## Technical Decisions

**Quyết định kỹ thuật**:

- Keep architecture 4-stage + policy layer mỏng.
- Ưu tiên incremental recompute và cache block-level.
- Tính năng nặng để sang post-MVP.

## Open Questions

**Câu hỏi mở**: Các câu hỏi còn mở liên quan scope MVP, deferred list, hoặc ngưỡng release được theo dõi tại [../09_Execution_Governance/Open_Questions_and_Decision_Log.md](../09_Execution_Governance/Open_Questions_and_Decision_Log.md).

## Dependencies

**Phụ thuộc**:

- [PRD.md](PRD.md)
- [MVP_Hardening_Decisions.md](../02_Architecture/MVP_Hardening_Decisions.md)
- [Four_Stage_Pipeline_V2.md](../05_AI_Engines/Four_Stage_Pipeline_V2.md)
- [Quality_Assurance.md](../08_Testing_QA/Quality_Assurance.md)


---

## 1. MVP Scope Lock

### A. Core AI Capabilities

- Polygon-first extraction.
- Layout grouping + canonical markdown generation.
- CPU inpaint/render với fallback policy.

### B. User Workflow

- Markdown editor <-> polygon canvas sync.
- Snapshot history + lock/archive states.
- Warning visibility theo block/snapshot/job.

### C. API and Reliability

- `POST /v2/documents/parse`
- `GET/PATCH /v2/documents/{documentId}/layout`
- `GET /v2/documents/{documentId}/blocks`
- `POST /v2/render`, `GET /v2/jobs/{jobId}`
- Render idempotency hardening theo scope chuẩn (`workspace + endpoint + actor + request_hash`).
- Lease/heartbeat/reaper safety với stale-writer protection.
- Worker memory safety guardrails cho profile CPU 8GB (concurrency/prefetch/thread caps/degrade path).

---

## 2. Success Metrics

1. Mapping success 100% cho valid anchors.
2. E2E p95 < 15s/page trên CPU 8GB.
3. Overflow unresolved < 5%.
4. Human acceptance > 85%.
5. MVP Fit Scorecard: min >= `3.5/5`, avg >= `4.2/5`.

---

## 3. Keep / Simplify / Defer Matrix

| Nhóm | Quyết định | Trạng thái |
| :--- | :--- | :--- |
| Keep | Mapping integrity gate + canonical anchors | Mandatory for MVP |
| Keep | Snapshot lifecycle (`DRAFT -> LOCKED -> ARCHIVED`) | Mandatory for MVP |
| Keep | Idempotency scope + single-active-render-job/document (`PENDING|RUNNING`) + lease fencing | Mandatory for MVP |
| Keep | Memory safety baseline CPU 8GB | Mandatory for MVP |
| Simplify | Determinism theo ngữ nghĩa nghiệp vụ (không pixel-perfect) | Simplified for MVP |
| Simplify | Multilingual/render support ở mức bounded envelope | Simplified for MVP |
| Simplify | Golden-set và failure suite theo quy mô MVP | Simplified for MVP |
| Defer | Deep inpaint default, full RTL/vertical/curved text, full font classifier | Deferred Post-MVP |

Quy tắc diễn giải chi tiết theo quyết định kiến trúc: [MVP_Hardening_Decisions.md](../02_Architecture/MVP_Hardening_Decisions.md).

---

## 4. Phased Roadmap

| Phase | Goal | Deliverable |
| :--- | :--- | :--- |
| P1 Core | Ship MVP baseline | 4-stage + validator + canonical contracts |
| P2 Stability | Reduce production risk post-MVP baseline | cache tuning, operability hardening khong release-critical, va optimization theo telemetry |
| P3 Quality+ | Increase visual realism | optional style fidelity upgrades post-MVP |

**Bổ sung khóa phạm vi phát hành an toàn (release-safety scope lock)**:

- Các hạng mục sau được xem là bắt buộc cho MVP phát hành, không hoãn sang P2:
  1. Snapshot state invariants ở DB.
  2. Render idempotency + duplicate submit handling.
  3. Lease reclaim fencing để chặn stale completion.
  4. Worker memory pressure/OOM safety trên baseline 8GB.
  5. Deterministic cache invalidation cho block + neighborhood.

Ghi chú phạm vi:

- Các hạng mục `Mandatory for MVP` không được dời sang P2.
- Các hạng mục `Simplified for MVP` được phép giữ ở mức tối thiểu miễn không phá vỡ contracts/release gates.
- Các hạng mục `Deferred Post-MVP` không được đưa vào critical path phát hành MVP.

---

## 5. Explicitly Deferred

- Font classifier auto.
- Deep model inpaint as default.
- Complex reading-order graph for all mixed layouts.

---

## 6. Go / No-Go Rules

1. No-Go nếu validator gate có false negative cho broken anchors.
2. No-Go nếu warning/error semantics còn drift.
3. No-Go nếu không đạt p95 latency baseline.
4. No-Go nếu docs canonical có xung đột với nhau (KPI/SLO/state/error/warning).
5. No-Go nếu release workload thiếu deterministic manifest.
6. No-Go nếu race/lease/idempotency suite thất bại.
7. No-Go nếu memory pressure/OOM safety suite thất bại trên baseline CPU 8GB.
