# TextBridge MVP Implementation Plan (Scrum + Release-Gated)

---

## Purpose

**Muc dich**: Chuyen roadmap MVP V2.1 thanh implementation plan van hanh theo Scrum (sprint-based delivery), dong thoi giu nguyen release-gate discipline de Go/No-Go nhat quan va an toan.

## Scope

**Pham vi**: MVP V2.1 cho 2 domain `UI` va `MANGA`, boundary cong khai `/v2/`, workflow parse-edit-render theo snapshot lifecycle, reliability hardening toi thieu, benchmark tren profile CPU 8GB.

## Technical Decisions

**Quyet dinh ky thuat**:

1. Contract-first: chi expose qua `/v2/`, provider payload la internal-only.
2. Mapping-integrity-first: validator gate mandatory truoc render.
3. Snapshot lifecycle bat bien: `DRAFT -> LOCKED -> ARCHIVED`.
4. Reliability MVP mandatory: idempotency scope chuan, single-active-render-job, lease fencing, stale-write guard, OOM safety.
5. Determinism theo business semantics, khong lay pixel-perfect lam release blocker.
6. Scrum-first delivery: don vi commit sprint la `Story`, khong phai phase task.

## Open Questions

**Cau hoi mo**: Theo doi tap trung tai [Open_Questions_and_Decision_Log.md](09_Execution_Governance/Open_Questions_and_Decision_Log.md).

## Dependencies

**Phu thuoc**:

- Product: [PRD.md](01_Product_Requirements/PRD.md), [MVP_Scope_and_Roadmap.md](01_Product_Requirements/MVP_Scope_and_Roadmap.md), [Use_Cases_and_Guardrails.md](01_Product_Requirements/Use_Cases_and_Guardrails.md)
- Architecture: [System_Overview.md](02_Architecture/System_Overview.md), [Data_Flow_and_States.md](02_Architecture/Data_Flow_and_States.md), [MVP_Hardening_Decisions.md](02_Architecture/MVP_Hardening_Decisions.md)
- Contracts: [openapi.md](04_API_Contracts/openapi.md), [openapi.v2.1.full.yaml](04_API_Contracts/openapi.v2.1.full.yaml), [Schemas.md](04_API_Contracts/Schemas.md), [Enums_and_Error_Registry.md](04_API_Contracts/Enums_and_Error_Registry.md), [jsonschema/README.md](04_API_Contracts/jsonschema/README.md)
- AI pipeline: [Four_Stage_Pipeline_V2.md](05_AI_Engines/Four_Stage_Pipeline_V2.md), [Pipelines.md](05_AI_Engines/Pipelines.md)
- Data/Infra/QA: [Database_Schema.md](03_Database_Design/Database_Schema.md), [Database_Physical_Schema_V21.md](03_Database_Design/Database_Physical_Schema_V21.md), [Frontend_Interface_Contracts_V21.md](06_Frontend_Design/Frontend_Interface_Contracts_V21.md), [Deployment.md](07_Infrastructure_DevOps/Deployment.md), [Monorepo_Dependency_Matrix.md](07_Infrastructure_DevOps/Monorepo_Dependency_Matrix.md), [Stack_Risk_Register_MVP.md](07_Infrastructure_DevOps/Stack_Risk_Register_MVP.md), [Quality_Assurance.md](08_Testing_QA/Quality_Assurance.md), [Evaluation_Datasets.md](08_Testing_QA/Evaluation_Datasets.md), [JSON_Schema_Test_Recipe_V21.md](08_Testing_QA/JSON_Schema_Test_Recipe_V21.md)
- Governance: [Gate_Definitions_and_PassFail_Policy.md](09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md), [MVP_Readiness_Assessment.md](09_Execution_Governance/MVP_Readiness_Assessment.md), [Contract_Consistency_Checklist_V21.md](09_Execution_Governance/Contract_Consistency_Checklist_V21.md)

## Supporting Governance Docs

- [MVP_Readiness_Assessment.md](09_Execution_Governance/MVP_Readiness_Assessment.md)
- [Gate_Definitions_and_PassFail_Policy.md](09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md)
- [Performance_and_Capacity_Baseline_8GB.md](09_Execution_Governance/Performance_and_Capacity_Baseline_8GB.md)
- [Launch_Rollback_and_Abort_Criteria.md](09_Execution_Governance/Launch_Rollback_and_Abort_Criteria.md)
- [Open_Questions_and_Decision_Log.md](09_Execution_Governance/Open_Questions_and_Decision_Log.md)
- [RC_Evidence_Pack_Template.md](09_Execution_Governance/RC_Evidence_Pack_Template.md)
- [Contract_Consistency_Checklist_V21.md](09_Execution_Governance/Contract_Consistency_Checklist_V21.md)
- [JSON_Schema_Test_Recipe_V21.md](08_Testing_QA/JSON_Schema_Test_Recipe_V21.md)

### Decision baseline lock (2026-03-03)

- D-002: Throughput `>= 4.0 pages/min` tren profile 8GB.
- D-003: Queue max depth `<= 40`, drain ve `<= 10` trong `10` phut sau burst.
- D-004: Webhook anti-replay window `5` phut, chap nhan clock skew `+-90s`.
- D-005: RC non-blocker exception approval = Product Owner + QA Lead + Engineering Lead (+ Security Lead neu lien quan security).
- D-006: Benchmark noise policy: p95 variance `<= 7%` (stable), `>7%..<=12%` (Pass with note), `>12%` (invalid run).
- D-007: Hold timebox toi da truoc rollback = `30` phut.
- D-008: Early warning 48h stabilization: `sev1+sev2 >= 3/giờ` hoac `failed_jobs_rate > 2%` trong cua so `15` phut.

---

## 1) Invariants va release-safety principles

1. Public boundary chi la `/v2/`; provider payload la internal-only.
2. Validator gate mandatory truoc render.
3. Snapshot lifecycle bat buoc: `DRAFT -> LOCKED -> ARCHIVED`.
4. Reliability MVP mandatory: idempotency scope, single-active-render-job, lease fencing, stale-write guard, OOM safety.
5. Determinism theo business semantics, khong pixel-perfect.
6. No-Go neu fail bat ky release blocker gate nao.
7. Scrum increment phai tuong thich voi cac invariants tren; sprint khong duoc override release safety.

---

## 2) Scrum operating model

### 2.1 Cadence va ceremonies

- Sprint length: `2 weeks`.
- Sprint Planning: chot Sprint Goal + Story commitment.
- Daily Scrum: cap nhat progress, blockers, dependency risk.
- Backlog Refinement: it nhat `1` lan/tuan.
- Sprint Review: demo increment + gate/evidence delta.
- Sprint Retrospective: action items process va quality.

### 2.2 Sprint Goal va commitment rules

- Moi sprint co `1` Sprint Goal uu tien cao nhat.
- Story duoc commit chi khi dat Definition of Ready.
- Khong commit theo 100% capacity; giu `15-20%` buffer cho fix/blocker.
- Story spillover khong auto carry; phai re-plan va re-estimate.

### 2.3 WIP, blocker, expedite lane

- Solo WIP limit: toi da `1` story `In Progress` va `1` story `Ready-next`.
- Blocker SLA: blocker > `1` ngay lam viec phai escalate.
- Expedite lane chi dung cho incident production/security blocker.

### 2.4 Increment policy

- Moi sprint phai tao increment co the demo tren staging theo critical path.
- Increment co impact release gate phai co evidence link (run id, commit SHA, dataset version, runtime profile).

### 2.5 Delivery focus lanes (solo execution)

- Primary lane (active): story thuoc critical path cao nhat cua sprint hien tai.
- Secondary lane (ready-next): story tiep theo da dat DoR, chi duoc bat dau khi primary lane dat Story DoD.
- Expedite lane: chi cho incident production/security, toi da `20%` sprint capacity.

### 2.6 Team topology and capacity assumptions

- Planning baseline: `1` implementation owner + AI assistants (research, draft, review, verification).
- Moi sprint bat buoc tach stories thanh `must-have` va `stretch`.
- Sprint commitment validity dua tren `solo_velocity` trung binh 3 sprint gan nhat (story dat Story DoD).
- Bootstrap rule cho S0-S2 (khi chua co du 3 sprint history): commit `must-have` theo band `12-16 SP`; `stretch <= 4 SP`.
- Khong duoc tang WIP de bu tien do; uu tien de-scope `stretch` de bao toan quality.

---

## 3) Roles va decision rights

### 3.1 Scrum roles

- Product Owner: quan ly Product Backlog, uu tien value/risk, chap nhan story.
- Scrum Master (hoac Delivery Facilitator): bao ve Scrum process, xu ly impediment.
- Developers (cross-functional): API, AI, FE, DBA, QA, SRE cung ownership increment.

### 3.2 Functional decision authorities

- API Lead: `/v2/` contracts, idempotency semantics, auth/workspace guard.
- AI Lead: Stage 1-4 implementation, deterministic policy, manifest governance.
- Frontend Lead: editor/canvas UX safety, conflict handling, local-8GB guardrails.
- DBA/Data Lead: schema invariants, triggers, lifecycle integrity.
- QA Lead: tier-1 suites, benchmark governance, RC evidence integrity.
- DevOps/SRE Lead: runtime profile, observability, rollout, runbooks.
- Security Lead: webhook security, redaction coverage, key rotation authority.

### 3.3 AI vs Human boundary

- AI direct: chay suites, tong hop report, detect drift, draft evidence.
- Hybrid: incident triage, perf tuning, multi-component safety review.
- Manual mandatory: final scope lock, exception approval, Go/No-Go, production rollback authority, security authority actions.
- Governance rule: artifact do AI tao chi co gia tri `draft` den khi owner ky duyet.

---

## 4) Backlog taxonomy va templates

