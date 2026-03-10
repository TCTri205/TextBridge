# E5-S4-T3 Verification Evidence - Incremental Recompute and Neighborhood Invalidation

## Context

- Issue: `TextBridge-urf.6.4.3` (`E5-S4-T3`)
- Story: `E5-S4` - Incremental recompute block-level + neighborhood invalidation
- Sprint: `S5`
- Gate/Risk: `Performance safety`

## Scope

This artifact verifies the focused incremental recompute helpers and test evidence delivered for `E5-S4`.

Out of scope for this verification artifact:

1. Live worker/runtime execution across full Stage 3-4 orchestration.
2. Workspace cache quota or manifest-audit behavior owned by downstream stories such as `E5-S6`.
3. Release-candidate golden-set execution outside the repo-local incremental recompute slice available in this repo.

## Verification Commands

### 1. Incremental recompute invariant suite

- Command: `python -m pytest tests/test_incremental_recompute_invariants.py`
- Result: `PASS`
- Summary: `6` tests passed.

Covered behaviors:

1. Small edits rerun only the edited block plus same-page neighbors whose overlap is strictly above `0.15`.
2. The neighborhood boundary keeps `overlap_ratio_n > 0.15` strict, so the exact threshold does not invalidate neighbors.
3. Invalidate-reason priority remains deterministic as `SELF_EDIT -> NEIGHBOR_OVERLAP -> POLICY_VERSION_MISMATCH`.
4. Invalidated block execution order is canonicalized by `block_id asc`.
5. Artifact cache keys follow the required `snapshot_id:block_id:render_mode:quality_mode:artifact_type:algo_version` shape.
6. Unknown policy-version mismatch block ids fail fast instead of silently widening invalidation scope.

### 2. Focused incremental recompute harness

- Command: `python - "<inline incremental recompute harness>"`
- Result: `PASS`

Observed payloads:

```json
{
  "small_edit": {
    "editedBlockId": "block_010",
    "rerunScope": "block-level",
    "invalidatedBlockIds": [
      "block_010",
      "block_015"
    ],
    "decisions": [
      {
        "blockId": "block_010",
        "reasons": [
          "SELF_EDIT"
        ],
        "selectedReason": "SELF_EDIT",
        "overlapRatio": 1.0,
        "cacheKey": "snap-verify-1:block_010:preview:balanced:stage3-mask:algo-v1"
      },
      {
        "blockId": "block_015",
        "reasons": [
          "NEIGHBOR_OVERLAP"
        ],
        "selectedReason": "NEIGHBOR_OVERLAP",
        "overlapRatio": 0.3,
        "cacheKey": "snap-verify-1:block_015:preview:balanced:stage3-mask:algo-v1"
      }
    ]
  },
  "policy_mismatch": {
    "editedBlockId": "block_010",
    "rerunScope": "block-level",
    "invalidatedBlockIds": [
      "block_010",
      "block_015",
      "block_020"
    ],
    "decisions": [
      {
        "blockId": "block_010",
        "reasons": [
          "SELF_EDIT"
        ],
        "selectedReason": "SELF_EDIT",
        "overlapRatio": 1.0,
        "cacheKey": "snap-verify-2:block_010:export:high:stage4-render:algo-v4"
      },
      {
        "blockId": "block_015",
        "reasons": [
          "NEIGHBOR_OVERLAP"
        ],
        "selectedReason": "NEIGHBOR_OVERLAP",
        "overlapRatio": 1.0,
        "cacheKey": "snap-verify-2:block_015:export:high:stage4-render:algo-v4"
      },
      {
        "blockId": "block_020",
        "reasons": [
          "NEIGHBOR_OVERLAP",
          "POLICY_VERSION_MISMATCH"
        ],
        "selectedReason": "NEIGHBOR_OVERLAP",
        "overlapRatio": 0.6,
        "cacheKey": "snap-verify-2:block_020:export:high:stage4-render:algo-v4"
      }
    ]
  }
}
```

Assessment:

1. The helper keeps the rerun scope at `block-level` for localized edits instead of widening to a full-page rerun.
2. Same-page neighborhood invalidation follows the canonical overlap formula and emits a deterministic `block_id asc` invalidation set.
3. The sampled payloads show policy-version mismatch reasons are retained without overriding the higher-priority overlap reason when both are present.

### 3. Contract/source alignment spot-check

- Command: `rg -n "Edit nho khong rerun full page|incremental recompute tests|Performance safety|overlap_ratio_n|snapshot_id:block_id:render_mode:quality_mode:artifact_type:algo_version|> 0\\.15|SELF_EDIT -> NEIGHBOR_OVERLAP -> POLICY_VERSION_MISMATCH" docs/implement_plan.md docs/08_Testing_QA/Quality_Assurance.md docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md docs/09_Execution_Governance/RC_Evidence_Pack_Template.md docs/05_AI_Engines/Four_Stage_Pipeline_V2.md docs/09_Execution_Governance/E5-S4-T1_Scope_Note.md`
- Result: `PASS`

Confirmed source expectations:

1. `docs/implement_plan.md` defines `E5-S4` with the acceptance target `Edit nho khong rerun full page`, `Performance safety`, and the sequencing dependency before `E5-S6`.
2. `docs/05_AI_Engines/Four_Stage_Pipeline_V2.md` defines the canonical cache-key shape, the neighborhood overlap formula, and the strict `> 0.15` invalidation threshold.
3. `docs/09_Execution_Governance/E5-S4-T1_Scope_Note.md` defines the required reason-priority contract and deterministic `block_id asc` ordering expected from the implementation slice.
4. `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` and `docs/09_Execution_Governance/RC_Evidence_Pack_Template.md` are part of the required read set for recording focused verification evidence even though they do not add story-specific rules beyond the canonical artifact discipline.

## Acceptance Mapping

### Required output: Incremental recompute tests

Verified in `scripts/incremental_recompute_invariants.py` and `tests/test_incremental_recompute_invariants.py`:

1. Incremental recompute stays limited to the edited block and canonical same-page neighbors.
2. Invalidation reasons and ordering remain deterministic for repeated input.
3. Cache-key output and invalid mismatch handling stay within the documented story boundary.

### Verification: Story-specific verification suite

Verified by focused repo-local evidence:

1. `python -m pytest tests/test_incremental_recompute_invariants.py` passes with `6` targeted tests.
2. The inline harness captures concrete invalidation payloads for a localized edit and for overlap plus policy-mismatch conditions.

### Done evidence: Incremental recompute tests

Verified outcomes:

1. The focused incremental recompute suite passes without failures.
2. Localized edits preserve `rerunScope = block-level` and avoid invalidating unrelated cross-page blocks.
3. Overlap-threshold and reason-priority behavior match the canonical policy for `E5-S4`.

## Evidence Files

1. `scripts/incremental_recompute_invariants.py`
2. `tests/test_incremental_recompute_invariants.py`
3. `docs/09_Execution_Governance/E5-S4-T3_Verification_Evidence.md`
4. `artifacts/rc/_release_tag_/qa/e5-s4-t3_incremental_recompute_verification.md`

## Residual Limits

1. This repo slice does not execute a full RC benchmark or end-to-end worker job with real document fixtures.
2. The available compensating evidence is the focused incremental recompute suite plus sampled deterministic payloads anchored to the canonical docs.
