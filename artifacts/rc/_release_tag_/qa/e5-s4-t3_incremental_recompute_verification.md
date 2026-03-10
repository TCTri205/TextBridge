# E5-S4-T3 Incremental Recompute Verification

## Summary

- Issue: `TextBridge-urf.6.4.3`
- Story: `E5-S4`
- Verification status: `PASS`
- Focus: block-level incremental recompute, neighborhood invalidation, deterministic ordering

## Commands

1. `python -m pytest tests/test_incremental_recompute_invariants.py`
2. `python - "<inline incremental recompute harness>"`
3. `rg -n "Edit nho khong rerun full page|incremental recompute tests|Performance safety|overlap_ratio_n|snapshot_id:block_id:render_mode:quality_mode:artifact_type:algo_version|> 0\.15|SELF_EDIT -> NEIGHBOR_OVERLAP -> POLICY_VERSION_MISMATCH" docs/implement_plan.md docs/08_Testing_QA/Quality_Assurance.md docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md docs/09_Execution_Governance/RC_Evidence_Pack_Template.md docs/05_AI_Engines/Four_Stage_Pipeline_V2.md docs/09_Execution_Governance/E5-S4-T1_Scope_Note.md`

## Results

1. `python -m pytest tests/test_incremental_recompute_invariants.py` passed with `6` tests.
2. Harness payloads confirmed `rerunScope = block-level`, canonical cache keys, and deterministic `block_id asc` invalidation ordering.
3. Source alignment confirmed the documented acceptance target, strict overlap threshold `> 0.15`, and invalidate-reason priority contract.

## Key Evidence

```json
{
  "small_edit_invalidated": [
    "block_010",
    "block_015"
  ],
  "policy_mismatch_invalidated": [
    "block_010",
    "block_015",
    "block_020"
  ],
  "policy_mismatch_selected_reason_for_block_020": "NEIGHBOR_OVERLAP",
  "cache_key_example": "snap-verify-2:block_020:export:high:stage4-render:algo-v4"
}
```

## Residual Limits

1. Repo-local verification only; no live worker runtime or RC benchmark execution was performed here.
2. Downstream manifest-audit coverage remains owned by `E5-S6`.
