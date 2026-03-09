# E2-S5-T3 Lease/Reaper Verification Log

- issue_id: `TextBridge-urf.3.5.3`
- story_ref: `E2-S5`
- release_tag: `_release_tag_`
- environment: `local-docs-validation`
- timestamp: `2026-03-09T09:32:29.0135408+07:00`
- operator: `Codex`

## Verification Targets

1. Confirm the migration contract includes the lease/reaper persistence fields and required indexes for ownership fencing.
2. Confirm stale-owner heartbeat and terminal-write paths are rejected after reclaim.
3. Confirm the documentation set still matches the implementation-side migration contract for lease/reaper support.

## Migration Contract Evidence

Command:

```text
python - <extract build_render_job_lease_migration_sql() from scripts/lease_fencing_invariants.py>
```

Result: `PASS`

Observed SQL:

```sql
ALTER TABLE render_jobs
  ADD COLUMN IF NOT EXISTS lease_expires_at timestamptz,
  ADD COLUMN IF NOT EXISTS last_heartbeat_at timestamptz,
  ADD COLUMN IF NOT EXISTS worker_lease_token text,
  ADD COLUMN IF NOT EXISTS claim_version bigint NOT NULL DEFAULT 0,
  ADD COLUMN IF NOT EXISTS terminal_written_at timestamptz,
  ADD COLUMN IF NOT EXISTS last_claimed_at timestamptz;

CREATE INDEX IF NOT EXISTS idx_render_jobs_status_lease
ON render_jobs(status, lease_expires_at);

CREATE INDEX IF NOT EXISTS idx_render_jobs_fencing
ON render_jobs(id, claim_version, worker_lease_token);
```

Assessment:

- Required fields present: `lease_expires_at`, `last_heartbeat_at`, `worker_lease_token`, `claim_version`.
- Required indexes present: `idx_render_jobs_status_lease`, `idx_render_jobs_fencing`.
- Supporting traceability fields present for terminal and claim timestamps: `terminal_written_at`, `last_claimed_at`.

## Deterministic Verification Runs

| command | result | notes |
| :-- | :--: | :-- |
| `python tests/test_lease_fencing_invariants.py` | PASS | `9` tests passed. Covers migration fragments, claim/reclaim monotonicity, stale-owner heartbeat rejection, stale completion rejection, and latest-owner acceptance. |
| `python tests/test_render_job_invariants.py` | PASS | `11` tests passed. Confirms broader render job invariant harness remains green after lease/reaper persistence support. |
| `rg -n "lease_expires_at|last_heartbeat_at|worker_lease_token|claim_version|idx_render_jobs_status_lease|idx_render_jobs_fencing|stale completion|stale-completion" docs/03_Database_Design/Database_Schema.md docs/03_Database_Design/Database_Physical_Schema_V21.md docs/02_Architecture/Data_Flow_and_States.md docs/08_Testing_QA/Quality_Assurance.md` | PASS | Documentation references found for lease fields, fencing indexes, reclaim semantics, and stale completion rejection. |

## Document Alignment Notes

- `docs/03_Database_Design/Database_Schema.md` documents lease/reaper fields, fencing indexes, and stale-completion protection invariants.
- `docs/03_Database_Design/Database_Physical_Schema_V21.md` documents concrete render job columns and the exact lease/fencing indexes.
- `docs/02_Architecture/Data_Flow_and_States.md` documents reclaim behavior and latest-owner-only terminal write semantics.
- `docs/08_Testing_QA/Quality_Assurance.md` requires rejection when `worker_lease_token` or `claim_version` is stale.

## Outcome

- verification_status: `PASS`
- done_evidence: `Lease/reaper schema fields, ownership metadata, and stale-completion fencing evidence are present and deterministic checks pass.`
- unblock_statement: `E2-S5 verification/evidence is ready for downstream story closure review.`