### 4.1 Taxonomy

- Epic (`E*`): capability cap cao.
- Story (`E*-S*`): don vi commit sprint, co value va acceptance criteria.
- Task (`E*-S*-T*`): implementation detail de hoan tat story.

### 4.2 Definition of Ready (Story)

Story chi duoc dua vao sprint neu co du:

1. Outcome ro rang (user/business/operational).
2. Acceptance criteria testable.
3. Dependencies explicit.
4. Gate ID / Risk ID link (neu co impact release).
5. Estimate (story points) + owner + QA owner.
6. Verification path ro (test command / demo path).
7. Khong con blocker-level open question.

### 4.3 Story template (bat buoc)

- Story ID:
- Story statement:
- Outcome:
- Scope In/Out:
- Acceptance Criteria:
- Dependencies:
- Gate/Risk links:
- Evidence artifacts:
- Estimate (SP):
- Owner / QA Owner:

### 4.3.1 Default owner mapping by Epic

- E0: Product Owner / QA Lead
- E1: DevOps-SRE Lead / QA Lead
- E2: DBA-Data Lead / QA Lead
- E3: API Lead / QA Lead
- E4: AI Lead / QA Lead
- E5: AI Lead / QA Lead
- E6: Frontend Lead / QA Lead
- E7: DevOps-SRE Lead or Security Lead / QA Lead
- E8: QA Lead / Product Owner
- E9: Product Owner / QA Lead

### 4.4 Task checklist (implementation-level)

Moi task implementation can co:

1. Input/Preconditions.
2. Output/Artifacts.
3. Verification command hoac test suite.
4. Owner + backup owner.
5. Dependency relation (`blocked_by`, `unblocks`).
6. Definition of Done o cap task.

### 4.4.1 Story-level document source map (execution efficiency)

- Muc tieu: giam over-read, giam scope creep, va giu traceability khi execute tasks.
- Tham chieu map chuan cho S0-S8: [Task_Document_Source_Map_V21.md](09_Execution_Governance/Task_Document_Source_Map_V21.md).
- Rule: doc `required_reads` truoc draft artifact dau tien; chi dung `optional_reads` khi co blocker.

### 4.4.2 Subtask generation policy (`E*-S*-T*`) va doc-minimum contract

- Moi Story `E*-S*` bat buoc duoc chuyen thanh subtasks `E*-S*-T*` truoc khi move vao `In Progress`.
- Rule chia subtask theo Story SP:
  - `SP 1..3` -> `2` subtasks.
  - `SP 5` -> `3` subtasks.
  - `SP 8` -> `4` subtasks.
  - `SP >= 13` -> khong duoc tao subtask; bat buoc tach Story truoc sprint planning.
- Moi subtask bat buoc co metadata docs de execute khong over-read va khong thieu context:
  - `required_reads` (toi da `5` files, moi file phai co ly do).
  - `optional_reads` (chi dung khi blocker, bat buoc ghi blocker reason).
  - `no_touch`.
  - `required_outputs`.
  - `verification`.
  - `done_evidence`.
  - `blocked_by`, `unblocks`.
- Rule chong thua/thieu:
  - Moi AC/Gate/Evidence o subtask phai map duoc toi thieu `1` file trong `required_reads`.
  - Moi file trong `required_reads` phai map nguoc lai toi thieu `1` AC/Gate/Evidence cua subtask.
- Enforcement:
  - Khong duoc mark subtask `Done` neu thieu bat ky metadata field bat buoc o tren.
  - Coverage va metadata validity duoc kiem tra tu dong bang `python scripts/check_plan_coverage.py`.

---

## 5) Epic catalog (E0..E9)

### E0 - Governance va backlog readiness

- Outcome: scope lock, ownership clarity, sign-off flow ready.
- Gate impact: G-02 readiness, release governance preconditions.
- Legacy mapping: P0-T1..P0-T9.

### E1 - Foundation va CI contracts

- Outcome: monorepo + CI baseline + drift checks active.
- Gate impact: G-01, G-02 baseline.
- Legacy mapping: P1-T1..P1-T10.

### E2 - Data invariants va lifecycle safety

- Outcome: DB enforce single-active job, idempotency semantics, stale-write guard.
- Gate impact: G-03, G-04, G-05.
- Legacy mapping: P2-T1..P2-T14.

### E3 - API `/v2/` orchestration va workspace safety

- Outcome: parse/layout/blocks/render/jobs contracts an toan va auditable.
- Gate impact: G-01, G-04, G-06.
- Legacy mapping: P3-T1..P3-T15.
- Luu y: anti-replay semantics contract o E3; runtime anti-replay enforcement o E7.

### E4 - Worker Stage 1-2 deterministic mapping

- Outcome: mapping + anchor deterministic, policy gate dung semantics.
- Gate impact: G-07 prep.
- Legacy mapping: P4-T1..P4-T12.

### E5 - Worker Stage 3-4 render/recovery/memory safety

- Outcome: deterministic render + retry/dead-letter + recovery + manifest completeness.
- Gate impact: G-07, G-10 prep.
- Legacy mapping: P5-T1..P5-T12.

### E6 - Frontend editor/canvas snapshot-safe UX

- Outcome: no silent overwrite, conflict-safe editing, resilient UX on local-8GB.
- Gate impact: G-06.
- Legacy mapping: P6-T1..P6-T17.

### E7 - Reliability/security/observability hardening

- Outcome: lease fencing, retry profile, runtime anti-replay verification, redaction, drills.
- Gate impact: G-11, G-12 + release readiness.
- Legacy mapping: P7-T1..P7-T14.

### E8 - QA full matrix, benchmark, evidence, rehearsal

- Outcome: tier-1 pass, benchmark/capacity pass, RC pack complete, rehearsal complete.
- Gate impact: G-07..G-12 execution validation.
- Legacy mapping: P8-T1..P8-T11.

### E9 - Go/No-Go, launch, stabilization

- Outcome: controlled ramp, monitored launch, stabilization ownership clear.
- Gate impact: launch authority and post-launch safety.
- Legacy mapping: P9-T1..P9-T10.

---

## 5.1) Story backlog by Epic (execution-ready)

Luu y: Day la backlog toi thieu cho MVP. Moi story phai duoc refine theo template o section 4.3 truoc khi vao sprint.

### E0 stories - Governance va backlog readiness

- E0-S1: Scope lock + non-goal lock cho MVP (`UI`, `MANGA`, deferred list, release thresholds).
  - AC: Scope ambiguity = 0; deferred list signed; non-goals khong nam trong sprint commitment.
  - Gate/Risk: Governance precondition.
  - Evidence: Scope baseline sign-off.
  - Owner / QA Owner / SP: Product Owner / QA Lead / 3.
- E0-S2: Open question closure plan (owner + due date + impact).
  - AC: Khong con blocker-level question o trang thai `TBD`.
  - Gate/Risk: Release legality.
  - Evidence: Decision log cap nhat.
  - Owner / QA Owner / SP: Product Owner / QA Lead / 2.
- E0-S3: Sign-off + exception + escalation workflow publish.
  - AC: Exception SLA <= 7 ngay; approval matrix dung policy.
  - Gate/Risk: RC exception governance.
  - Evidence: Templates duoc publish.
  - Owner / QA Owner / SP: Product Owner / QA Lead / 3.
- E0-S4: Docs consistency gate trong PR workflow.
  - AC: Drift report auto-run tren PR; fail neu drift > 0; contract-impact PR bat buoc check consistency giua `openapi.v2.1.full.yaml`, `jsonschema/*`, va `Frontend_Interface_Contracts_V21.md`.
  - Gate/Risk: G-02.
  - Evidence: CI docs consistency report.
  - Owner / QA Owner / SP: Product Owner / QA Lead / 3.

### E1 stories - Foundation va CI contracts

- E1-S1: Monorepo + runtime/dependency baseline.
  - AC: Workspace local setup 1 lenh thanh cong tren profile 8GB.
  - Gate/Risk: Foundation readiness.
  - Evidence: Bootstrap script + setup log.
  - Owner / QA Owner / SP: DevOps-SRE Lead / QA Lead / 5.
- E1-S2: OpenAPI full + JSON schema bundle drift check (codegen optional follow-up).
  - AC: Diff count = 0 tren public endpoints o CI per PR; contract-impact PR co schema validation evidence theo recipe.
  - Gate/Risk: G-01.
  - Evidence: Contract drift report.
  - Owner / QA Owner / SP: API Lead / QA Lead / 5.
- E1-S3: CI gate bundle (lint/typecheck/test/contract/docs).
  - AC: Tat ca required checks mandatory truoc merge.
  - Gate/Risk: G-01/G-02 precondition.
  - Evidence: Branch protection config.
  - Owner / QA Owner / SP: DevOps-SRE Lead / QA Lead / 5.
- E1-S4: Security baseline checks (secret scan, SCA/license).
  - AC: Khong con critical finding mo.
  - Gate/Risk: Security baseline.
  - Evidence: Security scan report.
  - Owner / QA Owner / SP: Security Lead / QA Lead / 3.
- E1-S5: Release metadata convention (`build_id`, `commit_sha`, `runtime_profile`).
  - AC: Moi artifact gate report co du metadata.
  - Gate/Risk: Traceability.
  - Evidence: Artifact metadata samples.
  - Owner / QA Owner / SP: DevOps-SRE Lead / QA Lead / 2.

### E2 stories - Data invariants va lifecycle safety

- E2-S1: Schema core + lifecycle constraints + immutable snapshot trigger.
  - AC: `ARCHIVED` read-only; transition invalid bi reject.
  - Gate/Risk: G-03.
  - Evidence: DB invariant suite.
  - Owner / QA Owner / SP: DBA-Data Lead / QA Lead / 8.
