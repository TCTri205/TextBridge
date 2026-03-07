# Launch Rollback and Abort Criteria V2.1

---

## Purpose

**Muc dich**: Dinh nghia trigger rollback/abort ro rang trong launch window de giam MTTR, tranh tranh cai trong incident, va bao ve do an toan release.

## Scope

**Pham vi**: Ap dung cho rollout MVP V2.1, bao gom canary, ramp-up, full rollout, va 48h stabilization window sau launch.

## Technical Decisions

**Quyet dinh ky thuat**:

1. Dung decision tree 3 muc: Continue, Hold, Rollback.
2. Moi trigger rollback phai co metric threshold va time window.
3. Rollback duoc uu tien hon hotfix neu vi pham hard safety semantics.

## Governance References

- Open questions va post-launch tuning: [Open_Questions_and_Decision_Log.md](Open_Questions_and_Decision_Log.md)
- Runtime/risk/QA references: [../07_Infrastructure_DevOps/Deployment.md](../07_Infrastructure_DevOps/Deployment.md), [../07_Infrastructure_DevOps/Stack_Risk_Register_MVP.md](../07_Infrastructure_DevOps/Stack_Risk_Register_MVP.md), [../08_Testing_QA/Quality_Assurance.md](../08_Testing_QA/Quality_Assurance.md)
- Capacity threshold baseline: [Performance_and_Capacity_Baseline_8GB.md](Performance_and_Capacity_Baseline_8GB.md)


---

## 1. Launch phases and control points

1. Canary rollout (nho): verify telemetry, correctness, callback security.
2. Ramp-up rollout (trung binh): verify capacity trend va queue drain.
3. Full rollout: verify SLA va incident rate trong launch window.
4. Stabilization 48h: freeze risky changes, uu tien reliability fixes.

---

## 2. Abort and rollback triggers

Rollback ngay lap tuc neu xay ra mot trong cac dieu kien:

1. `determinism_regression_count > 0` tren traffic launch.
2. Contract mismatch tren public `/v2/` endpoints.
3. Mapping integrity cho valid anchors < 100%.
4. Snapshot conflict safety fail dan den silent overwrite.
5. Webhook signature/replay verification bi bypass.

Hold rollout (khong tang traffic, dieu tra trong timebox) neu:

1. E2E p95 vuot 15s lien tuc > 15 phut.
2. Stage 3 p95 vuot budget > 20% lien tuc > 15 phut.
3. Queue depth tang ma khong co xu huong drain trong 10 phut.
4. OOM near-miss tang bat thuong so voi baseline.
5. Queue max depth > `40` hoac khong drain ve `<= 10` trong `10` phut sau burst.
6. Throughput thuc te < `4.0 pages/min` trong cua so theo doi `15` phut.

Neu Hold khong duoc giai toa trong `30` phut -> chuyen thanh Rollback.

Canh bao som trong 48h stabilization (khong bat buoc rollback ngay, nhung bat buoc triage):

1. `sev1+sev2 >= 3/giờ`.
2. `failed_jobs_rate > 2%` trong cua so `15` phut.

---

## 3. Incident decision tree

1. Xac dinh loai incident (`Correctness`, `Security`, `Performance`, `Capacity`, `Reliability`).
2. Kiem tra co vi pham hard blocker semantics khong.
3. Neu co -> Rollback ngay.
4. Neu khong -> Hold, kich hoat triage owner trong 5 phut.
5. Danh gia lai sau 15 phut theo metric trend.
6. Neu metric on dinh lai -> Continue co giam sat tang cuong.
7. Neu khong on dinh -> Rollback.

Timebox rule bo sung:

- Trang thai `Hold` khong duoc vuot qua `30` phut.
- Neu vuot `30` phut ma metric khong ve trend on dinh -> rollback bat buoc.

---

## 4. Operational runbook mapping

| Incident type | Primary owner | Backup owner | Required actions in first 10 minutes |
| :-- | :-- | :-- | :-- |
| Correctness (mapping/snapshot/idempotency) | API Lead | DBA Lead | Freeze rollout, capture request traces, validate DB invariants |
| Security (webhook/redaction/authz) | Security Lead | API Lead | Block affected endpoint path, rotate key if needed, verify logs |
| Performance (stage/E2E latency) | AI Lead | SRE Lead | Throttle traffic ramp-up, inspect stage hotspots, compare baseline |
| Capacity (queue/backlog/retry storm) | SRE Lead | Backend Lead | Reduce intake, enforce backpressure, inspect worker lease state |
| Reliability (stale completion/reclaim race) | Backend Lead | DBA Lead | Fence stale workers, verify claim_version path, audit terminal states |

---

## 5. Authority matrix (AI vs Manual)

| Action | AI allowed | Human required | Final authority |
| :-- | :-- | :-- | :-- |
| Detect rollback trigger from telemetry | Yes | Yes (review) | SRE Lead |
| Propose `Continue/Hold/Rollback` recommendation | Yes | Yes | SRE Lead + Product Owner |
| Execute traffic hold | Hybrid (automation command possible) | Yes | SRE Lead |
| Execute production rollback | No | Yes | SRE Lead + Product Owner |
| Approve security emergency actions (key rotation, endpoint block) | No | Yes | Security Lead |
| Resume rollout after incident | No | Yes | Product Owner + SRE Lead |
| Approve non-blocker exception tai RC | AI draft only | Yes | Product Owner + QA Lead + Engineering Lead (them Security Lead neu lien quan security) |

Quy tac bat buoc:

1. AI co the de xuat, canh bao, va tong hop bang chung.
2. Hanh dong production bat kha nghich hoac tac dong rong bat buoc human phat lenh.
3. Moi quyet dinh rollback/resume phai duoc ghi vao incident timeline va RC evidence.

---

## 6. Rollback execution checklist

1. Dung tang them traffic ngay khi trigger.
2. Rollback ve phien ban on dinh gan nhat da duoc xac thuc.
3. Verify health checks, contract checks, va critical path API.
4. Re-run quick Tier-1 smoke subset sau rollback.
5. Tao incident record voi root-cause hypothesis trong 2 gio.
6. Khong retry launch cho den khi da co closure evidence.
