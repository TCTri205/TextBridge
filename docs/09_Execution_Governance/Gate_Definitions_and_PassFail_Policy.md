# Gate Definitions and Pass/Fail Policy V2.1

---

## Purpose

**Muc dich**: Dinh nghia pass/fail policy dinh luong cho tung gate quan trong cua MVP de tranh cach hieu khac nhau giua cac team va giam rui ro tranh cai o cuoc hop Go/No-Go.

## Scope

**Pham vi**: Ap dung cho shift-left gates, Tier-1 release blockers, benchmark gates, security gates, va docs/contract consistency gates.

## Technical Decisions

**Quyet dinh ky thuat**:

1. Moi gate phai co `Metric`, `Threshold`, `Sample Size`, `Run Policy`, `Owner`, `Evidence`.
2. Flaky policy duoc dinh nghia ro: gate khong dat sau 1 lan rerun thi fail.
3. Khong dung retry de che dau regression he thong.
4. Moi gate phai duoc gan ro `Execution Mode`: `AI`, `Hybrid`, hoac `Manual`.

## Governance References

- Open questions va threshold tuning sau launch: [Open_Questions_and_Decision_Log.md](Open_Questions_and_Decision_Log.md)
- Nguon implementation/QA/contract can doi chieu: [../implement_plan.md](../implement_plan.md), [../08_Testing_QA/Quality_Assurance.md](../08_Testing_QA/Quality_Assurance.md), [../04_API_Contracts/openapi.md](../04_API_Contracts/openapi.md), [../04_API_Contracts/Enums_and_Error_Registry.md](../04_API_Contracts/Enums_and_Error_Registry.md)
- Capacity baseline reference: [Performance_and_Capacity_Baseline_8GB.md](Performance_and_Capacity_Baseline_8GB.md)


---

## 1. Universal gate rules

1. `Pass`: metric dat nguong tren du sample size, theo dung run policy.
2. `Fail`: metric khong dat, hoac thieu evidence, hoac vi pham test protocol.
3. `Blocked`: dependency gate o phase truoc chua pass.
4. Moi gate chi cho phep `1` lan rerun khi co ly do ha tang ro rang (khong ap dung cho bug logic).
5. Neu ket qua rerun van fail -> gate status la `Fail`.

Dependency governance bo sung (beads execution):

6. Source of truth cho execution dependency la cột `blocked_by` trong dependency matrix cua `implement_plan.md`.
7. Cot `unblocks` la thong tin dan xuat cho traceability/planning; khong bat buoc encode thanh hard dependency neu gay cycle.
8. Dependency audit chi duoc fail khi thieu `blocked_by` hoac co cycle trong dependency graph; lech `unblocks` chi danh dau informational va bat buoc co sequencing note/evidence.

---

## 2. Gate definition matrix