- E2-S2: Single-active render job per document.
  - AC: Duplicate active job count = 0 tren contention suite.
  - Gate/Risk: G-05.
  - Evidence: Concurrency report.
  - Owner / QA Owner / SP: DBA-Data Lead / QA Lead / 5.
- E2-S3: Idempotency storage semantics.
  - AC: Same scope/hash replay cung `job_id`; same key diff hash => `ERROR_IDEMPOTENCY_CONFLICT`.
  - Gate/Risk: G-04.
  - Evidence: Idempotency suite report.
  - Owner / QA Owner / SP: DBA-Data Lead / QA Lead / 5.
- E2-S4: Stale-write guard cho `baseSnapshotId`.
  - AC: Patch stale bi reject, khong co silent overwrite.
  - Gate/Risk: G-06 prep.
  - Evidence: Snapshot conflict tests.
  - Owner / QA Owner / SP: DBA-Data Lead / QA Lead / 5.
- E2-S5: Lease/reaper fields + stale completion fencing persistence support.
  - AC: Ownership metadata du de enforce reclaim policy.
  - Gate/Risk: Lifecycle correctness.
  - Evidence: Schema migration + DB checks.
  - Owner / QA Owner / SP: DBA-Data Lead / QA Lead / 5.
- E2-S6: Migration rollback/forward protocol cho critical migrations.
  - AC: Drill rollback thanh cong tren staging.
  - Gate/Risk: Release safety.
  - Evidence: Migration rollback playbook.
  - Owner / QA Owner / SP: DBA-Data Lead / QA Lead / 3.
- E2-S7: Retention/purge jobs khong pha invariants.
  - AC: Ap dung retention chuan: audit chain 7 nam; operational artifacts 30-90 ngay; purge khong lam sai audit/lifecycle pointers.
  - Gate/Risk: Data safety.
  - Evidence: Retention policy + verification logs.
  - Owner / QA Owner / SP: DBA-Data Lead / QA Lead / 3.
- E2-S8: Index health/cardinality monitoring + threshold alerts.
  - AC: Co query va nguong canh bao cho RC load.
  - Gate/Risk: Performance operability.
  - Evidence: Monitoring queries + alert config.
  - Owner / QA Owner / SP: DBA-Data Lead / QA Lead / 3.
- E2-S9: Provider traceability persistence (`extraction_ingestions`, `adapter_events`, `payload_hash`) va pointer-only raw payload policy.
  - AC: Moi ingestion co `payload_hash` + pointer metadata; khong log raw payload plain text; co event trail cho normalize failures.
  - Gate/Risk: Forensic traceability.
  - Evidence: Ingestion trace report + redaction spot-check.
  - Owner / QA Owner / SP: DBA-Data Lead / QA Lead / 5.

### E3 stories - API `/v2/` orchestration va workspace safety

- E3-S1: Implement `POST /v2/documents/parse` state flow.
  - AC: State transition parse dung contract; provider payload internal-only.
  - Gate/Risk: G-01.
  - Evidence: API contract tests.
  - Owner / QA Owner / SP: API Lead / QA Lead / 5.
- E3-S2: Implement `GET/PATCH /layout` + validator + conflict payload.
  - AC: `ERROR_SNAPSHOT_CONFLICT` co `expectedSnapshotId`, `providedBaseSnapshotId`, `latestSnapshotId`.
  - Gate/Risk: G-06.
  - Evidence: Snapshot conflict integration tests.
  - Owner / QA Owner / SP: API Lead / QA Lead / 8.
- E3-S3: Implement `GET /blocks` canonical payload + editable boundary.
  - AC: Chi `TEXT` editable; non-text la read-only theo contract.
  - Gate/Risk: Contract consistency.
  - Evidence: Endpoint schema tests.
  - Owner / QA Owner / SP: API Lead / QA Lead / 3.
- E3-S4: Implement `POST /v2/render` idempotency + active-job guard + lock snapshot.
  - AC: Conflict semantics dung `ERROR_RENDER_ALREADY_IN_PROGRESS`; lock `DRAFT -> LOCKED` atomic voi create job; stage 3/4 chi duoc chay qua async job queue, khong xu ly nang trong request thread API.
  - Gate/Risk: G-04/G-05.
  - Evidence: Render lifecycle suite.
  - Owner / QA Owner / SP: API Lead / QA Lead / 8.
- E3-S5: Implement `GET /v2/jobs/{jobId}` safe status model.
  - AC: Public payload khong lo internal lease token/retry traces.
  - Gate/Risk: Contract safety.
  - Evidence: Job status contract tests.
  - Owner / QA Owner / SP: API Lead / QA Lead / 3.
- E3-S6: Authn/authz + workspace isolation cho tat ca `/v2` handlers.
  - AC: Cross-workspace access bi reject.
  - Gate/Risk: Security/access control.
  - Evidence: Isolation tests.
  - Owner / QA Owner / SP: API Lead / QA Lead / 5.
- E3-S7: Webhook callback contract + signing fields.
  - AC: Headers/payload model dung spec.
  - Gate/Risk: Webhook integrity prep.
  - Evidence: Callback contract tests.
  - Owner / QA Owner / SP: API Lead / QA Lead / 3.
- E3-S8: Callback retry policy + dead-letter semantics.
  - AC: Exponential backoff + max attempts + DLQ path stable.
  - Gate/Risk: API resilience.
  - Evidence: Callback retry tests.
  - Owner / QA Owner / SP: API Lead / QA Lead / 3.
- E3-S9: Anti-replay contract semantics (window `5` phut, skew `+-90s`) o API layer.
  - AC: Contract docs/tests khop D-004.
  - Gate/Risk: G-11 prep.
  - Evidence: Contract negative cases.
  - Owner / QA Owner / SP: API Lead / QA Lead / 2.
- E3-S10: Rate-limit/quota guard parse/render.
  - AC: Vuot quota tra canonical error, co auditability.
  - Gate/Risk: Operational guardrail.
  - Evidence: Resilience tests.
  - Owner / QA Owner / SP: API Lead / QA Lead / 3.
- E3-S11: Request limits (`payload_size`, `max_page_count`, `timeout`).
  - AC: Vuot limit -> canonical errors; khong process nguyen tac.
  - Gate/Risk: Safety/perf.
  - Evidence: Limit test suite.
  - Owner / QA Owner / SP: API Lead / QA Lead / 2.
- E3-S12: API audit logging schema (`request_id`, `actor_id`, `workspace_id`, `endpoint`, `result_code`).
  - AC: Moi request release-critical co trace.
  - Gate/Risk: Auditability.
  - Evidence: API audit log samples.
  - Owner / QA Owner / SP: API Lead / QA Lead / 3.
- E3-S13: Compatibility/deprecation headers cho `/v2` evolution.
  - AC: Backward safety policy duoc enforce.
  - Gate/Risk: Contract evolution safety.
  - Evidence: Header integration tests.
  - Owner / QA Owner / SP: API Lead / QA Lead / 2.
- E3-S14: `POST /v2/documents/upload-urls` presigned upload contract.
  - AC: Tra presigned URL/object key/expiry/content-type constraints; upload sai MIME/size hoac cross-workspace access bi reject; audit trace co `workspace_id`, `actor_id`, `object_key`, `expires_at`.
  - Gate/Risk: Upload boundary + workspace safety.
  - Evidence: Upload URL contract tests + negative auth/isolation cases.
  - Owner / QA Owner / SP: API Lead / QA Lead / 5.
- E3-S15: Document listing + snapshot history retrieval APIs.
  - AC: Co route list documents theo workspace va route xem snapshot history/job summary; pagination/filter/status semantics on dinh va khong lo cross-workspace data.
  - Gate/Risk: FE E2E flow completeness + access control.
  - Evidence: List/history contract tests + isolation tests.
  - Owner / QA Owner / SP: API Lead / QA Lead / 5.

### E4 stories - Worker stage 1-2 deterministic mapping

- E4-S1: Provider adapter normalization + canonical validation errors.
  - AC: Invalid payload/grounding/page dimensions map dung error codes; input normalization bat buoc xu ly orientation/format whitelist va deterministic resize-downsample cho input vuot nguong an toan profile 8GB; neu khong the normalize an toan thi fail-fast theo canonical error semantics.
  - Gate/Risk: Adapter fidelity.
  - Evidence: Adapter suite.
  - Owner / QA Owner / SP: AI Lead / QA Lead / 5.
- E4-S2: Deterministic `block_id` strategy.
  - AC: Cung input+config -> cung `block_id` ordering.
  - Gate/Risk: G-07 prep.
  - Evidence: Deterministic tests.
  - Owner / QA Owner / SP: AI Lead / QA Lead / 5.
- E4-S3: Line clustering + paragraph grouping + reading-order by domain.
  - AC: Heuristic dung nguong canonical: UI `abs(centerY delta) <= 0.35*h_med`, MANGA `<= 0.40*h_med`, `vertical_overlap_ratio >= 0.45`; paragraph grouping va reading-order tie-break cuoi cung theo `block_id asc`.
  - Gate/Risk: Mapping quality.
  - Evidence: Domain fixtures report.
  - Owner / QA Owner / SP: AI Lead / QA Lead / 8.
- E4-S4: Manga reading-order confidence gate (`>=0.70`) + deterministic fallback.
  - AC: `readingOrderConfidence >= 0.70` moi duoc dung reading order tu extraction; thap hon nguong hoac tie -> fallback heuristic domain MANGA `(top asc, left desc, block_id asc)`.
  - Gate/Risk: Mapping safety.
  - Evidence: Reading-order gate tests.
  - Owner / QA Owner / SP: AI Lead / QA Lead / 5.
