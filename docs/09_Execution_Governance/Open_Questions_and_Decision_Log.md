# Open Questions and Decision Log V2.1

---

## Purpose

**Muc dich**: Gom cac cau hoi mo van hanh/ky thuat va log cac quyet dinh quan trong de tranh hidden assumptions trong qua trinh implementation MVP.

## Scope

**Pham vi**: Cac van de anh huong den gate release, benchmark protocol, capacity planning, rollback policy, va sign-off authority.

## Technical Decisions

**Quyet dinh ky thuat**:

1. Moi open question phai co owner, due date, impact neu chua dong.
2. Moi decision phai co rationale va links den artifacts lien quan.
3. Cac file core co `Open Questions: None` phai tham chieu file nay neu van con item open.

## Open Questions

**Cau hoi mo**: Cac muc o phan 1 ben duoi.

## Dependencies

**Phu thuoc**:

- [../implement_plan.md](../implement_plan.md)
- [Gate_Definitions_and_PassFail_Policy.md](Gate_Definitions_and_PassFail_Policy.md)
- [Performance_and_Capacity_Baseline_8GB.md](Performance_and_Capacity_Baseline_8GB.md)
- [Launch_Rollback_and_Abort_Criteria.md](Launch_Rollback_and_Abort_Criteria.md)
- [../07_Infrastructure_DevOps/Stack_Risk_Register_MVP.md](../07_Infrastructure_DevOps/Stack_Risk_Register_MVP.md)


---

## 1. Open questions tracker

| ID | Question | Owner | Due date | Impact if unresolved | Status |
| :-- | :-- | :-- | :-- | :-- | :-- |
| Q-01 | Nguong throughput MVP can dat la bao nhieu pages/min tren profile 8GB? | QA + SRE | 2026-03-03 | Khong dong gate capacity ro rang | Closed |
| Q-02 | Nguong queue max depth cho phep trong launch ramp-up la bao nhieu? | SRE | 2026-03-03 | Kho quyet dinh Hold vs Rollback | Closed |
| Q-03 | Cua so timestamp webhook anti-replay final (vi du 5p hay 10p)? | Security + API | 2026-03-03 | Risk false reject hoac replay bypass | Closed |
| Q-04 | RC sign-off authority cuoi cung khi co exception non-blocker? | Product Owner | 2026-03-03 | Tranh chap quyen phe duyet release | Closed |
| Q-05 | Muc do benchmark noise cho phep truoc khi coi la regression? | QA Lead | 2026-03-03 | Co the fail gate do dao dong ngau nhien | Closed |
| Q-06 | Timebox toi da cho Hold state truoc khi bat buoc rollback? | SRE + Product | 2026-03-03 | Launch response khong nhat quan | Closed |
| Q-07 | Muc incident rate canh bao som trong 48h stabilization la bao nhieu? | SRE | 2026-03-03 | Cham phan ung voi su co launch | Closed |

Blocker-level open question status (release legality): None in `TBD` state. Moi item deu co owner, due date, impact, va da duoc dong.

Quy tac dong item:

1. Co quyet dinh duoc ghi vao section 2.
2. Co cap nhat tai lieu lien quan.
3. Co owner xac nhan evidence.

---

## 2. Decision log

| Decision ID | Date | Decision | Rationale | Affected docs | Owner |
| :-- | :-- | :-- | :-- | :-- | :-- |
| D-001 | 2026-03-03 | Tao bo docs execution governance rieng trong `docs/09_Execution_Governance/` | Giam drift va bu tru khoang trong dinh luong gate/rollback | `implement_plan.md`, `docs/README.md` | Product + Eng Leads |
| D-002 | 2026-03-03 | Chot throughput MVP tren profile 8GB: `>= 4.0 pages/min` (median 3 runs; baseline calibration tren dataset `UI20+MANGA20+boundary`, RC capacity validation theo sample size gate `G-09`) | Dong gate capacity (`G-09`) theo nguong dinh luong nhat quan voi E2E p95 <= 15s | `Performance_and_Capacity_Baseline_8GB.md`, `Gate_Definitions_and_PassFail_Policy.md` | QA Lead + SRE Lead |
| D-003 | 2026-03-03 | Chot queue max depth launch ramp-up: `<= 40`; sau burst phai drain ve `<= 10` trong `10` phut | Tao trigger Hold/Rollback ro rang, tranh tranh cai launch ops | `Performance_and_Capacity_Baseline_8GB.md`, `Launch_Rollback_and_Abort_Criteria.md` | SRE Lead |
| D-004 | 2026-03-03 | Chot webhook anti-replay timestamp window: `5` phut, chap nhan clock skew `+-90s` | Can bang replay risk va false reject o moi truong da vung | `Launch_Rollback_and_Abort_Criteria.md`, `Gate_Definitions_and_PassFail_Policy.md` | Security Lead + API Lead |
| D-005 | 2026-03-03 | Chot authority exception non-blocker tai RC: Product Owner + QA Lead + Engineering Lead dong ky; neu lien quan security bat buoc them Security Lead | Loai bo ambiguity quyen phe duyet release exception | `implement_plan.md`, `RC_Evidence_Pack_Template.md`, `MVP_Readiness_Assessment.md` | Product Owner |
| D-006 | 2026-03-03 | Chot benchmark noise policy: run-to-run p95 variance <= `7%` la on dinh; `>7%` den `<=12%` yeu cau rerun full + note; `>12%` danh dau invalid run | Tranh fail/passing gate do dao dong ha tang khong duoc kiem soat | `Performance_and_Capacity_Baseline_8GB.md`, `MVP_Readiness_Assessment.md` | QA Lead |
| D-007 | 2026-03-03 | Chot Hold timebox toi da truoc rollback: `30` phut | Dong bo voi launch decision tree va giam MTTR | `Launch_Rollback_and_Abort_Criteria.md` | SRE Lead + Product Owner |
| D-008 | 2026-03-03 | Chot early-warning incident threshold trong 48h stabilization: canh bao khi `sev1+sev2 >= 3/giờ` hoac `failed_jobs_rate > 2%` trong cua so `15` phut | Kich hoat triage som truoc khi vuot nguong rollback | `Launch_Rollback_and_Abort_Criteria.md`, `MVP_Readiness_Assessment.md` | SRE Lead |
| D-009 | 2026-03-07 | Chot dependency modeling contract cho beads: enforce `blocked_by` la hard dependency; `unblocks` chi la derived traceability va sequencing view | Tranh over-constrain dependency graph, ngan cycle false-positive, giu release safety theo blocker thuc te | `implement_plan.md`, `Gate_Definitions_and_PassFail_Policy.md` | Product Owner + Engineering Lead + QA Lead |

Dependency exception note (linked D-009):

- Cap `E5-S6 -> E8-S2` duoc quan tri theo sequencing checkpoint + evidence (manifest audit linkage) thay vi hard dependency edge de tranh cycle trong beads DAG.

---

## 3. Review cadence

- Cap nhat open questions it nhat 2 lan/tuan trong giai doan M1-M4.
- Trong release week: cap nhat hang ngay truoc launch standup.
- Item qua han due date phai duoc escalate trong cuoc hop readiness tiep theo.
