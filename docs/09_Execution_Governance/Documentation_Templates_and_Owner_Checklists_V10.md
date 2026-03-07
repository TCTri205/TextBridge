# Documentation Templates and Owner Checklists V1.0

---

## Purpose

**Muc dich**: Cung cap checklist tac nghiep theo owner va bo template dien nhanh de cap nhat tai lieu MVP V2.1 nhat quan truoc implementation.

## Scope

**Pham vi**: Ap dung cho cac tai lieu core trong `docs/` lien quan architecture, DB, contracts, FE, infra, QA, va governance.

## Technical Decisions

**Quyet dinh ky thuat**:

1. Moi owner phai co checklist bat buoc va output artifact ro rang.
2. Moi tai lieu core dung mot khung template thong nhat de giam drift.
3. P0 items phai dong truoc implementation kickoff, P1 cho phep theo doi co owner.

## Governance References

- Open questions va decision tracking: [Open_Questions_and_Decision_Log.md](Open_Questions_and_Decision_Log.md)
- DoR va gate baseline: [Implementation_Documentation_DoR_V10.md](Implementation_Documentation_DoR_V10.md), [Gate_Definitions_and_PassFail_Policy.md](Gate_Definitions_and_PassFail_Policy.md), [MVP_Readiness_Assessment.md](MVP_Readiness_Assessment.md)
- Nguon contract ky thuat can doi chieu: [../04_API_Contracts/openapi.md](../04_API_Contracts/openapi.md), [../03_Database_Design/Database_Schema.md](../03_Database_Design/Database_Schema.md), [../06_Frontend_Design/Component_Architecture.md](../06_Frontend_Design/Component_Architecture.md)


---

## 1. Owner execution checklists

### 1.1 API Lead checklist

1. Freeze queue/webhook payload contract fields and version rules.
2. Define idempotency semantics and out-of-order behavior.
3. Lock pagination boundary rules (`pageStart`, `pageEnd`, `pageSize`).
4. Ensure OpenAPI and schema examples are aligned.
5. Output: contract pack links + contract test list.

### 1.2 DBA Lead checklist

1. Finalize `webhook_deliveries` and `webhook_delivery_attempts` schema details.
2. Verify FK and `ON DELETE` matrix rationale (`RESTRICT` vs `CASCADE`).
3. Document index strategy for scheduler/audit hot paths.
4. Document retention and redaction policy for audit payloads.
5. Output: migration review note + retention approval note.

### 1.3 Frontend Lead checklist

1. Finalize page-windowing and node virtualization strategy.
2. Finalize degraded mode trigger and exact feature downgrades.
3. Finalize anchor deletion guardrails (atomic token + preflight + fix suggestion).
4. Map UX states to API error/status behaviors.
5. Output: FE behavior matrix + e2e scenario map.

### 1.4 SRE Lead checklist

1. Lock retry profile and environment pinning policy.
2. Finalize DLQ runbook (ownership, re-drive, anti-poison loop).
3. Finalize SLO and alert thresholds with escalation paths.
4. Ensure correlation ID policy across API -> queue -> worker -> webhook.
5. Output: runbook links + alert catalog.

### 1.5 Security Lead checklist

1. Finalize HMAC signature contract and canonical string policy.
2. Finalize anti-replay window and clock skew policy.
3. Finalize key rotation and emergency revoke workflow.
4. Verify redaction policy for logs and attempt payloads.
5. Output: security sign-off checklist.

### 1.6 QA Lead checklist

1. Lock test matrix: contract, integration, e2e, load, chaos.
2. Map every P0 requirement to evidence artifact.
3. Define pass/fail and rerun criteria.
4. Define release evidence pack minimum completeness.
5. Output: gate evidence matrix + readiness scoring input.

### 1.7 Product Owner checklist

1. Lock MVP scope and explicit non-goals.
2. Lock exception approval flow and SLA.
3. Ensure owners/due dates for all P1 and residual risks.
4. Finalize Go/No-Go meeting protocol and signers.
5. Output: signed governance baseline note.

### 1.8 Sign-off, exception, and escalation workflow (E0-S3)

#### Scope and trigger

1. Scope ap dung cho governance artifacts co impact den RC/Go-No-Go readiness.
2. Trigger khi co gate ket qua `Fail`, `Pass with note`, hoac can xin exception non-blocker.

#### Approval matrix (policy-locked)

