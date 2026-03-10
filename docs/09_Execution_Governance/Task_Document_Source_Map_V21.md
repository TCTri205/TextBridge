# Task Document Source Map V2.1

## Purpose

Tai lieu nay xac dinh bo tai lieu toi thieu can doc va output bat buoc theo tung story de giam over-read, giam scope creep, va giu execution nhat quan voi acceptance criteria.

## Scope

Pham vi hien tai: Story-level map cho S0-S8 (chi tiet canonical cho S0-S3; S4-S8 dung bo luat source-map + subtask contract). Co the mo rong xuong task-level neu can.

## Operating Rules

1. Truoc khi implement, phai tra map theo `story_id`.
2. Chi doc `required_reads` truoc khi tao draft artifact dau tien.
3. `optional_reads` chi duoc dung khi co blocker ro rang.
4. Khong touch file trong `no_touch` neu AC khong yeu cau.
5. Truoc khi close, doi chieu `required_outputs` + `verification` + `done_evidence`.
6. Tai lieu co trang thai `Signed` khong duoc chua placeholder (`TBD`, `TBD-*`, `TODO`). Neu chua co owner thuc te, phai de trang thai `Pending` hoac ghi exception ro rang.

## Read Budget

- Mac dinh toi da `5` file truoc draft dau tien.
- Neu vuot budget, bat buoc ghi ly do trong issue comment hoac handoff note.

## Subtask-Level Execution Contract (`E*-S*-T*`)

Muc tieu: moi subtask co bo tai lieu du de lam dung ngay lan dau, khong over-read.

1. Moi Story `E*-S*` bat buoc co subtasks `E*-S*-T*` theo luat SP:
   - `SP 1..3` -> `2` subtasks.
   - `SP 5` -> `3` subtasks.
   - `SP 8` -> `4` subtasks.
   - `SP >= 13` -> bat buoc tach story truoc sprint planning.
2. Moi subtask bat buoc co metadata sau trong mo ta issue:
   - `Required Reads`
   - `Optional Reads`
   - `No Touch`
   - `Required Outputs`
   - `Verification`
   - `Done Evidence`
   - `Blocked By`
   - `Unblocks`
3. Rule chong thua/thieu:
   - Moi AC/Gate/Evidence cua subtask phai map duoc it nhat 1 muc trong `Required Reads`.
   - Moi file trong `Required Reads` phai co ly do lien he truc tiep voi AC/Gate/Evidence cua subtask.
4. Enforcement:
   - CI checker (`python scripts/check_plan_coverage.py`) fail neu thieu coverage `E-S-T` hoac thieu metadata.
   - Subtask khong du metadata thi khong duoc move `Done`.
5. Runtime implementation guard:
   - Subtask title co chua `Implementation`, `Core Implementation`, hoac `Integration` phai khai bao them `Implementation Class`, `Runtime Paths Required`, `Allowed Paths`, va `Close Gate`.
   - Neu `Implementation Class = runtime` thi diff closure bat buoc cham toi runtime paths (`apps/`, `services/`, `packages/`, `infra/`).
   - Neu chi thay doi `docs/`, `scripts/`, `tests/`, `artifacts/`, hoac `.beads/issues.jsonl` thi subtask phai duoc phan loai la `docs`, `verification`, hoac `harness`, khong duoc dong vai runtime implementation.

Ghi chu:

- Story rows ben duoi la canonical source map theo sprint band S0-S3.
- Subtask metadata duoc tao/duy tri qua workflow generator trong `scripts/generate_beads_subtasks.py` va duoc validate bang checker.

## S4-S8 Extension Rules (solo quality-first)

Ap dung cho stories target sprint S4-S8 trong `docs/implement_plan.md`:

1. Bat buoc co `required_reads` toi da `5` files, trong do phai co:
   - `docs/implement_plan.md`.
   - it nhat `1` canonical doc theo domain story (DB/API/AI/FE/SRE/QA).
   - it nhat `1` governance/gate doc neu story co gate impact.
2. `optional_reads` chi duoc them khi co blocker va khong trung voi `required_reads`.
3. Story co gate impact phai co `verification` tham chieu ro toi suite/command trong `docs/08_Testing_QA/Quality_Assurance.md`.
4. Story thuoc lane launch/release (E8/E9) bat buoc co `done_evidence` tham chieu artifact governance (`RC pack`, `rehearsal`, `launch report`, `stabilization register`).
5. Rule anti-overread: neu can >5 required docs, phai ghi ly do trong issue comment truoc khi bat dau implement.

