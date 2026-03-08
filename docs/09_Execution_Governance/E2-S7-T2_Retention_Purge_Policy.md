# E2-S7-T2 Retention and Purge Policy (Invariant-Safe)

## Context

- Issue: `TextBridge-urf.3.7.2` (`E2-S7-T2`)
- Story: `E2-S7` - Retention/purge jobs khong pha invariants
- Gate/Risk: `Data safety`

## Policy Objective

Define deterministic retention and purge behavior that preserves audit/lifecycle invariants while cleaning operational artifacts.

## Data Classes and Retention Windows

### 7-year Audit/Lifecycle Chain (Never early-purged)

1. `document_layout_snapshots` in audit chain (`ARCHIVED` included).
2. `block_revisions`.
3. `render_jobs` metadata.
4. `document_transition_audit_logs`.
5. `webhook_deliveries` lifecycle metadata.

### 30-90 Day Operational Artifacts (Eligible for purge by policy)

1. Raw provider payload objects referenced by `extraction_ingestions.payload_url`.
2. Temporary debug artifacts.
3. `processing_cache_index` artifacts (TTL-driven and version-aware invalidation).
4. `webhook_delivery_attempts` detail rows (redacted response body only).

## Purge Safety Invariants (Must Hold)

1. Purge must not break FK-restricted audit/lifecycle chains (`documents`, `snapshots`, `revisions`, `render_jobs`, `audit logs`, `webhook_deliveries`).
2. Purge must keep pointer integrity for surviving records (`current_snapshot_id`, job/snapshot/document linkages).
3. `DEAD_LETTER` webhook delivery records are retained until audit export or retention-window expiry.
4. Only ephemeral/cache/child-log classes with explicit policy are purge candidates.

## Candidate Selection Rules

1. Select purge candidates only from classes explicitly listed in 30-90 day operational artifacts.
2. Enforce time-window selectors (`created_at`, `expires_at`, policy cutoff).
3. Exclude rows/objects referenced by unresolved audit or lifecycle investigations.
4. Record reason code per skipped candidate (`protected_by_audit`, `outside_window`, `fk_restrict_guard`).

## Execution Contract (Deterministic)

Canonical run sequence:

`precheck -> candidate_scan -> guarded_purge -> postcheck -> evidence_emit`

### Precheck

1. Capture release metadata: `release_tag`, `commit_sha`, `runtime_profile`, operator.
2. Capture baseline counts for candidate classes.
3. Confirm no active incident/hold blocking purge window.

### Candidate Scan

1. Build candidate set by class and retention cutoff.
2. Report `candidate_count`, `protected_count`, and skip reasons.

### Guarded Purge

1. Purge only candidate classes allowed by this policy.
2. Apply bounded batches to reduce lock risk.
3. Do not bypass FK restrictions for audit/lifecycle tables.

### Postcheck

1. Re-check chain integrity and pointer consistency.
2. Confirm no orphaned lifecycle pointers introduced by purge.

### Evidence Emit

1. Write deterministic verification log artifact.
2. Link evidence to issue before closure.

## Verification Checklist

- [x] Retention classes map to authoritative schema/deployment policy.
- [x] Purge scope excludes audit/lifecycle chain classes.
- [x] Invariant checks defined before and after purge.
- [x] Verification log contract defined and linked.

## Verification Log Contract

Each run must emit:

- `timestamp`
- `environment`
- `operator`
- `release_tag`
- `step`
- `selector`
- `candidate_count`
- `deleted_count`
- `skipped_count`
- `skip_reason_breakdown`
- `result` (`PASS`/`FAIL`)
- `notes`

## Done Evidence

1. Policy artifact: `docs/09_Execution_Governance/E2-S7-T2_Retention_Purge_Policy.md`.
2. Verification log artifact: `artifacts/rc/_release_tag_/ops/e2-s7-t2_retention_verification_log.md`.
3. Closure statement: purge policy keeps audit/lifecycle pointers intact by contract and verification checklist.
