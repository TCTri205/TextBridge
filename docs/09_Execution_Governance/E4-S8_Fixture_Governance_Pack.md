# E4-S8 Fixture Governance Pack

## Context

- Story: `E4-S8` - Fixture governance + provider-version drift alerts
- Task: `TextBridge-urf.5.8.2` (`E4-S8-T2`)
- Gate/Risk: `Regression control`
- Done evidence target: `Fixture governance pack`

## Scope

This pack defines the repo-local protocol for deterministic fixture governance so fixture updates remain reviewable, manifest-complete, and traceable to the provider and policy envelope that produced each baseline.

Out of scope:

1. Runtime changes to Stage 1-4 logic, provider adapters, or release thresholds.
2. Full RC evidence generation beyond the focused fixture-governance boundary for `E4-S8`.
3. Broader dataset curation or golden-set resizing outside reviewed fixture revisions.

## Governance Protocol

### 1. Required inventory fields

Each governed fixture record must include:

1. `fixtureId`, `suite`, `status`, `owner`
2. `baselineRevision`, `candidateRevision`, `reviewStatus`, `changeRationale`
3. Full `deterministicManifest` envelope:
   - `provider`
   - `providerModelVersion`
   - `providerPayloadVersion`
   - `adapterVersion`
   - `layoutPolicyVersion`
   - `inpaintPolicyVersion`
   - `algoVersion`
   - `renderPolicyVersion`
   - `domainProfile`
   - `runtimeFingerprint`

### 2. Lifecycle rules

1. Add: New fixtures start as `reviewStatus=pending`; they cannot replace a baseline until reviewer approval records rationale and owner.
2. Update: Any change to baseline revision, provider version, or policy version requires explicit review and a new `candidateRevision`.
3. Rebaseline: Approved baseline refreshes must keep the prior baseline revision visible so semantic drift is auditable.
4. Retire: Retired fixtures keep their last approved manifest envelope for historical traceability.

### 3. Drift classification

Expected baseline change:

- `candidateRevision` differs from `baselineRevision`
- reviewer status is `approved` or `approved-with-note`
- a non-empty rationale explains the fixture refresh

Regression signal:

- provider or policy envelope changed without approved review, or
- a new candidate revision exists without baseline-review closure

Provider-version trend alert:

- trigger when `providerModelVersion` or `providerPayloadVersion` changes and review is not approved, or
- trigger when both provider-version fields move between adjacent approved revisions

### 4. Reviewer checkpoints

Review must confirm:

1. The fixture diff is tied to the exact `deterministicManifest` that produced it.
2. Provider-version movement is classified as expected rebaseline or regression signal.
3. Policy-version movement is intentional and consistent with the story family that changed it.
4. The rationale explains why release evidence should be refreshed or why the change is safe to defer.

## Focused Inventory Example

| Fixture ID | Suite | Owner | Baseline | Candidate | Review | Provider model | Payload version |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| `ui-dialog-001` | `determinism-ui` | `AI Lead` | `r1` | `r2` | `pending` | `ocr-2026-03` | `2026-03-01` |
| `manga-panel-009` | `determinism-manga` | `AI Lead` | `r1` | `r1` | `approved` | `ocr-2026-03` | `2026-03-01` |

## Drift-Alert Output Contract

The repo-local helper at `scripts/fixture_governance.py` emits a JSON report with:

1. `fixtureInventory`
2. `summary.reviewRequiredCount`
3. `summary.regressionSignalCount`
4. `summary.providerTrendAlertCount`
5. `providerTrendAlerts[]` with `fixtureId`, `severity`, `changedFields`, and alert message

This keeps the alert surface narrow: regression control and traceability only. It does not change public API payloads or release thresholds.

## Verification Coverage

Focused repo-local coverage is provided by:

1. `tests/test_fixture_governance.py` for manifest completeness, reviewed rebaseline handling, and provider-version trend alerts
2. `docs/09_Execution_Governance/E4-S8-T2_Verification_Evidence.md` for command evidence and source alignment

## Source Alignment

1. `docs/implement_plan.md` defines `E4-S8` acceptance criteria as versioning/review/update protocol plus trend alert, with fixture-governance evidence.
2. `docs/05_AI_Engines/Four_Stage_Pipeline_V2.md` defines the canonical `deterministicManifest` contract and requires controlled semantic review when version fields move.
3. `docs/05_AI_Engines/Pipelines.md` keeps business-semantics changes traceable through a versioned deterministic manifest.
4. `docs/08_Testing_QA/Quality_Assurance.md` and `docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md` define the regression-control posture and evidence discipline for deterministic suites.

## Isolation Metadata (for parallel-safe execution)

- `owned_paths`: `docs/09_Execution_Governance/E4-S8_Fixture_Governance_Pack.md`, `docs/09_Execution_Governance/E4-S8-T2_Verification_Evidence.md`, `scripts/fixture_governance.py`, `tests/test_fixture_governance.py`
- `shared_paths`: `none`
- `no_touch`: Files outside story `E4-S8`, unrelated runtime logic, unrelated release thresholds
