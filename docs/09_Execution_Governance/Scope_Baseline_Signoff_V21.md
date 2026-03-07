# Scope Baseline Sign-off V2.1

---

## Purpose

**Muc dich**: Khoa pham vi MVP V2.1 cho dot release dau tien, loai bo ambiguity ve in-scope/out-of-scope, va xac nhan deferred list + non-goals da duoc ky duyet.

## Scope

**Pham vi**: Ap dung cho MVP domain `UI`, `MANGA`, release thresholds, va sprint commitment boundaries lien quan den E0-S1.

## Technical Decisions

**Quyet dinh ky thuat**:

1. Scope lock cho MVP chi gom 2 domain `UI` va `MANGA`.
2. Non-goals va deferred items duoc tach ro khoi sprint commitment.
3. Release thresholds theo decision baseline lock (D-002..D-008) la bat buoc cho Go/No-Go.

## Open Questions

**Cau hoi mo**: None. Cac open question governance blocker-level da duoc dong trong [Open_Questions_and_Decision_Log.md](Open_Questions_and_Decision_Log.md).

## Dependencies

**Phu thuoc**:

- [../implement_plan.md](../implement_plan.md)
- [../01_Product_Requirements/MVP_Scope_and_Roadmap.md](../01_Product_Requirements/MVP_Scope_and_Roadmap.md)
- [../01_Product_Requirements/PRD.md](../01_Product_Requirements/PRD.md)
- [Open_Questions_and_Decision_Log.md](Open_Questions_and_Decision_Log.md)
- [Gate_Definitions_and_PassFail_Policy.md](Gate_Definitions_and_PassFail_Policy.md)

---

## 1) Scope lock (MVP release baseline)

### In scope (locked)

1. Domain ho tro chinh thuc: `UI`, `MANGA`.
2. Public boundary: `/v2/` contracts cho parse-edit-render lifecycle.
3. Snapshot lifecycle bat buoc: `DRAFT -> LOCKED -> ARCHIVED`.
4. Reliability hardening MVP bat buoc:
   - idempotency scope (`workspace + endpoint + actor + request_hash`)
   - single-active-render-job/document (`PENDING|RUNNING`)
   - lease ownership/reclaim fencing
   - stale-write guard qua `baseSnapshotId`
   - memory safety guardrails tren CPU 8GB

### Non-goals (explicit lock)

1. Khong cam ket pixel-perfect consistency tren moi runtime/environment.
2. Khong bao phu full RTL/vertical/curved text trong release MVP.
3. Khong dua enterprise compliance full-scope vao critical path MVP.

---

## 2) Deferred list (signed)

Deferred Post-MVP (khong thuoc sprint commitment MVP):

1. Font classifier auto.
2. Deep model inpaint lam default.
3. Full RTL/vertical/curved text handling.
4. Full font/stroke/shadow fidelity automation.
5. Complex reading-order graph cho all mixed layouts.

Quy tac xu ly:

- Moi item deferred duoc track trong backlog post-MVP; khong duoc chen vao sprint commitment MVP neu khong co thay doi scope duoc phe duyet theo workflow E0-S3.

---

## 3) Release thresholds (locked)

### Product and quality thresholds

1. Mapping success: `100%` cho valid anchors.
2. E2E latency: `p95 < 15s/page` tren baseline CPU 8GB.
3. Overflow unresolved: `< 5%`.
4. Human acceptance: `> 85%`.
5. Readiness scorecard: `min >= 3.5/5`, `avg >= 4.2/5`.

### Governance decision thresholds (D-002..D-008)

1. Throughput baseline: `>= 4.0 pages/min` (8GB profile).
2. Queue max depth: `<= 40`; burst drain ve `<= 10` trong `10` phut.
3. Webhook anti-replay: window `5` phut, skew `+-90s`.
4. RC non-blocker exception authority: Product Owner + QA Lead + Engineering Lead (+ Security Lead neu lien quan security).
5. Benchmark noise policy:
   - `<= 7%`: stable
   - `>7%..<=12%`: pass with note + rerun full
   - `>12%`: invalid run
6. Hold timebox toi da truoc rollback: `30` phut.
7. Early warning 48h stabilization: `sev1+sev2 >= 3/gio` hoac `failed_jobs_rate > 2%` trong cua so `15` phut.

---

## 4) Sprint commitment boundary

1. Sprint S0/S1 commitment chi gom items `Mandatory for MVP` va cac story E0..E1 theo implement plan.
2. Non-goals + deferred list khong nam trong sprint commitment mac dinh.
3. Neu co de xuat dua deferred vao sprint, bat buoc co scope-change record, owner approval, impact assessment, va cap nhat docs lien quan truoc khi planning close.

---

## 5) Scope baseline sign-off

Trang thai sign-off: **Signed**

| Role | Owner | Decision | Date | Note |
| :-- | :-- | :-- | :-- | :-- |
| Product Owner | TCTri | Signed | 2026-03-06 | Scope lock va deferred list duoc phe duyet |
| QA Lead | QA Lead | Signed | 2026-03-07 | Xac nhan scope ambiguity = 0; non-goals/deferred lock ro rang |

Evidence references:

- Story AC source: `E0-S1` trong [../implement_plan.md](../implement_plan.md)
- Decision baseline lock: section `Decision baseline lock (2026-03-03)` trong [../implement_plan.md](../implement_plan.md)
- Open-question closure status: [Open_Questions_and_Decision_Log.md](Open_Questions_and_Decision_Log.md)
- Scope ambiguity check: `0` unresolved in-scope/out-of-scope items tai section 1-4 cua tai lieu nay.