- E4-S5: Canonical anchor generation `[Text]{#block_id}` + text normalization.
  - AC: Khong missing/duplicate/orphan cho valid anchors; text normalization duoc chot ro cho Unicode/encoding/whitespace/line-break va bounded envelope Latin + Vietnamese diacritics + CJK ngang co ban.
  - Gate/Risk: Mapping integrity.
  - Evidence: Anchor validator suite.
  - Owner / QA Owner / SP: AI Lead / QA Lead / 5.
- E4-S6: Validator report deterministic ordering (`block_id asc`).
  - AC: Validator bat buoc evaluate tren tap block `TEXT` da chuan hoa theo `block_id asc`; `missing/duplicate/orphan` report order on dinh giua cac run.
  - Gate/Risk: Determinism semantics.
  - Evidence: Validator ordering tests.
  - Owner / QA Owner / SP: AI Lead / QA Lead / 3.
- E4-S7: Content policy gate for prohibited classes.
  - AC: Violation map dung `ERROR_CONTENT_POLICY_VIOLATION`.
  - Gate/Risk: Policy compliance.
  - Evidence: Policy tests.
  - Owner / QA Owner / SP: AI Lead / QA Lead / 2.
- E4-S8: Fixture governance + provider-version drift alerts.
  - AC: Co versioning/review/update protocol va trend alert.
  - Gate/Risk: Regression control.
  - Evidence: Fixture governance pack.
  - Owner / QA Owner / SP: AI Lead / QA Lead / 3.

### E5 stories - Worker stage 3-4 render/recovery/memory safety

- E5-S1: Adaptive mask dilation + measurement ring + complexity scoring.
  - AC: Dilation/ring policy dung canonical spec: `measurement_ring = dilate(mask, roi_outer_margin) - dilate(mask, d)` voi ROI margin toi thieu, kernel `MORPH_ELLIPSE`, score complexity trong [0,1].
  - Gate/Risk: Render safety.
  - Evidence: Render safety suite.
  - Owner / QA Owner / SP: AI Lead / QA Lead / 5.
- E5-S2: Deterministic fallback chain `TELEA -> NS -> SOLID_PATCH` + seam checks.
  - AC: Dung nguong canonical `0.35/0.65` (vung bien `+-0.02` chon nhanh bao thu), seam check voi `seam_score > 0.22` fail, radius map theo `d` dung policy; fallback chain khong duoc sai thu tu.
  - Gate/Risk: Determinism/render resilience.
  - Evidence: Fallback chain tests.
  - Owner / QA Owner / SP: AI Lead / QA Lead / 5.
- E5-S3: Fit policy + overflow semantics.
  - AC: `WARN_OVERFLOW_UNRESOLVED` va `ERROR_RENDER_OVERFLOW` dung contract.
  - Gate/Risk: G-07 prep.
  - Evidence: Overflow fixtures.
  - Owner / QA Owner / SP: AI Lead / QA Lead / 3.
- E5-S4: Incremental recompute block-level + neighborhood invalidation.
  - AC: Edit nho khong rerun full page.
  - Gate/Risk: Performance safety.
  - Evidence: Incremental recompute tests.
  - Owner / QA Owner / SP: AI Lead / QA Lead / 5.
- E5-S5: Cache key/version/TTL/eviction + workspace quota + isolation guard.
  - AC: Khong cross-workspace cache poisoning; cache TTL toi thieu: preview 24h, export 72h; co workspace artifact byte quota.
  - Gate/Risk: Isolation + determinism.
  - Evidence: Cache isolation tests.
  - Owner / QA Owner / SP: AI Lead / QA Lead / 5.
- E5-S6: Deterministic manifest writer + artifact integrity checks.
  - AC: Manifest day du truong version/fingerprint/checksum/linkage.
  - Gate/Risk: G-07.
  - Evidence: Manifest audit report.
  - Owner / QA Owner / SP: AI Lead / QA Lead / 3.
- E5-S7: Memory pressure degrade + OOM-safe retry + dead-letter.
  - AC: Khong retry loop vo han khi near-OOM/OOM.
  - Gate/Risk: G-10.
  - Evidence: Memory/OOM suite.
  - Owner / QA Owner / SP: AI Lead / QA Lead / 5.
- E5-S8: Cancel/abort + partial-failure recovery + state reconciliation.
  - AC: Cleanup guarantees, terminal state reconciliation dung policy.
  - Gate/Risk: Runtime correctness.
  - Evidence: Recovery/dead-letter evidence.
  - Owner / QA Owner / SP: AI Lead / QA Lead / 5.
- E5-S9: Preview/Export mode split (latency-first vs quality-first) khong pha semantic determinism.
  - AC: Preview mode uu tien latency; export mode uu tien quality; warning/error/fallback semantics giu on dinh theo cung input + policy.
  - Gate/Risk: Performance + product promise.
  - Evidence: Mode comparison benchmark + semantic diff report.
  - Owner / QA Owner / SP: AI Lead / QA Lead / 5.

### E6 stories - Frontend editor/canvas snapshot-safe UX

- E6-S1: Editor/canvas split + editable anchors only.
  - AC: Non-editable blocks bi lock theo contract.
  - Gate/Risk: FE semantic safety.
  - Evidence: FE integration tests.
  - Owner / QA Owner / SP: Frontend Lead / QA Lead / 5.
- E6-S2: Debounce persist voi `baseSnapshotId`.
  - AC: Stale tab khong overwrite snapshot moi.
  - Gate/Risk: G-06.
  - Evidence: Multi-tab suite.
  - Owner / QA Owner / SP: Frontend Lead / QA Lead / 5.
- E6-S3: Conflict UX cho `ERROR_SNAPSHOT_CONFLICT` (refresh/merge).
  - AC: User du thong tin va recovery path ro rang.
  - Gate/Risk: G-06.
  - Evidence: FE conflict UX tests.
  - Owner / QA Owner / SP: Frontend Lead / QA Lead / 5.
- E6-S4: Render CTA states theo active job semantics + polling cadence.
  - AC: CTA state machine khop lifecycle jobs.
  - Gate/Risk: UI correctness.
  - Evidence: FE state tests.
  - Owner / QA Owner / SP: Frontend Lead / QA Lead / 3.
- E6-S5: Warning/error surfaces dong nhat editor/canvas/panel.
  - AC: Warning/error semantics khong drift voi registry.
  - Gate/Risk: Docs/contract consistency.
  - Evidence: FE semantic checks.
  - Owner / QA Owner / SP: Frontend Lead / QA Lead / 3.
- E6-S6: Unsaved-changes guard + degraded-network UX.
  - AC: Reload/close/navigation khong mat state khong thong bao.
  - Gate/Risk: User safety.
  - Evidence: FE E2E safety tests.
  - Owner / QA Owner / SP: Frontend Lead / QA Lead / 3.
- E6-S7: Large-document virtualization + local-8GB perf guardrail.
  - AC: Editor route dat perf smoke baseline.
  - Gate/Risk: FE performance.
  - Evidence: Perf smoke report.
  - Owner / QA Owner / SP: Frontend Lead / QA Lead / 5.
- E6-S8: FE accessibility baseline + telemetry pack.
  - AC: Keyboard path/ARIA/contrast pass smoke; telemetry co save latency/conflict frequency.
  - Gate/Risk: Usability observability.
  - Evidence: A11y smoke + FE dashboard.
  - Owner / QA Owner / SP: Frontend Lead / QA Lead / 3.
- E6-S9: Operator mode (diagnostics-safe) va permission matrix.
  - AC: `OPERATOR` mode xem duoc validator report + deterministic manifest summary + telemetry-safe diagnostics; van khong duoc xem raw provider payload hoac bypass validator gate.
  - Gate/Risk: Security + operations usability.
  - Evidence: Permission matrix tests + UI mode smoke.
  - Owner / QA Owner / SP: Frontend Lead / QA Lead / 3.
- E6-S10: Upload intake flow (drag-drop/file picker + upload progress + parse handoff).
  - AC: User upload duoc file va thay progress/retry/cancel states; upload thanh cong tao `fileUrl` hop le de goi parse; khong cho parse khi upload chua xong hoac upload URL da het han.
  - Gate/Risk: FE E2E intake completeness.
  - Evidence: FE upload flow tests + parse handoff smoke.
  - Owner / QA Owner / SP: Frontend Lead / QA Lead / 5.
- E6-S11: Document dashboard + history list.
  - AC: Dashboard hien thi danh sach document theo workspace voi status badge canonical; user mo lai document da xu ly/that bai/dang chay duoc; list/filter/pagination khong drift lifecycle semantics.
  - Gate/Risk: FE retrieval flow completeness.
  - Evidence: FE dashboard integration tests.
  - Owner / QA Owner / SP: Frontend Lead / QA Lead / 5.
- E6-S12: Export/download UX cho archived result.
  - AC: Khi job `COMPLETED`, UI hien thi download/export action tu `resultUrl`; expired link co refresh/re-request path ro; export failure/warning surfaces dong nhat voi canonical registry.
  - Gate/Risk: Output retrieval usability.
  - Evidence: FE export/download tests.
  - Owner / QA Owner / SP: Frontend Lead / QA Lead / 3.
- E6-S13: Auth/session bootstrap + workspace selection UX.
  - AC: Login/session bootstrap hoat dong voi token/session expiry handling; workspace switch cap nhat context/query cache an toan; 401/403 va cross-workspace reject co recovery UX ro rang va khong ro data.
  - Gate/Risk: Access control UX + workspace safety.
  - Evidence: FE auth/workspace E2E tests.
  - Owner / QA Owner / SP: Frontend Lead / QA Lead / 5.

### E7 stories - Reliability, security, observability hardening

- E7-S1: Lease/heartbeat/reaper runtime + stale completion fencing.
  - AC: Worker stale sau reclaim khong ghi terminal state.
  - Gate/Risk: Lifecycle correctness.
  - Evidence: Failure-injection report.
  - Owner / QA Owner / SP: DevOps-SRE Lead / QA Lead / 5.
