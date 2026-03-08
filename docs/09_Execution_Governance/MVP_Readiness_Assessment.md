# MVP Readiness Assessment V2.1

---

## Purpose

**Muc dich**: Cung cap danh gia readiness co cau truc cho MVP V2.1, bao gom muc do hoan thien theo phase, risk posture, va dieu kien Go/No-Go de tranh release khi con khoang trong quan trong.

## Scope

**Pham vi**: Danh gia toan bo implementation plan V2.1 va cac gate lien quan den contract, data invariants, worker determinism, frontend safety, reliability, security, benchmark, va release governance.

## Technical Decisions

**Quyet dinh ky thuat**:

1. Danh gia readiness theo 3 lop: `Readiness Score`, `Gate Status`, `Residual Risk`.
2. Khong duoc ket luan Go neu bat ky hard blocker nao fail.
3. Dung cung nguon canonical voi QA, Risk Register, va API Contracts de tranh drift danh gia.

## Governance References

- Open questions va decision tracking: [Open_Questions_and_Decision_Log.md](Open_Questions_and_Decision_Log.md)
- Plan, QA, risk va gate baseline: [../implement_plan.md](../implement_plan.md), [../08_Testing_QA/Quality_Assurance.md](../08_Testing_QA/Quality_Assurance.md), [../07_Infrastructure_DevOps/Stack_Risk_Register_MVP.md](../07_Infrastructure_DevOps/Stack_Risk_Register_MVP.md), [Gate_Definitions_and_PassFail_Policy.md](Gate_Definitions_and_PassFail_Policy.md)
- Capacity/launch references: [Performance_and_Capacity_Baseline_8GB.md](Performance_and_Capacity_Baseline_8GB.md), [Launch_Rollback_and_Abort_Criteria.md](Launch_Rollback_and_Abort_Criteria.md)


---

## 1. Readiness scoring model

Tong diem readiness duoc tinh theo 5 tru cot, moi tru cot thang 5:

1. Contract and data safety.
2. Worker determinism and rendering safety.
3. Frontend conflict safety and usability guardrails.
4. Reliability, security, and observability.
5. Release governance and evidence completeness.

Quy tac ket luan:

- `No-Go` neu co hard blocker fail (bat ke diem trung binh).
- `Conditional Go` neu khong co hard blocker fail, diem trung binh >= 4.2, nhung con `High` residual risks da co guardrail.
- `Go` neu khong co hard blocker fail, diem trung binh >= 4.2, va khong con `Critical`/`High` risk chua co owner + due date.

### 1.1 Scorecard rubric lock (1..5) cho moi tru cot

Tham chieu de giu nhat quan implementation-plan va RC evidence:

- [../implement_plan.md](../implement_plan.md)
- [Gate_Definitions_and_PassFail_Policy.md](Gate_Definitions_and_PassFail_Policy.md)
- [RC_Evidence_Pack_Template.md](RC_Evidence_Pack_Template.md)

Moc diem ap dung cho tat ca 5 tru cot:

- Quy uoc cham diem: cho phep buoc `0.5` tren thang `1..5` de phan anh muc readiness trung gian nhung van giu gate discipline.

- Diem `5`: Tat ca gate lien quan tru cot `Pass`, khong con high risk open, evidence day du va du human sign-off.
- Diem `4`: Tat ca hard-blocker gate lien quan tru cot `Pass`; co toi da 1 non-blocker `Pass with note` da co action item <= 7 ngay.
- Diem `3`: Khong co hard-blocker fail nhung con >= 1 high risk `Amber` da co owner + due date + guardrail tam thoi.
- Diem `2`: Co gate `Blocked` hoac evidence critical thieu, chua du dieu kien RC release decision.
- Diem `1`: Co hard-blocker fail hoac co bypass governance/security.

### 1.2 Scoring formula va validity rule

Cong thuc tinh diem readiness:

1. `pillar_scores = [p1, p2, p3, p4, p5]`.
2. `min_score = min(pillar_scores)`.
3. `avg_score = round(sum(pillar_scores) / 5, 2)`.

