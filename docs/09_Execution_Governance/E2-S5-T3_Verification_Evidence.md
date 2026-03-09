# E2-S5-T3 Verification Evidence - Lease/Reaper Fencing Persistence

## Context

- Issue: `TextBridge-urf.3.5.3` (`E2-S5-T3`)
- Story: `E2-S5` - Lease/reaper fields + stale completion fencing persistence support
- Sprint: `S2`
- Gate/Risk: `Lifecycle correctness`

## Scope

This artifact verifies the persistence-side ownership metadata and migration helpers delivered for `E2-S5`.

Out of scope for this verification artifact:

1. Live worker scheduling or reaper runtime behavior.
2. Production/staging database mutation.
3. FE/UI documentation changes.

## Verification Commands

### 1. Lease fencing invariant suite

- Command: `python tests/test_lease_fencing_invariants.py`
- Result: `PASS`
- Summary: `9` tests passed.

Covered behaviors:

1. Migration SQL contains required lease/reaper columns and indexes.
2. Initial claim sets ownership metadata and lease window.
3. Heartbeat refresh is accepted only for the latest owner.
4. Reclaim is rejected before lease expiry.
5. Reclaim rotates `worker_lease_token` and increments `claim_version`.
6. Stale heartbeat/terminal writes are rejected after reclaim.
7. Latest owner can write terminal state successfully.
8. In-memory store preserves the newest owner after reclaim.

### 2. Migration helper validation

- Command: inline Python validation against `scripts/lease_fencing_invariants.py`
- Result: `PASS`

Validated fragments:

1. `lease_expires_at`
2. `last_heartbeat_at`
3. `worker_lease_token`
4. `claim_version bigint NOT NULL DEFAULT 0`
5. `idx_render_jobs_status_lease`
6. `idx_render_jobs_fencing`

## Acceptance Mapping

### Required output: Lease/reaper schema fields + migration evidence

Verified in `scripts/lease_fencing_invariants.py`:

1. Migration statements add `lease_expires_at`, `last_heartbeat_at`, `worker_lease_token`, `claim_version`, `terminal_written_at`, and `last_claimed_at`.
2. Migration statements define the required lookup/fencing indexes for lease expiry and ownership checks.

### Verification: DB checks + migration verification

Verified by deterministic repo-local evidence:

1. Migration helper validation confirms required schema/index fragments exist.
2. Invariant tests confirm ownership metadata is enforced for claim, heartbeat, reclaim, and terminal writes.

### Done evidence: Ownership metadata sufficient to enforce reclaim policy

Verified ownership metadata:

1. `lease_expires_at` and `last_heartbeat_at` define lease freshness.
2. `worker_lease_token` and `claim_version` gate heartbeat and terminal writes.
3. `last_claimed_at` records claim/reclaim handoff timing.
4. Stale owners are rejected after reclaim, preventing stale completion writes.

## Evidence Files

1. `scripts/lease_fencing_invariants.py`
2. `tests/test_lease_fencing_invariants.py`
3. `docs/09_Execution_Governance/E2-S5-T3_Verification_Evidence.md`

## Residual Limits

1. No live PostgreSQL migration runner or staging DB harness is present in this repo slice.
2. For this task scope, deterministic migration validation plus invariant-suite evidence is the available compensating DB-check proof.