## S9-S12 Extension Rules (release hardening + launch governance)

Ap dung cho stories target sprint S9-S12 trong `docs/implement_plan.md`:

1. Bat buoc co `required_reads` toi da `5` files, trong do phai co:
   - `docs/implement_plan.md`.
   - it nhat `1` gate doc trong `docs/09_Execution_Governance/`.
   - it nhat `1` verification source trong `docs/08_Testing_QA/` hoac `scripts/`.
2. Story co gate impact G-09..G-12 bat buoc ghi ro command/suite trong `verification` va phai map duoc den `Gate_Definitions_and_PassFail_Policy.md`.
3. Story lane launch/stabilization (E8/E9) bat buoc co `done_evidence` tham chieu artifact van hanh phu hop (`RC pack`, `rehearsal`, `launch report`, `stabilization register`, `rollback drill`).
4. Moi subtask T2/T3 (implementation/verification) bat buoc co dependency chain ro (`Blocked By` tro den T1/T2 lien truoc), khong cho phep bo qua chain de close nhanh.
5. Neu can >5 required docs, bat buoc ghi ly do + pham vi doc them trong issue comment truoc khi implement.
6. Story runtime ma chua co runtime substrate cho domain tuong ung phai tao bootstrap blocker hoac runtime skeleton task truoc khi tao/close implementation task.

## Story Source Map (S0-S1)

