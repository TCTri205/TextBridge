# RC Evidence Pack Template V2.1

---

## Purpose

**Muc dich**: Chuan hoa bo evidence cho Release Candidate de dam bao quyet dinh Go/No-Go duoc dua tren du lieu day du, khong bo sot artifact quan trong.

## Scope

**Pham vi**: Tat ca artifact bat buoc lien quan den contract, docs consistency, QA Tier-1, benchmark, security, risk closure, va runbook readiness.

## Technical Decisions

**Quyet dinh ky thuat**:

1. RC evidence pack phai duoc version hoa theo release tag.
2. Moi artifact phai co owner va timestamp tao.
3. Artifact thieu => RC evidence status `Incomplete`.

## Governance References

- Open items anh huong RC completeness: [Open_Questions_and_Decision_Log.md](Open_Questions_and_Decision_Log.md)
- Gate/readiness/QA/risk references: [Gate_Definitions_and_PassFail_Policy.md](Gate_Definitions_and_PassFail_Policy.md), [MVP_Readiness_Assessment.md](MVP_Readiness_Assessment.md), [../08_Testing_QA/Quality_Assurance.md](../08_Testing_QA/Quality_Assurance.md), [../07_Infrastructure_DevOps/Stack_Risk_Register_MVP.md](../07_Infrastructure_DevOps/Stack_Risk_Register_MVP.md)
- Execution plan source: [../implement_plan.md](../implement_plan.md)


---

## 1. RC metadata

- Release tag:
- Commit SHA:
- Build ID:
- Date/time:
- Prepared by:
- Reviewers:

---

## 2. Mandatory artifact checklist

| Item | Required | Link/path | Owner | AI can prepare draft | Human approver | Status |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| Contract drift report (`openapi` vs impl) | Yes | `artifacts/rc/<release_tag>/contracts/contract_drift_report.md` | API Lead | Yes | API Lead | Pending |
| Docs consistency report | Yes | `artifacts/rc/<release_tag>/docs/docs_consistency_report.md` | Product/QA | Yes | Product Owner | Pending |
| Tier-1 test summary | Yes | `artifacts/rc/<release_tag>/qa/tier1_summary.md` | QA Lead | Yes | QA Lead | Pending |
| Benchmark report (stage p95 + E2E p95) | Yes | `artifacts/rc/<release_tag>/perf/benchmark_report_8gb.md` | QA + SRE | Yes | QA Lead + SRE Lead | Pending |
| API concurrency/capacity report | Yes | `artifacts/rc/<release_tag>/perf/api_capacity_report.md` | API + SRE | Yes | Backend Lead + SRE Lead | Pending |
| Deterministic manifest audit | Yes | `artifacts/rc/<release_tag>/ai/manifest_audit.md` | AI Lead | Yes | AI Lead | Pending |
| Risk closure sheet | Yes | `artifacts/rc/<release_tag>/risk/risk_closure_sheet.md` | Eng Leads | Yes | Product Owner + Eng Leads | Pending |
| Incident runbook pack + on-call checklist | Yes | `artifacts/rc/<release_tag>/ops/runbook_pack.md` | SRE Lead | Hybrid | SRE Lead | Pending |
| Security evidence (webhook anti-replay + log redaction) | Yes | `artifacts/rc/<release_tag>/security/security_checks.md` | Security Lead | Yes | Security Lead | Pending |
| Benchmark variance + soak stability report | Yes | `artifacts/rc/<release_tag>/perf/variance_soak_report.md` | QA + SRE | Yes | QA Lead + SRE Lead | Pending |
| Backup/restore + key rotation drill evidence | Yes | `artifacts/rc/<release_tag>/ops/drill_evidence.md` | SRE + Security | Hybrid | SRE Lead + Security Lead | Pending |
| Launch rehearsal minutes (Go/No-Go dry-run + rollback simulation) | Yes | `artifacts/rc/<release_tag>/governance/launch_rehearsal_minutes.md` | Product + SRE | Hybrid | Product Owner + SRE Lead | Pending |

Quy tac:

1. `Status=Done` chi khi co artifact that su va da review.
2. `Status=Blocked` phai co ly do va ETA.
3. Co bat ky item `Missing` => RC `Incomplete`.
4. Cot `AI can prepare draft` = `Yes` khong loai bo yeu cau human approver ky xac nhan.

---

## 3. Gate outcome summary

| Gate ID | Outcome | Evidence | Notes |
| :-- | :-- | :-- | :-- |
| G-01 | Pending | `artifacts/rc/<release_tag>/contracts/contract_drift_report.md` | Hard blocker |
| G-02 | Pending | `artifacts/rc/<release_tag>/docs/docs_consistency_report.md` | Hard blocker |
| G-03 | Pending | `artifacts/rc/<release_tag>/qa/db_invariants_report.md` | Hard blocker |
| G-04 | Pending | `artifacts/rc/<release_tag>/qa/idempotency_report.md` | Hard blocker |
| G-05 | Pending | `artifacts/rc/<release_tag>/perf/api_capacity_report.md` | Hard blocker |
| G-06 | Pending | `artifacts/rc/<release_tag>/qa/fe_conflict_report.md` | Hard blocker |
| G-07 | Pending | `artifacts/rc/<release_tag>/ai/determinism_report.md` | Hard blocker |
| G-08 | Pending | `artifacts/rc/<release_tag>/perf/benchmark_report_8gb.md` | Stage budgets |
| G-09 | Pending | `artifacts/rc/<release_tag>/perf/e2e_capacity_report.md` | Hard blocker |
| G-10 | Pending | `artifacts/rc/<release_tag>/qa/memory_pressure_report.md` | Reliability blocker |
| G-11 | Pending | `artifacts/rc/<release_tag>/security/webhook_security_report.md` | Security blocker |
| G-12 | Pending | `artifacts/rc/<release_tag>/security/log_redaction_report.md` | Security blocker |

---

## 4. Residual risk declaration

- Critical risks open:
- High risks open:
- Accepted exceptions (non-blocker only):
- Mitigation owner + due dates:

Neu con critical risk open khong co approved exception policy hop le -> Go/No-Go de xuat mac dinh la `No-Go`.

---

## 5. Final recommendation

- Proposed decision: `Go` / `Conditional Go` / `No-Go`
- Rationale:
- Required follow-up actions before/after launch:

## 6. AI vs manual review notes

- AI phu hop de tong hop artifact, trich xuat gate outcome, va phat hien drift/mismatch.
- Human review bat buoc cho final release recommendation, residual risk acceptance, va exception approval.
- Cac artifact lien quan production authority, rollback readiness, security sign-off, va on-call accountability khong duoc xem la hoan tat neu chi co AI draft.
