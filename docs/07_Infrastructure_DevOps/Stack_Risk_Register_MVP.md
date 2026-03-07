# Stack Risk Register V2.1 (MVP)

---

## Purpose

Track high-impact technical and operational risks for TextBridge MVP fullstack implementation, with explicit mitigation and release gates.

---

## Scope

Risk coverage includes:

- Web app and frontend UX performance
- API, queue orchestration, and idempotency
- Python workers and deterministic AI pipeline
- Data stores, observability, security, and release process

Severity scale:

- `Critical`: can break correctness, compliance, or release safety.
- `High`: can break SLO, user trust, or multi-user stability.
- `Medium`: impacts maintainability or efficiency.

---

## 1. Risk register

| ID | Domain | Risk | Severity | MVP Posture | Trigger Signal | Mitigation | Owner | Release Gate |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| R-01 | Contracts | Public `/v2/` contract drift between docs and implementation | Critical | Mitigate now | Contract check fails or schema mismatch in CI | OpenAPI single source of truth; generated SDK only; contract diff block | API Lead | Contract check must pass |
| R-02 | Web | Editor bundle becomes too heavy and degrades low-end laptop UX | High | Mitigate now | Slow route load, high memory usage, dropped frames | Client-only editor surface; lazy load canvas/editor libs; avoid SSR for heavy editor | Web Lead | Perf smoke on local-8gb |
| R-03 | API | Blocking API path with heavy processing causes concurrent user slowdown | Critical | Mitigate now | API p95 degrades under concurrent render requests | Enforce async job orchestration; no stage 3-4 in request thread | API Lead | API load test pass |
| R-04 | Queue | Duplicate or conflicting render jobs per document | Critical | Mitigate now | More than one active job (`PENDING` or `RUNNING`) for same document | Partial unique index + transactional lock + idempotency scope checks | Backend + DBA | DB constraint and integration test pass |
| R-23 | Editor State | Stale client draft overwrites newer snapshot in multi-tab/session race | Critical | Mitigate now | Snapshot patch from stale tab succeeds or newer draft disappears | `baseSnapshotId` required on patch; conflict error contract; client-side merge/refresh flow | Web + API | Snapshot conflict suite pass |
| R-05 | Idempotency | Same key with different payload not detected correctly | High | Mitigate now | Inconsistent job IDs or conflict handling | Scope by `workspace + endpoint + actor + request_hash`; explicit conflict error | API Lead | Idempotency test suite pass |
| R-06 | Worker | Non-deterministic fallback or validator decisions across runs | Critical | Mitigate now | Semantic regression count > 0 | Pin CV stack; deterministic ordering/tie-break rules; manifest version pinning | AI Lead | Determinism suite must pass |
| R-07 | Worker | CPU thread oversubscription on 8GB profile | High | Mitigate now | Memory pressure, high context switching, unstable latency | Set thread env caps; worker concurrency=1 by default on local-8gb | AI/Ops | 8GB benchmark gate pass |
| R-08 | Inpaint/Render | Stage 3 budget overruns break E2E p95 target | High | Mitigate now | Stage3 p95 > budget in 2 consecutive runs | Budget-pressure fallback policy; queue backpressure; scale worker pool in prod | AI Lead | Stage budget gate pass |
| R-09 | Data | Snapshot immutability not enforced at DB level | Critical | Mitigate now | Archived snapshots are updated/deleted | DB trigger blocks write/delete for read-only snapshots | DBA | Migration + immutability tests pass |
| R-10 | Data | Cache reuse across algorithm version causes semantic drift | High | Mitigate now | Output mismatch after version bump | Include algo/policy version in cache key; invalidate on version change | AI Lead | Regression after version bump |
| R-11 | Security | Webhook callback replay or signature bypass | Critical | Mitigate now | Invalid callback accepted | HMAC + timestamp window verification; reject stale callbacks | Security/API | Callback security tests pass |
| R-12 | Security | Provider raw payload leaks into plain logs | High | Mitigate now | Sensitive payload present in logs | Structured logging with redaction policy; store pointers + hashes only | Security/Ops | Log redaction checks pass |
| R-13 | Observability | High-cardinality labels cause metric system degradation | High | Mitigate now | Prometheus/Loki cardinality spike | Keep IDs in logs/traces only; low-cardinality metric labels | Ops | Telemetry lint/checklist pass |
| R-14 | Auth | Workspace isolation bypass in API paths | Critical | Mitigate now | Cross-workspace data access observed | Enforce workspace guard in all `/v2/` handlers and data filters | API/Security | Multi-tenant access tests pass |
| R-15 | Release | Incomplete deterministic manifest in release candidate jobs | Critical | Mitigate now | Missing fields in manifest | Manifest required validator in pipeline and CI | AI/API | Release No-Go if missing |
| R-16 | Reliability | Retry policy drift between environments | High | Mitigate now | Different retry outcomes for same error class | Central retry profile config; audit retry decisions in all environments | API/Ops | Retry conformance tests pass |
| R-17 | Infra | RabbitMQ backlog growth under peak concurrent usage | High | Accept for MVP with guardrail | Queue depth growth with slow drain | Prefetch tuning, worker autoscale in prod, dead-letter policy | Ops | Capacity test pass |
| R-18 | DevEx | Prisma-only assumptions miss advanced DB constraints | Medium | Mitigate now | Missing partial indexes/triggers after migration | Hybrid approach: Prisma + raw SQL migrations checklist | Backend + DBA | Migration review gate |
| R-19 | Worker | Memory fragmentation / artifact explosion on high-block pages causes OOM or unstable latency | Critical | Mitigate now | Peak RSS grows near 8GB baseline; repeated worker restarts | Enforce memory ceiling, artifact byte budget, deterministic degrade path, pressure telemetry | AI/Ops | Memory pressure suite pass |
| R-20 | Reliability | Stale worker writes completion after lease reclaim | Critical | Mitigate now | Duplicate or conflicting terminal state for same job | Lease fencing token + claim_version checks on heartbeat/complete paths | Backend/DBA | Lease reclaim race tests pass |
| R-21 | Cache | Neighborhood invalidation drift across implementations | High | Mitigate now | Different invalidated block sets for same edit pattern | Canonical overlap formula + deterministic block ordering + regression fixtures | AI/QA | Invalidation determinism tests pass |
| R-22 | Multi-tenant | Cache noisy-neighbor from a single workspace degrades others | High | Defer with guardrail | Cache hit-rate collapse and eviction spikes for other tenants | Workspace-level cache byte quotas and deterministic eviction policy | Ops/Backend | Quota and eviction tests pass |