Nguong scorecard release:

1. `min_score >= 3.5`.
2. `avg_score >= 4.2`.

Rule invalid (khong duoc override quyet dinh gate):

- Neu bat ky tru cot co diem < 3 vi ly do hard-blocker gate fail thi scorecard khong hop le de de xuat `Go`.
- Scorecard chi hop le khi gate evidence co du `commit SHA`, `build id`, `dataset version`, `runtime profile version` va du human sign-off theo gate policy.

---

## 2. Current readiness checkpoint template

Cap nhat theo moi milestone `M1..M5`:

| Milestone | Scope | Gate status | Residual risk status | Readiness score | Decision |
| :-- | :-- | :-- | :-- | :-- | :-- |
| M1 | Foundation + DB invariants | Planned: `G-01..G-05` must Pass | Expected `Amber -> Green` after migration/invariant evidence | Target >= 3.8/5 | Not started |
| M2 | Thin vertical slice | Planned: `G-01`, `G-06` + contract/auth evidence must Pass | Expected `Amber` while worker/FE coverage con mo rong | Target >= 4.0/5 | Not started |
| M3 | Full worker + FE safety | Planned: `G-06`, `G-07`, `G-10` prep evidence | Expected `Amber -> Green` neu deterministic/render safety on dinh | Target >= 4.1/5 | Not started |
| M4 | Hardening + Tier-1 | Planned: `G-07..G-12` must Pass | Expected `Green` neu soak/benchmark/security drills xanh | Target >= 4.2/5 | Not started |
| M5 | Launch + stabilization | Planned: all hard blockers Pass + launch rehearsal complete | Expected `Green` voi residual risks da co owner/due date | Target >= 4.2/5 | Pending evidence |

Huong dan cap nhat:

- `Gate status`: Pass/Fail/Blocked theo [Gate_Definitions_and_PassFail_Policy.md](Gate_Definitions_and_PassFail_Policy.md).
- `Residual risk status`: can doi chieu [../07_Infrastructure_DevOps/Stack_Risk_Register_MVP.md](../07_Infrastructure_DevOps/Stack_Risk_Register_MVP.md).
- `Readiness score`: trung binh 5 tru cot o muc 1.

---

## 3. Risk heatmap policy

Phan loai residual risk tai thoi diem RC:

- `Red`: Critical risk chua dong, hoac High risk khong co mitigation da verify.
- `Amber`: High risk da co mitigation nhung chua du evidence benchmark/soak.
- `Green`: Risk da dong voi evidence ro rang va owner xac nhan.

Khong duoc chuyen phase neu con `Red` khong co exception duoc Product Owner va Engineering Lead ky duyet.

---

## 4. Mandatory evidence for readiness decision

Moi danh gia readiness phai dinh kem toi thieu:

1. Tier-1 gate reports.
2. Contract drift report va docs consistency report.
3. Performance/capacity baseline delta report.
4. Deterministic manifest completeness audit.
5. Security checks (webhook anti-replay, log redaction).
6. Risk closure sheet cap nhat.
7. Benchmark variance + soak stability report.
8. Launch rehearsal minutes (Go/No-Go dry-run + rollback simulation).

Neu thieu bat ky artifact nao o tren, readiness record bi xem la `incomplete` va khong hop le cho Go/No-Go.

---

## 5. Review cadence and ownership

- Weekly readiness review tu M1 den M4.
- Daily launch readiness review trong release week.
- Owners:
  - Product Owner: release scope lock va final decision.
  - QA Lead: gate evidence integrity.
  - DevOps/SRE: runtime + rollback readiness.
  - API/AI/Frontend leads: domain-specific closure.

Readiness operating rules bo sung:

1. Moi readiness record bat buoc ghi kem `commit SHA`, `build id`, `dataset version`, `runtime profile version`.
2. Khong hop le neu con open question blocker-level chua `Closed` hoac exception chua du chu ky.
3. Non-blocker exception tai RC chi hop le khi co dong ky cua Product Owner + QA Lead + Engineering Lead; neu lien quan security phai co them Security Lead.