| Gate ID | Gate | Metric | Threshold | Sample size | Run policy | Owner | Evidence | Execution mode | Human sign-off required |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| G-01 | Contract drift | Diff count | `0` drift | 100% public endpoints | CI per PR + RC full run | API Lead | Contract diff report | AI | API Lead |
| G-02 | Docs consistency | Drift count state/error/warning/anchor/KPI | `0` drift | All canonical docs touched in release | CI per PR + RC full run | Product + QA | Docs consistency report | AI | Product Owner |
| G-03 | DB invariants | Invalid state transition count | `0` | Full invariant suite | Per merge to main + RC | DBA | DB invariant test report | Hybrid | DBA Lead |
| G-04 | Idempotency semantics | Replay/conflict mismatch | `0` | >= 200 mixed requests | RC + load run | API Lead | Idempotency suite report | Hybrid | API Lead |
| G-05 | Single active render job | Duplicate active jobs/document | `0` | >= 100 contention scenarios | RC + load run | Backend + DBA | Concurrency report | Hybrid | Backend Lead + DBA Lead |
| G-06 | Snapshot conflict safety | Silent overwrite incidents | `0` | >= 50 multi-tab scenarios | RC | FE + API | FE integration report | Hybrid | Frontend Lead |
| G-07 | Determinism semantic | `determinism_regression_count` | `0` | Full golden set | RC full run | AI Lead | Determinism report + manifest audit | AI | AI Lead |
| G-08 | Stage budgets | Stage p95 per policy | Dat tat ca nguong | >= 3 consecutive benchmark runs | RC | AI + QA | Benchmark report | AI | QA Lead |
| G-09 | E2E and capacity | End-to-end latency + throughput + queue envelope | `E2E p95 <= 15s`; `throughput >= 4.0 pages/min`; `queue max depth <= 40` va drain `<= 10` trong `10` phut sau burst | >= 200 pages, 2 domains | RC + pre-launch canary | QA + SRE | E2E benchmark + capacity report | Hybrid | QA Lead + SRE Lead |
| G-10 | Memory safety | OOM infinite retry count | `0` | High-density fixtures + stress cases | RC | AI/Ops | Memory pressure report | Hybrid | AI Lead + SRE Lead |
| G-11 | Webhook security | Signature/replay bypass count | `0` (anti-replay window `5` phut, clock skew `+-90s`) | Full callback negative suite | RC | Security/API | Security test report | Hybrid | Security Lead |
| G-12 | Log redaction | Raw provider payload leak count | `0` | Log scan across RC workloads | RC | Security/Ops | Redaction audit | AI | Security Lead |

---

## 3. Flaky and rerun policy

1. Flaky chi duoc gan nhan neu co bang chung ha tang (node timeout, CI outage, infra transient).
2. Flaky candidate phai rerun full test case, khong rerun selective assertion.
3. Neu rerun pass: gate tam thoi `Pass with note`, can tao action item triage trong 24h.
4. Neu rerun fail: gate `Fail` va chuyen `No-Go` neu la release blocker.

Benchmark variance guidance bo sung:

5. Run-to-run p95 variance `<= 7%`: ket qua hop le.
6. Variance `> 7%` den `<= 12%`: cho phep `Pass with note` neu rerun full va co action item triage.
7. Variance `> 12%`: run khong hop le, bat buoc chay lai full benchmark.

Operational enforcement notes bo sung:

8. G-10 chi duoc xem la Pass neu co bang chung soft circuit breaker near-OOM (pause-consume + graceful recycle) hoat dong dung policy.
9. G-09/G-10 artifacts phai kem bang chung polling backpressure contract (`Retry-After`) khong bi client vi pham.

---

## 4. Exception policy

Chi cho phep exception voi gate khong phai hard blocker, va bat buoc:

1. Co owner ro rang.
2. Co due date fix <= 7 ngay.
3. Co guardrail van hanh tam thoi.
4. Duoc Product Owner + Engineering Lead + QA Lead dong ky.
5. Neu exception lien quan security/webhook/redaction, bat buoc co them Security Lead dong ky.

Hard blockers khong duoc exception:

- Mapping integrity cho valid anchors.
- Contract/docs drift.
- DB invariants va lifecycle transitions (`G-03`) fail.
- Determinism semantic regression.
- E2E p95 tren 8GB baseline.
- Race/lease/idempotency lifecycle correctness.
- Snapshot conflict safety (`G-06`) fail hoac co silent overwrite.
- Webhook security gate (`G-11`) fail hoac bi bypass.
- Log redaction/PII protection gate (`G-12`) fail (raw provider payload leak count > 0).

---

## 5. Automation boundary guidance

1. `AI`: AI duoc phep tu dong chay, tong hop ket qua, va tao artifact draft; bat buoc co human sign-off truoc release use.
2. `Hybrid`: AI chay test/phan tich, con nguoi review edge cases, xac nhan semantics va phe duyet ket qua.
3. `Manual`: bat buoc thao tac boi con nguoi do tinh chat rui ro cao (production authority, security authority, release decision).
4. Khong gate nao duoc xem la `Pass` hop le neu thieu cot `Human sign-off required`.
