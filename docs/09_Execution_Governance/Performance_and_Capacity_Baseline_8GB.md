# Performance and Capacity Baseline 8GB V2.1

---

## Purpose

**Muc dich**: Chuan hoa cach do baseline hieu nang va nang luc tai profile CPU 8GB de so sanh cong bang giua cac build, phase, va release candidate.

## Scope

**Pham vi**: Stage latency, E2E latency, throughput, queue backlog, memory pressure, va capacity cho concurrent render workloads trong MVP.

## Technical Decisions

**Quyet dinh ky thuat**:

1. Baseline bao gom `Current`, `Target`, `Delta`, `Trend`.
2. Moi benchmark bat buoc chay tren runtime profile pin cung version.
3. Dung median cua 3 lan chay lien tiep lam ket qua chinh thuc.

## Governance References

- Open questions va threshold tuning: [Open_Questions_and_Decision_Log.md](Open_Questions_and_Decision_Log.md)
- QA/pipeline/deployment references: [../08_Testing_QA/Quality_Assurance.md](../08_Testing_QA/Quality_Assurance.md), [../05_AI_Engines/Four_Stage_Pipeline_V2.md](../05_AI_Engines/Four_Stage_Pipeline_V2.md), [../07_Infrastructure_DevOps/Deployment.md](../07_Infrastructure_DevOps/Deployment.md)
- Gate linkage: [Gate_Definitions_and_PassFail_Policy.md](Gate_Definitions_and_PassFail_Policy.md)


---

## 1. Benchmark environment profile

Thong so toi thieu bat buoc:

1. CPU 8GB profile theo deployment doc.
2. Worker profile pin: `concurrency=1`, `prefetch=1`, thread caps nhu policy.
3. Dataset toi thieu: `UI=20`, `MANGA=20`, boundary fixtures theo QA.
4. Runtime dependencies pin version (CV libs, rendering libs, queue client).

Quy tac bo sung cho gate capacity `G-09`:

- RC capacity run bat buoc mo rong workload tong `>= 200 pages` tren 2 domain, theo protocol trong `../08_Testing_QA/Quality_Assurance.md` (muc RC Capacity Workload Expansion).
- Golden-set toi thieu 40 trang chi du cho semantic regression; khong du de ket luan capacity gate.

Neu bat ky thong so nao khac profile tren, ket qua benchmark khong hop le cho gate release.

---

## 2. Baseline table template

| Metric | Current baseline | Target (MVP) | Delta | Trend (3 runs) | Gate link |
| :-- | :-- | :-- | :-- | :-- | :-- |
| Stage1 p95 (ms) | Pending capture at M2 benchmark run | <= 3000 | Compute vs latest approved baseline | Median(3 runs) | G-08 |
| Stage2 p95 (ms) | Pending capture at M2 benchmark run | <= 2000 | Compute vs latest approved baseline | Median(3 runs) | G-08 |
| Stage3 p95 (ms) | Pending capture at M2 benchmark run | <= 5000 | Compute vs latest approved baseline | Median(3 runs) | G-08 |
| Stage4 p95 (ms) | Pending capture at M2 benchmark run | <= 4000 | Compute vs latest approved baseline | Median(3 runs) | G-08 |
| Queue overhead p95 (ms) | Pending capture at M2 benchmark run | <= 1000 | Compute vs latest approved baseline | Median(3 runs) | G-08 |
| E2E p95 (ms) | Pending capture at M2 benchmark run | <= 15000 | Compute vs latest approved baseline | Median(3 runs) | G-09 |
| Throughput (pages/min) | Pending capture at M2 benchmark run | >= 4.0 | Compute vs latest approved baseline | Median(3 runs) | G-09 |
| Queue max depth @ load | Pending capture at M2 benchmark run | <= 40 (va drain <= 10 trong 10 phut) | Compute vs latest approved baseline | Median(3 runs) | G-05/G-09 |
| Worker peak RSS (MB) | Pending capture at M2 benchmark run | <= 6800 | Compute vs latest approved baseline | Median(3 runs) | G-10 |
| OOM near-miss count | Pending capture at M2 benchmark run | 0 | Compute vs latest approved baseline | Median(3 runs) | G-10 |

---

## 3. Measurement protocol

1. Chay warm-up 1 lan khong tinh diem.
2. Chay 3 lan lien tiep workload day du.
3. Lay median cho gate decision.
4. Luu raw artifacts (logs, traces, metrics export, manifest refs).
5. So sanh voi baseline truoc do va danh gia `delta`.
6. Ghi ro `dataset_manifest_version`, `expansion_seed`, `domain_mix`, va tong so trang cua workload capacity run.

Nguong canh bao som:

- Bat ky stage p95 vuot target > 10% o 1 lan run.
- E2E p95 tang > 15% so voi baseline M2.
- Queue depth co xu huong tang lien tuc khong drain trend.
- Worker peak RSS vuot nguong envelope 2 lan lien tiep.
- Throughput median giam > 10% so voi baseline da phe duyet.
- Run-to-run p95 variance > 7% thi bat buoc danh dau `Pass with note`; > 12% thi run duoc xem la khong hop le.

---

## 4. Capacity envelope definition

Capacity MVP duoc xem la dat khi dong thoi:

1. Khong tao duplicate active render jobs duoi tai concurrent test.
2. Queue van drain on dinh sau burst trong thoi gian cho phep.
3. Khong co OOM loop, khong co stale completion do lease race.
4. E2E p95 van trong nguong duoi concurrent render workloads.

Cong thuc bao cao toi thieu cho RC:

- `effective_capacity = completed_jobs / benchmark_window_minutes`
- `stability_index = 1 - (failed_jobs + retried_jobs) / total_jobs`

Nguong capacity cho RC:

1. `effective_capacity >= 4.0 pages/min`.
2. `stability_index >= 0.95`.
3. Queue max depth khong vuot `40` va drain ve `<= 10` trong `10` phut sau burst.

Neu bat ky nguong nao o tren khong dat, RC bi danh dau `capacity risk`.

---

## 5. Ownership and update cadence

- QA Lead: owner benchmark protocol va dataset integrity.
- SRE Lead: owner runtime profile consistency va queue/memory telemetry.
- AI Lead: owner stage-level optimization closure.
- Cap nhat baseline moi milestone M2, M3, M4, va truoc Go/No-Go M5.
