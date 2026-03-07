# Implementation Documentation DoR V1.0

---

## Purpose

**Muc dich**: Chot Definition of Ready (DoR) cho bo tai lieu truoc khi vao implementation, giam rui ro drift contracts, retry semantics sai, FE OOM, va van hanh khong nhat quan.

## Scope

**Pham vi**: Ap dung cho cac tai lieu MVP V2.1 lien quan den Architecture, DB, API, Queue/Webhook, FE strategy, Security, QA, SRE va release governance.

## Technical Decisions

**Quyet dinh ky thuat**:

1. Tat ca muc `P0` bat buoc `Pass` truoc kickoff implementation.
2. Muc `P1` duoc phep mo neu da co owner + due date + rollback-safe fallback.
3. Moi thay doi contract phai co traceability: architecture <-> schema/openapi <-> qa/gates.

## Governance References

- Open questions va decision tracking: [Open_Questions_and_Decision_Log.md](Open_Questions_and_Decision_Log.md)
- Gate policy va readiness baseline: [Gate_Definitions_and_PassFail_Policy.md](Gate_Definitions_and_PassFail_Policy.md), [MVP_Readiness_Assessment.md](MVP_Readiness_Assessment.md)
- Nguon contract/execution canonical: [../implement_plan.md](../implement_plan.md), [../04_API_Contracts/openapi.md](../04_API_Contracts/openapi.md), [../08_Testing_QA/Quality_Assurance.md](../08_Testing_QA/Quality_Assurance.md)


---

## 1. Execution plan to complete documentation (10 working days)

| Day | Focus | Owners | Output artifact |
| :-- | :-- | :-- | :-- |
| D1 | Scope lock + ownership lock + review calendar | Product Owner + Eng Lead | Backlog docs list + owner matrix + review slots |
| D2-D3 | P0 hardening for DB/API/Queue/Webhook/DLQ | API Lead + DBA Lead + SRE Lead | Contract freeze draft v1 |
| D4 | FE large-document + anchor guardrails deep spec | Frontend Lead + QA Lead | FE behavior matrix + performance guardrails |
| D5 | Security hardening for webhook signatures | Security Lead + API Lead | HMAC, anti-replay, key rotation spec |
| D6 | Observability + SLO + runbook linkage | SRE Lead | Metrics/alerts/runbook matrix |
| D7 | Test strategy closure (contract/integration/load/e2e/chaos) | QA Lead | Test matrix + exit criteria |
| D8 | Cross-functional review pass | All leads | Gap list P0/P1/P2 + owner + due date |
| D9 | P0 closure + docs baseline freeze | Owners by domain | Documentation Baseline `v1.0` |
| D10 | Go/No-Go for implementation | Product + QA + Eng + SRE | Signed DoR record |

---

## 2. P0 checklist (must pass before coding)

### 2.1 Contract and versioning

1. Queue schema freeze: `event_type`, `event_version`, `claim_version`, `event_id`, `occurred_at`.
2. Version compatibility rules documented for producer/consumer.
3. API boundary behavior fixed for pagination and validation failures.

### 2.2 Idempotency and ordering

1. Idempotency key strategy fixed for worker and webhook flows.
2. Dedup TTL/constraints documented and testable.
3. Out-of-order and replay handling explicitly defined.

### 2.3 Webhook retry and security

1. Retry profile fixed: exponential backoff + jitter + max attempts.
2. Retryable/non-retryable status matrix documented.
3. Signature policy fixed: canonical string, header, skew window, rotation.

### 2.4 DLQ governance

1. DLQ ownership and re-drive authority documented.
2. Poison-message rule and anti-loop protection documented.
3. DLQ operations require auditable runbook steps.

### 2.5 Database and retention

1. FK + `ON DELETE` matrix complete and rationale recorded.
2. Query indexes for scheduler/audit hot paths are documented.
3. Retention and redaction policy fixed for deliveries/attempts/logs.

### 2.6 Frontend large-document safety

1. Page-windowing and node virtualization thresholds are defined.
2. Degraded mode trigger and disabled features are explicit.
3. Anchor deletion guardrails (atomic token/preflight/fix suggestion) are complete.

### 2.7 Observability and QA

1. SLO + metrics + alerts have thresholds and owners.
2. Test strategy covers contract/integration/e2e/load/chaos.
3. Evidence format for gates is agreed and referenced.

---

## 3. P1 checklist (can remain open with owner and due date)

1. Advanced dashboards and long-term KPI trend visualizations.
2. Auto re-drive tooling UX for DLQ (if runbook manual path is ready).
3. Extra benchmark datasets beyond MVP domain baseline.

---

## 4. Owner-specific documentation tasks

| Owner | Mandatory updates | Review partner | Exit condition |
| :-- | :-- | :-- | :-- |
| API Lead | Queue contract, webhook semantics, pagination boundary rules | QA Lead | Contract tests green + no drift in openapi/schema |
| DBA Lead | Delivery/attempt schema, indexes, FK/ON DELETE, retention | SRE Lead | Migration review passed + retention policy signed |
| Frontend Lead | Virtualization/windowing/degraded mode/anchor guardrails | QA Lead | FE behavior matrix approved + e2e cases mapped |
| SRE Lead | Retry profile pinning, DLQ runbook, SLO/alerts | API Lead | Alert thresholds approved + drill checklist ready |
| Security Lead | Signature/HMAC policy, anti-replay, key rotation | API Lead | Security checklist signed + redaction policy verified |
| QA Lead | Test matrix + gate evidence mapping | Product Owner | Gate evidence template complete |
| Product Owner | Scope lock + exception policy + Go/No-Go protocol | Eng Lead | Governance docs approved and linked |

---

## 5. Definition of Done for documentation baseline

1. Tat ca muc P0 co trang thai `Pass`.
2. Khong con blocker-level open question o trang thai `Open`.
3. Moi tai lieu core co owner, version, updated date, va dependency links.
4. Cross-check consistency `state/error/warning/anchor/KPI` khong co drift.
5. Gate evidence links co the truy vet den `commit SHA`, `build id`, `dataset version`, `runtime profile`.

Neu mot dieu kien tren chua dat, baseline duoc xem la `Not Ready` cho implementation kickoff.

---

## 6. Go/No-Go quick record template

| Item | Status | Evidence | Owner |
| :-- | :-- | :-- | :-- |
| P0 checklist | Pass/Fail | link | Product Owner |
| Gate blockers | Pass/Fail | link | QA Lead |
| Residual risks | Green/Amber/Red | link | SRE Lead |
| Exception approvals | Complete/Missing | link | Product Owner |
| Final decision | Go/No-Go | minutes link | Product + QA + Eng |