- E7-S2: Canonical retry profile lock + worker profile 8GB pinning.
  - AC: Env khac nhau van dung cung retry/profile policy voi gia tri canonical: adapter fail `max=3 base=500ms jitter+-20%`; transient `max=4 base=300ms jitter+-30%`; near-OOM `max=2 base=1000ms` + degrade bat buoc; stop retry cho validation errors va timeout p99 guard.
  - Gate/Risk: Reliability baseline.
  - Evidence: Config audit.
  - Owner / QA Owner / SP: DevOps-SRE Lead / QA Lead / 3.
- E7-S3: Runtime webhook anti-replay + signature verification.
  - AC: Invalid signature/timestamp bi reject.
  - Gate/Risk: G-11.
  - Evidence: Security callback suite.
  - Owner / QA Owner / SP: Security Lead / QA Lead / 5.
- E7-S4: Log redaction policy + PII coverage scan.
  - AC: Raw provider payload leak count = 0.
  - Gate/Risk: G-12.
  - Evidence: Redaction audit report.
  - Owner / QA Owner / SP: Security Lead / QA Lead / 3.
- E7-S5: Observability pack + low-cardinality + SLO/SLI alerts (D-008).
  - AC: Co dashboards va alert thresholds cho latency/error/queue/memory.
  - Gate/Risk: Launch readiness.
  - Evidence: SLO dashboard + alert config.
  - Owner / QA Owner / SP: DevOps-SRE Lead / QA Lead / 5.
- E7-S6: Runbooks + key rotation drill + backup/restore drill.
  - AC: Drill pass va rollback-safe verified.
  - Gate/Risk: Operational readiness.
  - Evidence: Drill reports.
  - Owner / QA Owner / SP: DevOps-SRE Lead / QA Lead / 5.
- E7-S7: Storage bucket lifecycle + CDN/cache policy setup.
  - AC: Tach ro input/output/artifact storage classes, retention va ACL public/private/signed; CDN cache-control policy khop preview/export retention; private artifact khong public leak va co invalidation/purge path ro rang.
  - Gate/Risk: Storage safety + release operability.
  - Evidence: Storage policy audit + signed/public access verification.
  - Owner / QA Owner / SP: DevOps-SRE Lead / QA Lead / 5.
- E7-S8: Edge protection baseline (gateway/WAF/rate-limit/DDOS).
  - AC: Edge rate-limit hoat dong truoc API handler; abnormal traffic/block events co log + alert; rule khong pha luong hop le cua webhook/callback va trusted ingress.
  - Gate/Risk: External attack surface hardening.
  - Evidence: Edge protection drill + traffic simulation report.
  - Owner / QA Owner / SP: Security Lead / QA Lead / 3.

### E8 stories - QA full matrix, benchmark, evidence, rehearsal

- E8-S1: Golden-set MVP minimum (`UI 20`, `MANGA 20`, boundary fixtures).
  - AC: Dataset integrity pass (label drift/domain balance/freshness).
  - Gate/Risk: QA baseline.
  - Evidence: Dataset manifest + validation report.
  - Owner / QA Owner / SP: QA Lead / Product Owner / 5.
- E8-S2: Full Tier-1 suites execution (anchor/adapter/render/determinism/race/lease/idempotency/snapshot conflict/memory).
  - AC: Determinism regression count = 0.
  - Gate/Risk: G-07/G-10.
  - Evidence: Tier-1 report.
  - Owner / QA Owner / SP: QA Lead / Product Owner / 8.
- E8-S3: Benchmark stage budgets + E2E p95 + API capacity.
  - AC: `E2E p95 <= 15s`, throughput/queue envelope dat D-002/D-003; RC capacity workload dat toi thieu `>= 200 pages` tren 2 domain theo benchmark expansion protocol; bat buoc co pre-launch canary capacity check theo `G-09` truoc ramp full.
  - Gate/Risk: G-08/G-09.
  - Evidence: Benchmark + capacity report.
  - Owner / QA Owner / SP: QA Lead / Product Owner / 5.
- E8-S4: Benchmark variance policy + soak test + flake triage.
  - AC: Ap dung D-006 day du; flake action item <= 24h.
  - Gate/Risk: RC confidence.
  - Evidence: Variance/soak/flake pack.
  - Owner / QA Owner / SP: QA Lead / Product Owner / 5.
- E8-S5: RC evidence pack generation + pre-Go rehearsal.
  - AC: Dry-run Go/No-Go + rollback simulation co signed minutes.
  - Gate/Risk: Launch authority readiness.
  - Evidence: RC evidence pack + rehearsal minutes.
  - Owner / QA Owner / SP: QA Lead / Product Owner / 5.

### E9 stories - Go/No-Go, launch, stabilization

- E9-S1: Go/No-Go meeting theo scorecard + risk closure.
  - AC: Decision record day du sign-off owners.
  - Gate/Risk: Release authority.
  - Evidence: Go/No-Go record.
  - Owner / QA Owner / SP: Product Owner / QA Lead / 3.
- E9-S2: Traffic ramp schedule (canary -> ramp -> full) voi hold policy D-007.
  - AC: Moi checkpoint co pass/fail log va hold criteria; decision path `Continue/Hold/Rollback` duoc ap dung nhat quan theo launch policy.
  - Gate/Risk: Launch safety.
  - Evidence: Ramp execution log.
  - Owner / QA Owner / SP: DevOps-SRE Lead / QA Lead / 5.
- E9-S3: Launch monitoring + incident triage + 72h stabilization checklist.
  - AC: Khong vi pham hard blockers trong launch window; triage owner duoc kich hoat <= `5` phut, reassess metric trend <= `15` phut, va trang thai `Hold` khong vuot `30` phut (D-007).
  - Gate/Risk: Runtime stability.
  - Evidence: Launch monitoring report + stabilization register.
  - Owner / QA Owner / SP: DevOps-SRE Lead / QA Lead / 5.
- E9-S4: Post-launch dashboard + ownership rota + postmortem trigger/template.
  - AC: Dashboard/rota/template duoc publish va handoff.
  - Gate/Risk: Operational continuity.
  - Evidence: Published post-launch pack.
  - Owner / QA Owner / SP: Product Owner / QA Lead / 3.
- E9-S5: V1 -> V2 migration/deprecation timeline va communication governance.
  - AC: Timeline va checkpoints duoc publish ro rang theo moc `T+30` (V2 beta), `T+60` (V1 deprecation warning), `T+90` (V1 shutdown) kem rollback-safe criteria.
  - Gate/Risk: Migration safety.
  - Evidence: Migration timeline pack + comms checklist.
  - Owner / QA Owner / SP: Product Owner / QA Lead / 3.

### 5.1.1 Target sprint va default status by Story ID

| Story ID | Target Sprint | Default Status | Delivery Class |
| :-- | :-- | :-- | :-- |
| E0-S1 | S0 | Planned | Must-have |
| E0-S2 | S0 | Planned | Must-have |
| E0-S3 | S0 | Planned | Must-have |
| E0-S4 | S0 | Planned | Must-have |
| E1-S1 | S0 | Planned | Must-have |
| E1-S2 | S1 | Planned | Must-have |
| E1-S3 | S1 | Planned | Must-have |
| E1-S4 | S1 | Planned | Stretch |
| E1-S5 | S1 | Planned | Stretch |
| E2-S1 | S1 | Planned | Must-have |
| E2-S2 | S2 | Planned | Must-have |
| E2-S3 | S2 | Planned | Must-have |
| E2-S4 | S2 | Planned | Must-have |
| E2-S5 | S2 | Planned | Stretch |
| E2-S6 | S3 | Planned | Must-have |
| E2-S7 | S3 | Planned | Must-have |
| E2-S8 | S3 | Planned | Stretch |
| E2-S9 | S3 | Planned | Must-have |
| E3-S1 | S3 | Planned | Must-have |
| E3-S2 | S4 | Planned | Must-have |
| E3-S3 | S5 | Planned | Must-have |
| E3-S4 | S5 | Planned | Must-have |
| E3-S5 | S5 | Planned | Stretch |
| E3-S6 | S4 | Planned | Must-have |
| E3-S7 | S5 | Planned | Stretch |
| E3-S8 | S5 | Planned | Stretch |
| E3-S9 | S5 | Planned | Must-have |
| E3-S10 | S5 | Planned | Must-have |
| E3-S11 | S5 | Planned | Stretch |
| E3-S12 | S6 | Planned | Stretch |
| E3-S13 | S6 | Planned | Stretch |
| E3-S14 | S4 | Planned | Stretch |
| E3-S15 | S6 | Planned | Stretch |
| E4-S1 | S6 | Planned | Must-have |
| E4-S2 | S6 | Planned | Must-have |
| E4-S3 | S6 | Planned | Must-have |
| E4-S4 | S7 | Planned | Stretch |
| E4-S5 | S7 | Planned | Must-have |
| E4-S6 | S7 | Planned | Stretch |
| E4-S7 | S7 | Planned | Stretch |
| E4-S8 | S7 | Planned | Stretch |
| E5-S1 | S7 | Planned | Must-have |
| E5-S2 | S7 | Planned | Must-have |
| E5-S3 | S8 | Planned | Stretch |
| E5-S4 | S8 | Planned | Must-have |
| E5-S5 | S8 | Planned | Stretch |
| E5-S6 | S8 | Planned | Stretch |
| E5-S7 | S10 | Planned | Stretch |
| E5-S8 | S9 | Planned | Must-have |
| E5-S9 | S9 | Planned | Must-have |
| E6-S1 | S7 | Planned | Must-have |
| E6-S2 | S8 | Planned | Must-have |
| E6-S3 | S8 | Planned | Must-have |
| E6-S4 | S9 | Planned | Must-have |
| E6-S5 | S9 | Planned | Must-have |
| E6-S6 | S9 | Planned | Stretch |
| E6-S7 | S9 | Planned | Stretch |
| E6-S8 | S9 | Planned | Stretch |
| E6-S9 | S9 | Planned | Stretch |
| E6-S10 | S6 | Planned | Stretch |
| E6-S11 | S10 | Planned | Stretch |
| E6-S12 | S12 | Planned | Stretch |
| E6-S13 | S6 | Planned | Must-have |
| E7-S1 | S10 | Planned | Must-have |
| E7-S2 | S10 | Planned | Must-have |
| E7-S3 | S10 | Planned | Must-have |
| E7-S4 | S10 | Planned | Stretch |
| E7-S5 | S10 | Planned | Stretch |
| E7-S6 | S11 | Planned | Stretch |
| E7-S7 | S11 | Planned | Stretch |
| E7-S8 | S11 | Planned | Stretch |
| E8-S1 | S11 | Planned | Must-have |
| E8-S2 | S11 | Planned | Must-have |
| E8-S3 | S11 | Planned | Must-have |
| E8-S4 | S11 | Planned | Stretch |
| E8-S5 | S12 | Planned | Must-have |
| E9-S1 | S12 | Planned | Must-have |
| E9-S2 | S12 | Planned | Must-have |
| E9-S3 | S12 | Planned | Must-have |
| E9-S4 | S12 | Planned | Stretch |
| E9-S5 | S12 | Planned | Stretch |