| Story ID | Task Type | Required Reads | Optional Reads | Required Outputs | Verification | Done Evidence | No Touch (default) |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| E0-S1 | docs_or_governance_task | `docs/implement_plan.md`; `docs/09_Execution_Governance/Open_Questions_and_Decision_Log.md` | `docs/09_Execution_Governance/Documentation_Templates_and_Owner_Checklists_V10.md` | `docs/09_Execution_Governance/Scope_Baseline_Signoff_V21.md` | `python scripts/verify_markdown_links.py`; `python scripts/check_docs_consistency.py` | Scope ambiguity = 0, deferred list signed, non-goals lock ro rang | `docs/README.md` tru khi AC yeu cau index update |
| E0-S2 | docs_or_governance_task | `docs/09_Execution_Governance/Open_Questions_and_Decision_Log.md`; `docs/implement_plan.md` | `docs/09_Execution_Governance/MVP_Readiness_Assessment.md` | Cap nhat `docs/09_Execution_Governance/Open_Questions_and_Decision_Log.md` (owner + due + impact cho open item) | `python scripts/check_docs_consistency.py` | Khong con blocker-level question o `TBD` | Governance README/index files tru khi can link moi |
| E0-S3 | docs_or_governance_task | `docs/09_Execution_Governance/Documentation_Templates_and_Owner_Checklists_V10.md`; `docs/implement_plan.md`; `docs/09_Execution_Governance/Open_Questions_and_Decision_Log.md` | `docs/09_Execution_Governance/RC_Evidence_Pack_Template.md` | Publish/update workflow tai `docs/09_Execution_Governance/Documentation_Templates_and_Owner_Checklists_V10.md` hoac tai lieu workflow chuan | `python scripts/verify_markdown_links.py`; `python scripts/check_docs_consistency.py` | Exception SLA <= 7 ngay + approval matrix dung policy | Product/API/FE docs khong lien quan governance |
| E0-S4 | code_task | `docs/04_API_Contracts/openapi.v2.1.full.yaml`; `docs/04_API_Contracts/jsonschema/README.md`; `docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md`; `scripts/check_docs_consistency.py` | `docs/09_Execution_Governance/Contract_Consistency_Checklist_V21.md` | CI/docs check config + consistency script/report artifact | `python scripts/check_docs_consistency.py`; CI required check evidence | Drift report auto-run PR, fail neu drift > 0 | Khong sua noi dung contract neu task chi la gate wiring |
| E1-S1 | code_task | `docs/07_Infrastructure_DevOps/Monorepo_Dependency_Matrix.md`; `docs/00_Getting_Started/Developer_Onboarding.md`; `docs/implement_plan.md` | `docs/07_Infrastructure_DevOps/Deployment.md` | Bootstrap/setup scripts + setup log tai docs hoac artifact path | Command setup 1 lenh tren profile 8GB | Workspace local setup 1 lenh thanh cong | Governance docs khong thuoc foundation |
| E1-S2 | code_task | `docs/04_API_Contracts/openapi.v2.1.full.yaml`; `docs/04_API_Contracts/jsonschema/README.md`; `docs/08_Testing_QA/JSON_Schema_Test_Recipe_V21.md` | `docs/09_Execution_Governance/Contract_Consistency_Checklist_V21.md` | Drift-check command/config + report artifact | Contract drift command + schema recipe validation | Diff count = 0 cho public endpoints tren CI per PR | Non-contract docs index |
| E1-S3 | code_task | `docs/implement_plan.md`; `scripts/run_checks.py`; `scripts/check_docs_consistency.py` | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | CI required checks wiring + branch protection evidence | lint/typecheck/test/contract/docs gates pass | Tat ca required checks mandatory truoc merge | Product narrative docs |
| E1-S4 | code_task | `docs/07_Infrastructure_DevOps/Stack_Risk_Register_MVP.md`; `docs/implement_plan.md`; `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | `docs/09_Execution_Governance/Launch_Rollback_and_Abort_Criteria.md` | Secret scan + SCA/license gate config/report + security artifact pointers | Security checks command suite | Khong con critical finding mo + artifact links attached trong issue/evidence pack | Governance sign-off docs |
| E1-S5 | docs_or_governance_task | `docs/implement_plan.md`; `docs/09_Execution_Governance/RC_Evidence_Pack_Template.md` | `scripts/check_rc_evidence_pack.py` | Convention doc + artifact metadata samples (`build_id`, `commit_sha`, `runtime_profile`) | Sample validation script/checklist | Moi gate artifact co du metadata | Khong thay doi SLA/gate threshold khong lien quan |

## Story Source Map (S2 - E2 + E3 core)

| Story ID | Task Type | Required Reads | Optional Reads | Required Outputs | Verification | Done Evidence | No Touch (default) |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| E2-S1 | code_task | `docs/03_Database_Design/Database_Schema.md`; `docs/03_Database_Design/Database_Physical_Schema_V21.md`; `docs/02_Architecture/Data_Flow_and_States.md`; `docs/implement_plan.md` | `docs/08_Testing_QA/Quality_Assurance.md` | Schema core + lifecycle constraints + immutable snapshot trigger evidence | DB invariant suite + lifecycle transition tests | `ARCHIVED` read-only; invalid transition bi reject | FE docs va launch docs |
| E2-S2 | code_task | `docs/03_Database_Design/Database_Schema.md`; `docs/02_Architecture/Data_Flow_and_States.md`; `docs/implement_plan.md` | `docs/08_Testing_QA/Quality_Assurance.md` | Single-active render job constraint + contention evidence | Concurrency/contention suite | Duplicate active job count = 0 tren contention suite | README/index docs khong lien quan |
| E2-S3 | code_task | `docs/03_Database_Design/Database_Schema.md`; `docs/04_API_Contracts/openapi.v2.1.full.yaml`; `docs/implement_plan.md` | `docs/03_Database_Design/Database_Physical_Schema_V21.md` | Idempotency schema/logic + conflict semantics evidence | Idempotency suite + contract negative cases | Same scope/hash replay cung `job_id`; same key diff hash -> `ERROR_IDEMPOTENCY_CONFLICT` | FE docs va governance index files |
| E2-S4 | code_task | `docs/03_Database_Design/Database_Schema.md`; `docs/02_Architecture/Data_Flow_and_States.md`; `docs/implement_plan.md` | `docs/08_Testing_QA/Quality_Assurance.md` | Stale-write guard persistence + test artifacts | Snapshot conflict tests | Patch stale bi reject; khong silent overwrite | OpenAPI narrative docs tru khi can contract update |
| E2-S5 | code_task | `docs/03_Database_Design/Database_Schema.md`; `docs/02_Architecture/System_Overview.md`; `docs/implement_plan.md` | `docs/07_Infrastructure_DevOps/Deployment.md` | Lease/reaper schema fields + migration evidence | DB checks + migration verification | Ownership metadata du de enforce reclaim policy | FE/UI docs |
| E2-S6 | docs_or_governance_task | `docs/03_Database_Design/Database_Physical_Schema_V21.md`; `docs/07_Infrastructure_DevOps/Deployment.md`; `docs/implement_plan.md` | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | Migration rollback/forward playbook + drill log | Rollback drill command log | Rollback thanh cong tren staging | API/FE contract docs khong lien quan |
| E2-S7 | docs_or_governance_task | `docs/03_Database_Design/Database_Schema.md`; `docs/07_Infrastructure_DevOps/Deployment.md`; `docs/implement_plan.md` | `docs/07_Infrastructure_DevOps/Stack_Risk_Register_MVP.md` | Retention/purge policy + verification logs | Retention verification checks | Purge khong pha audit/lifecycle pointers | Product roadmap docs |
| E2-S8 | code_task | `docs/03_Database_Design/Database_Physical_Schema_V21.md`; `docs/07_Infrastructure_DevOps/Deployment.md`; `docs/implement_plan.md` | `docs/07_Infrastructure_DevOps/Stack_Risk_Register_MVP.md` | Monitoring queries + alert config | Query health checks + alert config validation | Co nguong canh bao cho RC load | Governance sign-off docs |
| E2-S9 | code_task | `docs/03_Database_Design/Database_Schema.md`; `docs/02_Architecture/System_Overview.md`; `docs/implement_plan.md` | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | Traceability persistence + redaction-safe ingestion trail evidence | Ingestion trace report + redaction spot-check | Moi ingestion co `payload_hash` + pointer metadata; khong log raw payload plain text | FE docs va launch docs |
| E3-S1 | code_task | `docs/04_API_Contracts/openapi.v2.1.full.yaml`; `docs/04_API_Contracts/Schemas.md`; `docs/02_Architecture/Data_Flow_and_States.md` | `docs/04_API_Contracts/openapi.md` | `POST /v2/documents/parse` flow implementation + contract tests | API contract tests cho parse state flow | State transition parse dung contract; provider payload internal-only | Governance checklist docs |
| E3-S2 | code_task | `docs/04_API_Contracts/openapi.v2.1.full.yaml`; `docs/04_API_Contracts/Schemas.md`; `docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md`; `docs/implement_plan.md` | `docs/08_Testing_QA/Quality_Assurance.md` | `GET/PATCH /layout` conflict-safe payload + validator integration evidence | Snapshot conflict integration tests + schema checks | `ERROR_SNAPSHOT_CONFLICT` co `expectedSnapshotId`, `providedBaseSnapshotId`, `latestSnapshotId` | README/index docs tru khi can them link artifact |

## Story Source Map (S3 - E3 orchestration + E4-S1)

| Story ID | Task Type | Required Reads | Optional Reads | Required Outputs | Verification | Done Evidence | No Touch (default) |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| E3-S3 | code_task | `docs/04_API_Contracts/openapi.v2.1.full.yaml`; `docs/04_API_Contracts/Schemas.md`; `docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md` | `docs/04_API_Contracts/openapi.md` | `GET /blocks` canonical payload + editable boundary enforcement | Endpoint schema tests + contract examples | Chi `TEXT` editable; non-text read-only theo contract | Governance docs |
| E3-S4 | code_task | `docs/04_API_Contracts/openapi.v2.1.full.yaml`; `docs/02_Architecture/Data_Flow_and_States.md`; `docs/03_Database_Design/Database_Schema.md`; `docs/implement_plan.md` | `docs/08_Testing_QA/Quality_Assurance.md` | `POST /v2/render` idempotency + active-job guard + atomic lock snapshot evidence | Render lifecycle suite + race/idempotency tests | `ERROR_RENDER_ALREADY_IN_PROGRESS`; lock `DRAFT->LOCKED` atomic; stage 3/4 async queue only | FE presentation docs |
| E3-S5 | code_task | `docs/04_API_Contracts/openapi.v2.1.full.yaml`; `docs/04_API_Contracts/Schemas.md`; `docs/implement_plan.md` | `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | Safe `GET /v2/jobs/{jobId}` response model | Job status contract tests | Public payload khong lo lease token/retry traces | README/index docs |
| E3-S6 | code_task | `docs/04_API_Contracts/openapi.v2.1.full.yaml`; `docs/02_Architecture/System_Overview.md`; `docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md`; `docs/implement_plan.md` | `docs/07_Infrastructure_DevOps/Deployment.md` | Authn/authz + workspace isolation across all `/v2` handlers | Isolation tests + negative auth cases | Cross-workspace access bi reject | Non-security governance templates |
| E3-S7 | code_task | `docs/04_API_Contracts/openapi.v2.1.full.yaml`; `docs/04_API_Contracts/Schemas.md`; `docs/implement_plan.md` | `docs/07_Infrastructure_DevOps/Deployment.md` | Webhook callback contract + signing fields | Callback contract tests | Headers/payload dung spec | Unrelated FE docs |
| E3-S8 | code_task | `docs/04_API_Contracts/openapi.v2.1.full.yaml`; `docs/implement_plan.md`; `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` | `docs/07_Infrastructure_DevOps/Deployment.md` | Callback retry policy + DLQ semantics implementation | Callback retry tests | Exponential backoff + max attempts + DLQ stable | Product requirement narratives |
| E3-S9 | code_task | `docs/04_API_Contracts/openapi.v2.1.full.yaml`; `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md`; `docs/implement_plan.md` | `docs/04_API_Contracts/openapi.md` | Anti-replay contract semantics at API layer | Contract negative tests | Window 5 phut, skew +-90s khop D-004 | Database design docs |
| E3-S10 | code_task | `docs/04_API_Contracts/openapi.v2.1.full.yaml`; `docs/07_Infrastructure_DevOps/Deployment.md`; `docs/implement_plan.md` | `docs/09_Execution_Governance/Launch_Rollback_and_Abort_Criteria.md` | Rate-limit/quota guard for parse/render + canonical errors | Resilience tests + quota exceed tests | Vuot quota tra canonical error co auditability | Governance checklists khong lien quan |
| E3-S11 | code_task | `docs/04_API_Contracts/openapi.v2.1.full.yaml`; `docs/implement_plan.md`; `docs/04_API_Contracts/Schemas.md` | `docs/07_Infrastructure_DevOps/Deployment.md` | Request limit enforcement (`payload_size`, `max_page_count`, `timeout`) | Limit test suite | Vuot limit -> canonical errors, no heavy processing | FE UX docs |
| E3-S12 | code_task | `docs/04_API_Contracts/Schemas.md`; `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md`; `docs/implement_plan.md` | `docs/07_Infrastructure_DevOps/Stack_Risk_Register_MVP.md` | API audit log schema + sample events | Audit log schema tests + sample validation | Moi request release-critical co trace fields | OpenAPI endpoint behavior docs tru khi field contract doi |
| E3-S13 | code_task | `docs/04_API_Contracts/openapi.v2.1.full.yaml`; `docs/04_API_Contracts/V2_Migration_Notes.md`; `docs/implement_plan.md` | `docs/09_Execution_Governance/Launch_Rollback_and_Abort_Criteria.md` | Compatibility/deprecation headers policy + tests | Header integration tests | Backward safety policy duoc enforce | QA datasets docs |
| E3-S14 | code_task | `docs/04_API_Contracts/openapi.v2.1.full.yaml`; `docs/04_API_Contracts/Schemas.md`; `docs/02_Architecture/Data_Flow_and_States.md`; `docs/implement_plan.md` | `docs/07_Infrastructure_DevOps/Deployment.md` | `POST /v2/documents/upload-urls` contract implementation + auth/isolation evidence | Upload URL contract tests + negative MIME/size/auth cases | Presigned URL/object key/expiry/content-type constraints dung spec, co audit trace | Frontend component docs tru khi contract impact |
| E4-S1 | code_task | `docs/05_AI_Engines/Four_Stage_Pipeline_V2.md`; `docs/05_AI_Engines/Pipelines.md`; `docs/implement_plan.md`; `docs/08_Testing_QA/Quality_Assurance.md` | `docs/02_Architecture/MVP_Hardening_Decisions.md` | Provider adapter normalization + canonical validation errors | Adapter suite + deterministic normalization tests | Invalid payload/page dimensions map dung error codes; normalization orientation/format whitelist + safe resize/downsample | API governance indexes |

## Notes

- Map nay uu tien execution speed va traceability, khong thay the acceptance criteria trong beads.
- Neu beads AC thay doi, map phai cap nhat cung sprint.

## Verification Checklist (per update)

1. Link integrity: `python scripts/verify_markdown_links.py`.
2. Docs consistency: `python scripts/check_docs_consistency.py`.
3. Source-map coverage S0-S3: doi chieu story trong section `5.1.1 Target sprint` cua `docs/implement_plan.md` (S0..S3) voi danh sach story trong map nay. Stories S4-S8 ap dung `S4-S8 Extension Rules` o tren.
4. Signed artifact hygiene: grep governance docs, dam bao khong co placeholder trong tai lieu da danh dau `Signed`.
