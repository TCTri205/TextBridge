# E5-S5-T3 Cache Isolation Verification

- Issue: `TextBridge-urf.6.5.3`
- Story: `E5-S5`
- Verification date: `2026-03-10`

## Summary

Focused repo-local verification confirms the cache policy helpers keep lookup, TTL, quota accounting, and eviction decisions scoped to the owning workspace.

## Commands

1. `python -m pytest tests/test_cache_policy_invariants.py`
2. `python - < inline cache-policy harness >`
3. `rg -n "E5-S5|cross-workspace cache poisoning|24h|72h|workspace byte quota|cache writes respect workspace byte quotas|Deterministic manifest audit|G-07" docs/implement_plan.md docs/08_Testing_QA/Quality_Assurance.md docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md docs/09_Execution_Governance/RC_Evidence_Pack_Template.md docs/05_AI_Engines/Four_Stage_Pipeline_V2.md docs/02_Architecture/MVP_Hardening_Decisions.md`

## Key Results

1. `7` focused tests passed.
2. Cross-workspace cache lookup returns `WORKSPACE_ISOLATION_MISMATCH`.
3. Same-workspace deterministic lookup still returns `hit` when all version inputs align.
4. Quota pressure only evicts entries owned by the target workspace.
5. TTL floors remain `24h` for preview artifacts and `72h` for export artifacts.

## Residual Limits

1. This artifact does not replace RC-wide determinism or manifest-audit deliverables.
2. Verification is limited to repo-local helpers and deterministic sample payloads.
