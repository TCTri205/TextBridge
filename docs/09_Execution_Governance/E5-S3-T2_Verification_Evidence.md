# E5-S3-T2 Verification Evidence - Fit Policy and Overflow Fixtures

## Context

- Issue: `TextBridge-urf.6.3.2` (`E5-S3-T2`)
- Story: `E5-S3` - Fit policy + overflow semantics
- Sprint: `S5`
- Gate/Risk: `G-07 prep`

## Scope

This artifact verifies the focused Stage 4 fit-policy and overflow-fixture slice delivered for `E5-S3`.

Out of scope for this verification artifact:

1. Live font rendering, image composition, or end-to-end worker orchestration.
2. Stage 3 fallback-chain behavior, manifest-linkage work owned by `E5-S6`, or memory-pressure controls owned by later stories.
3. Full RC golden-set execution outside the repo-local overflow semantic fixtures available in this repo.

## Verification Commands

### 1. Stage 4 fit-policy invariant suite

- Command: `python -m unittest discover -s tests -p test_stage4_fit_policy_invariants.py`
- Result: `PASS`
- Summary: `7` tests passed.

Covered behaviors:

1. Render attempts preserve the original font size before trying wrap or shrink.
2. Wrap can complete successfully without warning/error drift when the wrapped capacity fits.
3. Shrink runs only after wrap fails and stays within the configured policy envelope.
4. Unresolved overflow can complete with `WARN_OVERFLOW_UNRESOLVED` while keeping the job terminal state `COMPLETED`.
5. Hard overflow terminates with `ERROR_RENDER_OVERFLOW` and terminal state `FAILED`.
6. Re-running the same Stage 4 input produces the same semantic payload and policy metadata.
7. Deterministic-manifest audit rejects incomplete payloads and accepts complete payloads with the expected Stage 4 versions.

### 2. Focused Stage 4 harness

- Command: `python - "<inline stage4 harness>"`
- Result: `PASS`

Observed Stage 4 payloads:

```json
{
  "hard_error": {
    "algoVersion": "algo-stage4-fit-v1",
    "attempts": [
      {
        "capacityChars": 12,
        "fits": false,
        "fontScale": 1.0,
        "step": "preserve"
      },
      {
        "capacityChars": 20,
        "fits": false,
        "fontScale": 1.0,
        "step": "wrap"
      },
      {
        "capacityChars": 22,
        "fits": false,
        "fontScale": 0.9,
        "step": "shrink"
      },
      {
        "capacityChars": 24,
        "fits": false,
        "fontScale": 0.8,
        "step": "shrink"
      },
      {
        "capacityChars": 28,
        "fits": false,
        "fontScale": 0.7,
        "step": "shrink"
      }
    ],
    "errorCode": "ERROR_RENDER_OVERFLOW",
    "renderPolicyVersion": "render-stage4-v1",
    "selectedFontScale": null,
    "selectedStep": null,
    "status": "failed",
    "terminalState": "FAILED",
    "warningCode": null
  },
  "manifest": {
    "adapterVersion": "adapter-v1",
    "algoVersion": "algo-stage4-fit-v1",
    "domainProfile": "UI",
    "inpaintPolicyVersion": "inpaint-v1",
    "layoutPolicyVersion": "layout-v2",
    "provider": "external-ocr",
    "providerModelVersion": "ocr-2026-03",
    "providerPayloadVersion": "2026-03-01",
    "renderPolicyVersion": "render-stage4-v1",
    "runtimeFingerprint": "linux-x86_64:cpu-8gb:libhash-123"
  },
  "shrink_success": {
    "algoVersion": "algo-stage4-fit-v1",
    "attempts": [
      {
        "capacityChars": 12,
        "fits": false,
        "fontScale": 1.0,
        "step": "preserve"
      },
      {
        "capacityChars": 20,
        "fits": false,
        "fontScale": 1.0,
        "step": "wrap"
      },
      {
        "capacityChars": 22,
        "fits": false,
        "fontScale": 0.9,
        "step": "shrink"
      },
      {
        "capacityChars": 24,
        "fits": false,
        "fontScale": 0.8,
        "step": "shrink"
      },
      {
        "capacityChars": 28,
        "fits": true,
        "fontScale": 0.7,
        "step": "shrink"
      }
    ],
    "errorCode": null,
    "renderPolicyVersion": "render-stage4-v1",
    "selectedFontScale": 0.7,
    "selectedStep": "shrink",
    "status": "completed",
    "terminalState": "COMPLETED",
    "warningCode": null
  },
  "warning_only": {
    "algoVersion": "algo-stage4-fit-v1",
    "attempts": [
      {
        "capacityChars": 12,
        "fits": false,
        "fontScale": 1.0,
        "step": "preserve"
      },
      {
        "capacityChars": 20,
        "fits": false,
        "fontScale": 1.0,
        "step": "wrap"
      },
      {
        "capacityChars": 22,
        "fits": false,
        "fontScale": 0.9,
        "step": "shrink"
      },
      {
        "capacityChars": 24,
        "fits": false,
        "fontScale": 0.8,
        "step": "shrink"
      },
      {
        "capacityChars": 28,
        "fits": false,
        "fontScale": 0.7,
        "step": "shrink"
      }
    ],
    "errorCode": null,
    "renderPolicyVersion": "render-stage4-v1",
    "selectedFontScale": null,
    "selectedStep": null,
    "status": "completed_with_warning",
    "terminalState": "COMPLETED",
    "warningCode": "WARN_OVERFLOW_UNRESOLVED"
  },
  "wrap_success": {
    "algoVersion": "algo-stage4-fit-v1",
    "attempts": [
      {
        "capacityChars": 12,
        "fits": false,
        "fontScale": 1.0,
        "step": "preserve"
      },
      {
        "capacityChars": 20,
        "fits": true,
        "fontScale": 1.0,
        "step": "wrap"
      }
    ],
    "errorCode": null,
    "renderPolicyVersion": "render-stage4-v1",
    "selectedFontScale": 1.0,
    "selectedStep": "wrap",
    "status": "completed",
    "terminalState": "COMPLETED",
    "warningCode": null
  }
}
```