---

## 5.2) MVP coverage matrix (canonical requirement -> story -> gate)

| Requirement | Canonical source | Story coverage | Gate link | Evidence |
| :-- | :-- | :-- | :-- | :-- |
| `/v2/` contract-first boundary | PRD/openapi | E1-S2, E3-S1..E3-S15 | G-01 | Contract drift report |
| Machine-readable contract governance (OpenAPI full + JSON schema + FE interface sync) | openapi full/jsonschema/checklist/FE contracts | E0-S4, E1-S2, E6-S5 | G-01, G-02 | Schema validation report + consistency checklist evidence |
| Docs consistency (state/error/warning/anchor/KPI) | PRD + governance docs | E0-S4, E1-S3 | G-02 | Docs consistency report |
| DB invariants + lifecycle immutability | PRD + Data Flow | E2-S1, E2-S2, E2-S4, E2-S5 | G-03, G-05 | DB invariant/concurrency reports |
| Idempotency semantics | PRD/openapi | E2-S3, E3-S4 | G-04 | Idempotency suite |
| Snapshot conflict safety (`baseSnapshotId`) | PRD/openapi/QA | E2-S4, E3-S2, E6-S2, E6-S3 | G-06 | FE/API conflict tests |
| Deterministic mapping/render semantics | PRD/hardening/QA | E4-S2..E4-S6, E5-S1..E5-S6 | G-07 | Determinism report + manifest audit |
| Stage budget + E2E + capacity | PRD/QA/gate policy | E8-S3, E8-S4 | G-08, G-09 | Benchmark + capacity + variance pack |
| Memory safety/OOM | PRD/hardening/QA | E5-S7, E8-S2 | G-10 | Memory pressure report |
| Webhook security anti-replay | openapi/gate policy | E3-S9, E7-S3 | G-11 | Security callback tests |
| Log redaction and PII coverage | hardening/gate policy | E7-S4 | G-12 | Redaction audit |
| MVP support envelope and controlled degradation | PRD/pipeline | E4-S3, E4-S4, E5-S2, E6-S6 | G-07, G-10 | Domain regression + degraded-mode evidence |
| Provider payload traceability and forensics | DB schema/system overview | E2-S9, E7-S4 | Release readiness | Ingestion trace report |
| Operator diagnostics-safe mode | FE architecture | E6-S9 | Security/usability checks | Permission matrix smoke |
| Preview/export runtime split | Architecture/pipeline | E5-S9, E8-S3 | G-08, G-09 | Mode comparison benchmark |
| Upload intake + presigned handoff | Data flow/openapi/monorepo matrix | E3-S14, E6-S10 | G-01, release operability | Upload contract tests + FE handoff smoke |
| Dashboard/history retrieval flows | PRD/FE architecture | E3-S15, E6-S11 | G-06 readiness | List/history integration tests |
| Auth/session + workspace UX | openapi/FE architecture | E3-S6, E6-S13 | Security/access control | FE auth/workspace E2E |
| Export/download retrieval UX | openapi/pipeline | E5-S9, E6-S12 | G-08, G-09 | Export/download flow tests |
| Storage lifecycle + CDN access policy | System overview/deployment | E7-S7 | Release operability | Storage/CDN audit |
| Edge protection baseline | Deployment/security hardening | E3-S10, E7-S8 | G-11, G-12 readiness | Edge traffic simulation |
| Retention windows and cache quota | DB schema/deployment | E2-S7, E5-S5 | Release operability | Retention and quota verification |
| V1->V2 migration and deprecation | Migration notes | E9-S5 | Launch authority readiness | Migration timeline pack |
| Release readiness/rehearsal/launch | readiness + launch docs | E8-S5, E9-S1..E9-S5 | Milestone + authority checks | RC pack + launch reports |

---

## 5.3) Story estimate policy va planning constraints

- Story estimate dung story points (Fibonacci: 1, 2, 3, 5, 8, 13).
- Story > `8` points phai tach nho truoc sprint planning.
- Moi sprint commitment uu tien stories release-critical co gate impact.
- Moi story phai co owner va QA owner truoc khi duoc move vao `Ready for Sprint`.
- Expedite story (incident/security) khong chiem qua `20%` sprint capacity trung binh.

### 5.3.1 Capacity envelope va commitment validation (bat buoc)

Tham chieu chinh de lock cong thuc va profile: [MVP_Readiness_Assessment.md](09_Execution_Governance/MVP_Readiness_Assessment.md), [Gate_Definitions_and_PassFail_Policy.md](09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md), [Performance_and_Capacity_Baseline_8GB.md](09_Execution_Governance/Performance_and_Capacity_Baseline_8GB.md).

Quy tac tinh capacity commitment cho moi sprint (solo mode):

1. `solo_velocity`: velocity trung binh 3 sprint gan nhat (chi tinh stories dat Story DoD).
2. `buffer_factor = 0.80` (giu 20% capacity cho blocker/fix/unknown).
3. `max_commit_sp = floor(solo_velocity * buffer_factor)`.
4. `must_have_cap_sp`: nguong commit chinh khuyen nghi `12-16 SP`/sprint.
5. `stretch_cap_sp`: nguong stretch khuyen nghi `<= 4 SP`/sprint.
6. `expedite_cap_sp = floor(max_commit_sp * 0.20)`.

Bootstrap mode cho S0-S2 (chua co 3 sprint history):

1. Dung `must_have_cap_sp` trong band `12-16 SP` va `stretch_cap_sp <= 4 SP`.
2. Chi commit `must-have` stories release-critical cho Sprint Goal.
3. Moi story `stretch` bat buoc danh dau explicit trong sprint plan va khong duoc tinh vao Sprint Goal success criteria.

Gate planning pass/fail truoc Sprint Planning close:

- `Pass`: tong SP `must-have` <= `max_commit_sp` va tong SP expedite reserved <= `expedite_cap_sp`.
- `Conditional`: vuot toi da `+10%` chi khi co approval Product Owner + Engineering Lead + QA Lead va co cut-list da pre-agree.
- `Fail`: vuot > `10%` hoac khong co cut-list/approval hop le.

### 5.3.2 Sprint load sanity-check (ke hoach hien tai)

Tong story points theo mapping section 5.1.1 de phuc vu planning review:

| Sprint | Planned must-have SP | Planned stretch SP | Capacity cap SP | So stories |
| :-- | :-- | :-- | :-- | :-- |
| S0 | 14 | 2 | 16 | 5 |
| S1 | 16 | 4 | 16 | 5 |
| S2 | 16 | 4 | 16 | 4 |
| S3 | TBD by velocity rule | TBD by velocity rule | `max_commit_sp` | 5 |
| S4 | TBD by velocity rule | TBD by velocity rule | `max_commit_sp` | 3 |
| S5 | TBD by velocity rule | TBD by velocity rule | `max_commit_sp` | 8 |
| S6 | TBD by velocity rule | TBD by velocity rule | `max_commit_sp` | 8 |
| S7 | TBD by velocity rule | TBD by velocity rule | `max_commit_sp` | 8 |
| S8 | TBD by velocity rule | TBD by velocity rule | `max_commit_sp` | 6 |
| S9 | TBD by velocity rule | TBD by velocity rule | `max_commit_sp` | 8 |
| S10 | TBD by velocity rule | TBD by velocity rule | `max_commit_sp` | 7 |
| S11 | TBD by velocity rule | TBD by velocity rule | `max_commit_sp` | 7 |
| S12 | TBD by velocity rule | TBD by velocity rule | `max_commit_sp` | 7 |

Operating rule:

- Moi Sprint Planning phai cap nhat bang nay thanh `Planned must-have SP`, `Planned stretch SP`, `Capacity cap SP` theo cong thuc section 5.3.1; neu vuot cap thi bat buoc tach nho hoac day story.
- Rule solo quality-first: neu `must-have` vuot cap thi bat buoc day `stretch` sang sprint sau truoc khi de-scope quality gate.

---

## 6) Sprint roadmap (S0..S12)

### S0 - Governance + foundation bootstrap

- Sprint Goal: backlog ready, governance ready, CI skeleton online.
- Target stories: E0-S1, E0-S2, E0-S3, E0-S4, E1-S1.
- Expected evidence: scope sign-off, owner map, CI pipeline draft.

### S1 - DB safety core