| Case | Required approvers | SLA |
| :-- | :-- | :-- |
| Standard sign-off (khong exception) | Product Owner + QA Lead + Engineering Lead | <= 2 ngay lam viec |
| Non-blocker exception | Product Owner + QA Lead + Engineering Lead | <= 7 ngay |
| Security-related exception | Product Owner + QA Lead + Engineering Lead + Security Lead | <= 7 ngay |
| Hard blocker gate fail | Exception khong duoc phep; chuyen `No-Go` cho den khi gate pass | N/A |

#### Operational workflow

1. Owner mo issue comment/evidence note gom: gate id, impact, rollback guardrail tam thoi, due date, accountable owner.
2. QA Lead xac nhan evidence completeness va traceability den RC artifact.
3. Engineering Lead danh gia feasibility, risk envelope, va implementation/recovery plan.
4. Product Owner ra ket luan `Approve/Reject` theo matrix; Security Lead bat buoc ky neu lien quan security.
5. Cap nhat quyet dinh vao `Open_Questions_and_Decision_Log.md` neu co thay doi policy/authority baseline.
6. Qua SLA ma chua du chu ky -> auto escalate sang readiness meeting tiep theo va tam dat trang thai `Blocked`.

#### Escalation path

1. T+1 ngay qua han (standard sign-off) hoac T+3 ngay qua han (exception): escalate owner-level trong standup readiness.
2. T+5 ngay qua han: bat buoc dua vao release governance agenda voi recommendation `No-Go` mac dinh neu con blocker.
3. Moi escalation phai co timestamp, nguoi chiu trach nhiem tiep nhan, va ETA cap nhat.

#### Required evidence bundle

1. Link gate report (`docs consistency`, `contract drift`, hoac gate lien quan).
2. Impact statement (pham vi user/system, severity, rollback posture).
3. Mitigation/guardrail ke hoach va due date fix.
4. Chu ky approver theo matrix va thoi diem phe duyet.

---

## 2. Universal core-document template

Su dung cho moi tai lieu core moi hoac khi refactor tai lieu cu:

```md
# <Document Title>

## Purpose
**Muc dich**: ...
*Purpose: ...*

## Scope
**Pham vi**: ...
*Scope: ...*

## Technical Decisions
**Quyet dinh ky thuat**:
1. ...
2. ...
*Technical Decisions: ...*

## Open Questions
**Cau hoi mo**: ...
*Open Questions: ...*

## Dependencies
**Phu thuoc**:
- ...
*Dependencies: ...*

---

## Owner
## Reviewers
## Version
## Last Updated

## Main Flow
## Edge Cases
## Error Handling
## Observability
## Security
## Decision Log
## Change Log
```

---

## 3. Specialized fill-in templates

### 3.1 Queue and event contract template

```md
## Message Schema
- event_type:
- event_version:
- claim_version:
- event_id:
- occurred_at:

## Compatibility Rules
- Backward compatibility:
- Forward compatibility:

## Idempotency and Ordering
- Idempotency key:
- Dedup TTL:
- Out-of-order handling:

## Retry and DLQ
- Retry profile:
- DLQ ownership:
- Re-drive policy:
```

### 3.2 Webhook retry and security template

```md
## Delivery Lifecycle
- Scheduled:
- Delivering:
- Delivered:
- Dead-lettered:

## Retry Matrix
- Retryable HTTP:
- Non-retryable HTTP:
- Max attempts:

## Signature Policy
- Header:
- Canonical payload:
- Algo:
- Clock skew:
- Key rotation:
```

### 3.3 API pagination boundary template

```md
## Query Params
- pageStart:
- pageEnd:
- pageSize:

## Validation Rules
- defaults:
- max values:
- out-of-range behavior:

## Response Metadata
- totalPages:
- loadedPageRange:

## Errors
- 400:
- 422:
```

### 3.4 FE large-document strategy template

```md
## Rendering Strategy
- Canvas windowing:
- Editor virtualization:

## Degraded Mode
- Trigger threshold:
- Disabled heavy features:
- Preserved critical interactions:

## Anchor Guardrails
- Atomic token behavior:
- Preflight validator behavior:
- Fix suggestions:

## Performance Budget
- Memory cap:
- Long-task threshold:
- FPS floor:
```

---

## 4. Documentation quality gate checklist (30-minute review)

1. Contract field names and semantics are consistent across architecture/openapi/schema.
2. State/error/warning/anchor terms are consistent with canonical registry.
3. Retry and DLQ semantics do not conflict with terminal outcome semantics.
4. FK/retention/redaction rules are explicit and auditable.
5. FE degraded mode and large-document thresholds are measurable.
6. Test evidence mapping exists for all P0 requirements.
7. Every open item has owner, due date, and impact statement.
