# E5-S5-T3 Verification Evidence - Cache Isolation, TTL Floors, and Workspace Quota

## Context

- Issue: `TextBridge-urf.6.5.3` (`E5-S5-T3`)
- Story: `E5-S5` - Cache key/version/TTL/eviction + workspace quota + isolation guard
- Sprint: `S5`
- Gate/Risk: `Isolation + determinism`

## Scope

This artifact verifies the focused repo-local cache policy helpers and test evidence delivered for `E5-S5`.

Out of scope for this verification artifact:

1. Live Redis/object-storage cache integration or multi-node worker execution.
2. RC-wide deterministic manifest audit owned by downstream release evidence work.
3. Unrelated storage lifecycle, CDN policy, or frontend cache behavior outside story `E5-S5`.

## Verification Commands

### 1. Cache policy invariant suite

- Command: `python -m pytest tests/test_cache_policy_invariants.py`
- Result: `PASS`
- Summary: `7` tests passed.

Covered behaviors:

1. Cross-workspace cache lookup is bypassed with `WORKSPACE_ISOLATION_MISMATCH`.
2. Workspace-qualified lookup hits only when workspace and policy-version inputs match exactly.
3. Preview/export TTL floors stay at least `24h` / `72h`.
4. Stale cache is bypassed when layout-policy version drifts.
5. Quota pressure evicts cache entries deterministically inside the owning workspace only.
6. Foreign-workspace usage does not affect local workspace quota accounting.
7. Oversized artifacts fail fast before unsafe quota admission.

### 2. Deterministic cache-policy harness

- Command: `python - < inline cache-policy harness >`
- Result: `PASS`

Observed payloads:

```json
{
  "lookupIsolation": {
    "status": "bypass",
    "qualifiedCacheKey": "ws-alpha:snap-001:block-001:preview:balanced:preview:algo-v1",
    "bypassReason": "WORKSPACE_ISOLATION_MISMATCH"
  },
  "lookupHit": {
    "status": "hit",
    "qualifiedCacheKey": "ws-alpha:snap-010:block-010:export:high:stage4-render:algo-v7",
    "bypassReason": null
  },
  "quotaPlan": {
    "status": "admit_after_eviction",
    "qualifiedCacheKey": "ws-alpha:snap-002:block-030:preview:balanced:preview:algo-v1",
    "expiresAt": "2026-03-11T09:00:00+00:00",
    "evictedCacheKeys": [
      "ws-alpha:snap-001:block-010:preview:balanced:preview:algo-v1"
    ],
    "cacheEvictionCount": 1,
    "workspaceUsageBytes": 280,
    "bypassReason": null
  }
}
```

Assessment:

1. The cache key is always qualified by workspace before lookup/admission decisions.
2. Cross-workspace candidates are bypassed instead of being treated as reusable cache hits.
3. Quota pressure only reclaims entries from the same workspace and keeps eviction order deterministic.

### 3. Contract/source alignment spot-check

- Command: `rg -n "E5-S5|cross-workspace cache poisoning|24h|72h|workspace byte quota|cache writes respect workspace byte quotas|Deterministic manifest audit|G-07" docs/implement_plan.md docs/08_Testing_QA/Quality_Assurance.md docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md docs/09_Execution_Governance/RC_Evidence_Pack_Template.md docs/05_AI_Engines/Four_Stage_Pipeline_V2.md docs/02_Architecture/MVP_Hardening_Decisions.md`
- Result: `PASS`

Confirmed source expectations:

1. `docs/implement_plan.md` defines `E5-S5` with `Khong cross-workspace cache poisoning`, TTL floors, workspace artifact quota, and the `Isolation + determinism` gate.
2. `docs/05_AI_Engines/Four_Stage_Pipeline_V2.md` defines TTL floors, cache invalidation on version drift, and the requirement that cache writes respect workspace byte quotas.
3. `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` and `docs/09_Execution_Governance/RC_Evidence_Pack_Template.md` confirm determinism evidence ultimately rolls into RC manifest-audit discipline, but this task only provides repo-local compensating evidence.

## Acceptance Mapping

### Required output: Cache isolation tests

Verified in `scripts/cache_policy_invariants.py` and `tests/test_cache_policy_invariants.py`:

1. Lookup decisions reject cross-workspace cache reuse.
2. Same-workspace lookups still hit when all deterministic inputs align.
3. Quota accounting and eviction remain scoped to the owning workspace.

### Verification: Tier-1 determinism suite + manifest audit

Verified by focused repo-local evidence:

1. `python -m pytest tests/test_cache_policy_invariants.py` passes with `7` targeted tests.
2. The deterministic harness captures isolation and quota-admission payloads with stable cache keys.
3. RC manifest-audit remains a downstream release artifact; this task provides bounded source-alignment evidence instead of claiming RC completion.

### Done evidence: Cache isolation tests

Verified outcomes:

1. Cross-workspace cache poisoning is rejected at lookup time.
2. Workspace quota pressure does not evict or count foreign-workspace entries.
3. TTL floors and version-sensitive bypass behavior remain intact under the same test suite.

## Evidence Files

1. `scripts/cache_policy_invariants.py`
2. `tests/test_cache_policy_invariants.py`
3. `docs/09_Execution_Governance/E5-S5-T3_Verification_Evidence.md`
4. `artifacts/rc/_release_tag_/qa/e5-s5-t3_cache_isolation_verification.md`

## Residual Limits

1. This repo slice does not run a live cache backend or RC-wide manifest audit.
2. The available compensating evidence is the focused invariant suite, deterministic harness payloads, and source-alignment confirmation against the required reads.