---

## 2. Priority actions before first release candidate

1. Implement DB constraints/triggers for single-active-render-job (`PENDING|RUNNING`) and snapshot immutability.
2. Enforce contract generation and drift checks in CI.
3. Enforce deterministic manifest completeness in parse/render jobs.
4. Lock local-8gb worker profile (`concurrency=1`, thread caps, queue prefetch=1).
5. Complete security suite for webhook signature and idempotency conflict.
6. Complete race/lease reclaim suite with stale-writer protection.
7. Complete memory pressure suite with deterministic degrade validation.
8. Enforce snapshot stale-write protection (`baseSnapshotId` + `ERROR_SNAPSHOT_CONFLICT`) across API and frontend flows.

---

## 3. Ongoing monitoring signals

Required MVP monitoring set:

1. `stage_latency_ms{stage}`
2. `anchor_validator_fail_rate`
3. `fallback_applied_rate`
4. `solid_patch_block_ratio`
5. `cache_hit_rate{artifact_type}`
6. `determinism_regression_count`

Canonical metric and release-gate sources:

- Stage budget và deterministic policy references: [../05_AI_Engines/Four_Stage_Pipeline_V2.md](../05_AI_Engines/Four_Stage_Pipeline_V2.md)
- API lifecycle/idempotency/lease semantics: [../04_API_Contracts/openapi.md](../04_API_Contracts/openapi.md), [../02_Architecture/Data_Flow_and_States.md](../02_Architecture/Data_Flow_and_States.md)
- QA release blockers và mandatory suites: [../08_Testing_QA/Quality_Assurance.md](../08_Testing_QA/Quality_Assurance.md)

Operational warning signs:

- Queue depth growth without drain trend.
- Stage 3 latency pressure sustained above threshold.
- Increased `ERROR_MAPPING_FAILED` after editor updates.
- Increased callback verification failures.

---

## 4. No-Go conditions (hard blockers)

Release is blocked if any condition below is true:

1. Mapping integrity for valid anchors is below 100%.
2. Contract drift exists between docs and running APIs.
3. E2E p95 exceeds 15s on CPU 8GB baseline.
4. Deterministic semantic regression count is non-zero.
5. Deterministic manifest is missing for release workloads.
6. Race/lease/idempotency suite fails for submit-claim-reclaim-complete lifecycle.
7. Memory pressure/OOM safety suite fails on baseline CPU 8GB profile.