Assessment:

1. The helper emits a deterministic Stage 4 decision sequence: `preserve -> wrap -> shrink`.
2. Overflow semantics stay aligned to the canonical contract: warning-only completion never emits the terminal error, and hard failure never emits the warning.
3. The manifest audit keeps the Stage 4 evidence payload pinned to explicit version/fingerprint fields needed for downstream `G-07` preparation.

### 3. Contract/source alignment spot-check

- Command: `rg -n "E5-S3|WARN_OVERFLOW_UNRESOLVED|ERROR_RENDER_OVERFLOW|fit policy|wrap|shrink|determinism_regression_count|manifest audit" docs/implement_plan.md docs/08_Testing_QA/Quality_Assurance.md docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md docs/09_Execution_Governance/RC_Evidence_Pack_Template.md docs/05_AI_Engines/Four_Stage_Pipeline_V2.md docs/09_Execution_Governance/E5-S3-T1_Scope_Note.md`
- Result: `PASS`

Confirmed source expectations:

1. `docs/implement_plan.md` defines `E5-S3` as the fit-policy and overflow-semantic story and identifies overflow fixtures as the evidence target.
2. `docs/08_Testing_QA/Quality_Assurance.md` requires explicit overflow warning/error fixture coverage and `G-07` determinism discipline.
3. `docs/05_AI_Engines/Four_Stage_Pipeline_V2.md` defines the authoritative Stage 4 order: preserve original font size, then wrap, then shrink before overflow escalation.
4. `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` and `docs/09_Execution_Governance/RC_Evidence_Pack_Template.md` confirm the evidence posture remains focused repo-local prep, not final RC sign-off.

## Acceptance Mapping

### Required output: Overflow fixtures

Verified in `scripts/stage4_fit_policy_invariants.py` and `tests/test_stage4_fit_policy_invariants.py`:

1. A wrap-success fixture covers completion without warning/error drift.
2. A shrink-success fixture covers the canonical preserve/wrap/shrink sequence.
3. A warning-only fixture covers `WARN_OVERFLOW_UNRESOLVED` with terminal state `COMPLETED`.
4. A hard-error fixture covers `ERROR_RENDER_OVERFLOW` with terminal state `FAILED`.

### Verification: Tier-1 determinism suite + manifest audit

Verified by focused repo-local evidence:

1. `python -m unittest discover -s tests -p test_stage4_fit_policy_invariants.py` passes with `7` targeted tests.
2. Repeated evaluation of the same input yields identical semantic payloads.
3. Deterministic-manifest validation requires all canonical version/fingerprint fields.

### Done evidence: Overflow fixtures

Verified outcomes:

1. The Stage 4 fit-policy invariant suite passes without failures.
2. Overflow fixtures cover the success, warning-only, and hard-error branches required by `E5-S3-T1`.
3. Manifest completeness remains explicit in the repo-local Stage 4 evidence slice.

## Evidence Files

1. `scripts/stage4_fit_policy_invariants.py`
2. `tests/test_stage4_fit_policy_invariants.py`
3. `docs/09_Execution_Governance/E5-S3-T2_Verification_Evidence.md`
4. `artifacts/rc/_release_tag_/qa/e5-s3-t2_overflow_verification.md`

## Residual Limits

1. This repo slice does not include real font measurement or full image-render outputs.
2. The available compensating evidence is the focused Stage 4 invariant suite plus payload captures anchored to the canonical docs and manifest contract.