- Sprint Goal: DB invariants enforceable in automated suites.
- Target stories: E1-S2, E1-S3, E1-S4, E1-S5, E2-S1.
- Target gates: prep/pass G-03/G-04/G-05.

### S2 - API safe vertical slice

- Sprint Goal: DB lifecycle safety hoan tat de mo API integration wave.
- Target stories: E2-S2, E2-S3, E2-S4, E2-S5.
- Target gates: pass G-03/G-04/G-05 cho core lifecycle.

### S3 - Deterministic mapping slice

- Sprint Goal: API parse orchestration baseline + data governance bo sung.
- Target stories: E2-S6, E2-S7, E2-S8, E2-S9, E3-S1.
- Target gates: G-01 baseline prep, release operability cho data lifecycle.

### S4 - API safety and intake slice

- Sprint Goal: auth/workspace + snapshot conflict-safe API + upload intake contract.
- Target stories: E3-S2, E3-S6, E3-S14.
- Target gates: G-06 prep readiness.

### S5 - API orchestration completion slice

- Sprint Goal: API orchestration completion cho callback/retry/protection baseline.
- Target stories: E3-S3, E3-S4, E3-S5, E3-S7, E3-S8, E3-S9, E3-S10, E3-S11.
- Target gates: G-01/G-06 readiness + G-11 contract prep.

### S6 - Reliability/security hardening

- Sprint Goal: worker stage 1-2 determinism + intake/auth FE vertical slice.
- Target stories: E3-S12, E3-S13, E3-S15, E4-S1, E4-S2, E4-S3, E6-S10, E6-S13.
- Target gates: G-07 prep evidence, intake operability demo.

### S7 - RC evidence sprint

- Sprint Goal: worker stage 3-4 deterministic safety + FE editor baseline.
- Target stories: E4-S4, E4-S5, E4-S6, E4-S7, E4-S8, E5-S1, E5-S2, E6-S1.
- Target gates: G-07 prep-to-pass transition.

### S8 - FE conflict-safe and render recovery

- Sprint Goal: no silent overwrite FE flow + recovery semantics co evidence.
- Target stories: E5-S3, E5-S4, E5-S5, E5-S6, E6-S2, E6-S3.
- Target gates: G-06 readiness + G-10 prep evidence.

### S9 - FE hardening and export split

- Sprint Goal: preview/export split + dashboard/operator UX hardening.
- Target stories: E5-S8, E5-S9, E6-S4, E6-S5, E6-S6, E6-S7, E6-S8, E6-S9.
- Target gates: G-08/G-09 prep evidence.

### S10 - Reliability/security runtime core

- Sprint Goal: runtime anti-replay/redaction/observability core on staging.
- Target stories: E5-S7, E6-S11, E7-S1, E7-S2, E7-S3, E7-S4, E7-S5.
- Target gates: G-11/G-12 readiness.

### S11 - QA matrix and RC benchmark wave

- Sprint Goal: Tier-1 execution + benchmark/capacity + drill hardening.
- Target stories: E7-S6, E7-S7, E7-S8, E8-S1, E8-S2, E8-S3, E8-S4.
- Target gates: execute and close G-07..G-12.

### S12 - Launch and stabilization

- Sprint Goal: rehearsal sign-off, Go/No-Go, rollout ramp, stabilization + migration governance.
- Target stories: E6-S12, E8-S5, E9-S1, E9-S2, E9-S3, E9-S4, E9-S5.
- Target evidence: Go record, monitoring report, stabilization register, migration pack.

---

## 7) Phase-to-sprint mapping (release capability bands)

Phase duoc giu de quan tri release readiness, KHONG dung lam don vi sprint commitment.

- Phase 0 (governance bootstrap) -> S0.
- Phase 1 (foundation + CI) -> S0-S1.
- Phase 2 (DB invariants) -> S1-S2.
- Phase 3 (API contracts + orchestration) -> S3-S5.
- Phase 4 (worker stage 1-2) -> S6.
- Phase 5 (worker stage 3-4) -> S7-S8.
- Phase 6 (frontend safety) -> S7-S9.
- Phase 7 (reliability/security/observability) -> S10-S11.
- Phase 8 (QA/benchmark/evidence) -> S11-S12.
- Phase 9 (launch/stabilization) -> S12.

Entry rule:

- Phase gate entry phai dat truoc khi mo release band tiep theo.
- Sprint van co the chua stories tu hai phase lien ke neu khong vi pham dependency/entry constraints.

---

## 8) Dependency va blocking policy (critical path)

### 8.1 Story-level critical dependencies

- E1 contract CI readiness -> E3 API stories.
- E2 idempotency/single-active/stale-write -> E3 render/layout safety stories + E6 save conflict stories.
- E3 upload-url contracts + document list/history APIs -> E6 upload/dashboard flows.
- E3 auth/workspace isolation -> E6 FE integration stories + E9 rollout readiness stories.
- E4 deterministic anchors -> E6 editable anchor behavior + E8 determinism evidence.
- E5 manifest/recovery/dead-letter -> E7 reliability stories + E8 stress/soak stories.
- E5 preview/export split + E7 storage/CDN policy -> E6 export/download UX.
- E7 observability + security runtime checks -> E8 RC evidence completeness + E9 launch monitoring.
- E8 benchmark/capacity/rehearsal -> E9 Go decision.

### 8.1.0 Dependency modeling contract (beads)

- `blocked_by` la dependency thuc thi bat buoc (hard edge) trong beads va la nguon su that de pass/fail gate readiness.
- `unblocks` la view dan xuat (traceability/ordering), khong duoc enforce thanh hard edge neu co nguy co tao cycle hoac over-constrain graph.
- Neu `unblocks` xung dot voi DAG runtime, bat buoc doi sang sequencing checkpoint co evidence thay vi tao dependency moi.
- CI/audit dependency chi fail tren `blocked_by` mismatch; `unblocks` chi bao cao informational.

### 8.1.1 Story dependency matrix (release-critical)

| Story ID | blocked_by | unblocks | criticality |
| :-- | :-- | :-- | :-- |
| E3-S2 | E2-S4 | E6-S2, E6-S3 | Critical |
| E3-S4 | E2-S2, E2-S3, E2-S5 | E7-S1, E8-S2 | Critical |
| E3-S14 | E3-S6 | E6-S10 | Critical |
| E3-S15 | E3-S6 | E6-S11 | High |
| E4-S4 | E4-S3 | E8-S2 | High |
| E5-S2 | E5-S1 | E8-S2, E8-S3 | Critical |
| E5-S6 | E5-S2, E5-S4 | E8-S2, E8-S5 | Critical |
| E5-S7 | E7-S2 | E8-S2, E8-S4 | Critical |
| E6-S2 | E3-S2 | E6-S3, E8-S2 | Critical |
| E6-S10 | E3-S14 | S6 vertical intake demo | Critical |
| E6-S11 | E3-S15 | E9-S3 | Medium |
| E6-S12 | E5-S9, E7-S7 | E9-S3 | Medium |
| E6-S13 | E3-S6 | E6-S10, E6-S11, E6-S12 | Critical |
| E6-S9 | E6-S5 | E9-S3 | Medium |
| E7-S3 | E3-S9 | E8-S5 | Critical |
| E7-S7 | E5-S5 | E6-S12, E8-S5 | High |
| E7-S8 | E3-S10 | E8-S5 | High |
| E8-S3 | E5-S9, E7-S5 | E9-S1 | Critical |
| E8-S5 | E8-S2, E8-S3, E7-S6 | E9-S1, E9-S2 | Critical |
| E9-S5 | E8-S5 | E9-S1 | High |

Luu y modeling:

- Cac gia tri `unblocks` trong bang tren duoc dung cho traceability va planning, khong duoc coi la hard dependency bat buoc trong beads.
- Truong hop `E5-S6 -> E8-S2` duoc quan tri bang sequencing checkpoint/evidence de tranh cycle trong dependency graph.

### 8.1.2 Intra-sprint sequencing rule (blocked_by cung target sprint)

De tranh deadlock khi `blocked_by` nam cung target sprint, ap dung sequencing `Early -> Late` bat buoc:

| Sprint | Early (blocker story) | Late (blocked story) | Sequencing checkpoint |
| :-- | :-- | :-- | :-- |
| S4 | E3-S6 | E3-S14 | E3-S6 pass isolation tests truoc upload contract tests E3-S14 |
| S7 | E5-S1 | E5-S2 | E5-S1 pass render safety suite truoc fallback chain suite E5-S2 |
| S8 | E5-S4 | E5-S6 | E5-S4 pass incremental recompute tests truoc manifest audit E5-S6 |
| S9 | E6-S5 | E6-S9 | E6-S5 semantic checks pass truoc operator mode permission smoke E6-S9 |
| S10 | E7-S2 | E5-S7 | E7-S2 config lock publish truoc memory/OOM suite E5-S7 |
| S12 | E8-S5 | E9-S5 | E8-S5 rehearsal signed truoc migration/deprecation authority review E9-S5 |

Cross-sprint derived sequencing checkpoint (khong tao hard dependency moi):

- `E5-S6 -> E8-S2`: E8-S2 chi duoc chot evidence Tier-1 neu da attach manifest audit evidence tu E5-S6 (artifact id + commit SHA + runtime profile).

Enforcement rule:

1. Story `Late` khong duoc move vao `In Progress` neu `Early` chua dat test checkpoint.
2. Neu `Early` truot checkpoint qua sprint-day 6 (sprint 2 tuan), Scrum Master bat buoc kich hoat cut-list hoac de-scope story `Late`.
3. Bat ky exception sequencing nao deu phai ghi vao blocker log va duoc Product Owner + QA Lead dong ky.

### 8.2 Blocking rules

- Neu story dependency fail thi story status = `Blocked`.
- Blocker > 1 ngay lam viec phai escalate trong Daily hoac impediment channel.
- Story da blocked khong duoc mark `Done` bang cach cat AC; phai quay lai refinement.

### 8.4 Solo execution enforcement

- Mot thoi diem chi duoc co `1` story `In Progress`; story thu hai chi duoc o `Ready-next`.
- Neu co pair sequencing trong section 8.1.2, story `Late` phai o trang thai `Ready-next` den khi story `Early` dat checkpoint.
- Khi blocker > 1 ngay: uu tien de-scope `stretch` truoc khi thay doi quality gate hoac Sprint Goal.

### 8.3 Corrections applied

- Loai bo dependency nguoc phase worker -> API.
- Chuan hoa anti-replay split: contract semantics (E3) vs runtime enforcement (E7).

---

## 9) Shift-left gates va policy

Tham chieu gate matrix chuan: [Gate_Definitions_and_PassFail_Policy.md](09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md).

- Sau release band tuong ung Phase 2: pass `G-03`, `G-04`, `G-05`.
- Sau release band tuong ung Phase 3: pass `G-01` + auth/workspace guards + snapshot conflict safety prep (`G-06`).
- Sau release band tuong ung Phase 4/5: pass deterministic/overflow/memory related checks, gom evidence cho `G-07`, `G-10`.
- Sau release band tuong ung Phase 6: pass FE conflict safety (`G-06`) va perf smoke.
- Sau release band tuong ung Phase 7: pass `G-11`, `G-12` + drill readiness.
- Sau release band tuong ung Phase 8: rehearsal pass truoc launch.

Hard-blocker reference lock (tom tat, khong thay the gate doc canonical):

- Khong duoc fail hoac exception cho: contract/docs drift (`G-01`,`G-02`), DB invariants + lifecycle correctness (`G-03`,`G-04`,`G-05`,`G-06`), determinism/memory/capacity (`G-07`,`G-09`,`G-10`), webhook security va redaction (`G-11`,`G-12`).
- Bat ky hard-blocker nao fail trong RC hoac launch window => mac dinh `No-Go`/rollback theo policy.

Operational gate controls:

- Moi gate report phai co: run id, commit SHA, dataset version, runtime profile version.
- Gate `Pass with note` bat buoc link vao risk closure sheet.
- Gate khong hop le neu thieu human sign-off theo policy.
- Flaky policy ap dung theo canonical gate doc (chi `1` rerun voi ly do ha tang ro rang).

---

## 10) Release artifacts bat buoc

RC/Go-NoGo phai co du:

1. Contract drift report (`openapi.v2.1.full.yaml` vs implementation) + JSON schema validation report.
2. Docs consistency report (state/warning/error/anchor/KPI).
3. Tier-1 test summary (anchor, adapter, render, determinism, race/lease/idempotency, snapshot conflict, memory).
4. Benchmark report (stage p95 + E2E p95 tren CPU 8GB).
5. API concurrency/capacity report cho concurrent render.
6. Deterministic manifest completeness audit.
7. Risk closure sheet (critical/high risks + mitigation status).
8. Incident runbook pack + on-call checklist.
9. Security evidence: webhook anti-replay verification + log redaction check.
10. Benchmark variance + soak stability report.
11. Backup/restore drill evidence + key rotation drill evidence.
12. Launch rehearsal minutes (Go/No-Go dry-run + rollback simulation).

---

## 11) Milestone exit packages (mandatory)

Milestone review khac sprint review: milestone danh gia readiness o cap release.

- M0 (S0): scope baseline sign-off, owner/authority map, docs-consistency workflow, open questions co owner + due date.
- M1 (S1-S2): CI contract/docs gates + migration baseline + DB invariant evidence (`G-01..G-05`).
- M2 (S2-S4): thin vertical slice parse->patch->render->poll + auth/workspace + snapshot conflict evidence (`G-06` + contract tests).
- M3 (S4-S6): deterministic worker + FE safety flows, no silent overwrite, evidence cho `G-07`/`G-10`.
- M4 (S9-S11): full tier-1, benchmark/capacity, security + runbook readiness, RC evidence near-final (`G-07..G-12`).
- M5 (S12): Go/No-Go record, launch monitoring report, rollback authority readiness, signed residual risk declaration.

Mandatory rule:

- Neu thieu artifact mandatory cua milestone hien tai -> milestone status phai la `Blocked`.

---

## 12) Definition of Done stack

### 12.1 Story DoD

Story chi duoc mark `Done` khi:

1. Tat ca acceptance criteria pass.
2. Unit/integration/contract tests lien quan pass.
3. Contract/docs update xong neu co impact.
4. Gate/Risk/Evidence links duoc cap nhat.
5. Khong con high-severity defect mo duoc gan vao story.
6. Neu la contract-impact story: da dong bo OpenAPI full + JSON schema bundle + frontend interface contracts + checklist evidence.

### 12.2 Sprint DoD

Sprint duoc xem la complete khi:

1. Sprint Goal demo duoc tren staging.
2. Committed stories dat Story DoD.
3. Blocker log va dependency map cap nhat.
4. Review + Retro records duoc publish.

### 12.3 MVP DoD (release-level)

MVP duoc xem la hoan tat khi dong thoi dat:

1. Mapping integrity 100% cho valid anchors.
2. Stage budgets dat nguong va `E2E p95 <= 15s` tren CPU 8GB.
3. Determinism semantic suite pass, deterministic manifest day du.
4. Race/lease/idempotency/snapshot conflict/OOM suites pass.
5. API concurrency/capacity gate pass cho concurrent render workloads.
6. Contract drift = 0, docs consistency drift = 0.
7. Scorecard release: min `>= 3.5/5`, avg `>= 4.2/5`.
8. Open questions impact release da dong hoac da co exception approval hop le.
9. Dry-run launch rehearsal pass va co signed minutes.

Operating note:

- DoD chi hop le khi moi gate co human sign-off theo [Gate_Definitions_and_PassFail_Policy.md](09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md).
- RC/Go-NoGo khong hop le neu open critical questions chua dong hoac chua co exception approval theo [Open_Questions_and_Decision_Log.md](09_Execution_Governance/Open_Questions_and_Decision_Log.md).

### 12.4 MVP Fit Scorecard rubric (de tranh sai lech cach cham)

Tham chieu scoring model va readiness authority: [MVP_Readiness_Assessment.md](09_Execution_Governance/MVP_Readiness_Assessment.md), [Gate_Definitions_and_PassFail_Policy.md](09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md), [RC_Evidence_Pack_Template.md](09_Execution_Governance/RC_Evidence_Pack_Template.md).

Tru cot scorecard (5 tru cot, moi tru cot thang diem 1..5):

Quy uoc cham diem: cho phep buoc `0.5` tren thang `1..5` (vi du: `3.5`, `4.5`) de khop nguong release scorecard.

1. Contract and data safety.
2. Worker determinism and rendering safety.
3. Frontend conflict safety and usability guardrails.
4. Reliability, security, and observability.
5. Release governance and evidence completeness.

Moc diem cho moi tru cot:

- Diem `5`: Tat ca gate lien quan tru cot `Pass`, khong con high risk open, evidence day du va du human sign-off.
- Diem `4`: Tat ca hard-blocker gate lien quan tru cot `Pass`; co toi da 1 non-blocker `Pass with note` da co action item <= 7 ngay.
- Diem `3`: Khong co hard-blocker fail nhung con >= 1 high risk `Amber` da co owner + due date + guardrail tam thoi.
- Diem `2`: Co gate `Blocked` hoac evidence critical thieu, chua du dieu kien RC release decision.
- Diem `1`: Co hard-blocker fail hoac co bypass governance/security.

Cong thuc tinh ket qua:

1. `pillar_scores = [p1, p2, p3, p4, p5]`.
2. `min_score = min(pillar_scores)`.
3. `avg_score = round(sum(pillar_scores) / 5, 2)`.
4. Nguong release scorecard: `min_score >= 3.5` va `avg_score >= 4.2`.
5. Rule invalid: Neu bat ky tru cot co diem < 3 vi ly do hard-blocker gate fail thi scorecard khong duoc dung de override `No-Go`.

Evidence mandatory de scorecard hop le:

- Link den gate reports `G-01..G-12` lien quan release.
- Risk closure sheet cap nhat trang thai Critical/High.
- RC evidence pack co du artifact mandatory va sign-off fields.
- Runtime profile version, dataset version, commit SHA, build id day du tren tung gate report.

---

## 13) Legacy ID mapping rules

De tranh mat traceability khi chuyen tu phase-task sang Scrum backlog:

1. Giu bang mapping `P*-T* -> E*-S*` trong backlog tool.
2. Khong tao moi task voi legacy ID bi trung.
3. API legacy duplicate da duoc chuan hoa thanh `P3-T11` (retry policy), `P3-T12` (anti-replay contract semantics), `P3-T13` (compat/deprecation headers).
4. Moi risk/gate/evidence moi phai uu tien link toi Story ID; legacy ID chi dung de doi chieu lich su.

### 13.1 Legacy mapping table (phase-task -> story)

| Legacy IDs | Story IDs |
| :-- | :-- |
| P0-T1..P0-T9 | E0-S1..E0-S4 |
| P1-T1..P1-T10 | E1-S1..E1-S5 |
| P2-T1..P2-T14 | E2-S1..E2-S9 |
| P3-T1..P3-T15 | E3-S1..E3-S15 |
| P4-T1..P4-T12 | E4-S1..E4-S8 |
| P5-T1..P5-T12 | E5-S1..E5-S9 |
| P6-T1..P6-T17 | E6-S1..E6-S13 |
| P7-T1..P7-T14 | E7-S1..E7-S8 |
| P8-T1..P8-T11 | E8-S1..E8-S5 |
| P9-T1..P9-T10 | E9-S1..E9-S5 |
