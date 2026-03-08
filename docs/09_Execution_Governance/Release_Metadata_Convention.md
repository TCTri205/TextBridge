# Release Metadata Convention

## Purpose

Standardize required metadata keys for RC evidence artifacts so traceability is consistent across gates and automation.

## Required Keys

Every RC artifact markdown file under `artifacts/rc/<release_tag>/` must contain:

- `Release tag:`
- `commit_sha:`
- `build_id:`
- `runtime_profile:`

## Key Semantics

- `Release tag:` identifies the RC scope folder and release candidate identifier.
- `commit_sha:` identifies the exact source revision used to generate the artifact.
- `build_id:` identifies the CI/local build instance that produced evidence.
- `runtime_profile:` identifies execution profile used for the evidence run (for example `cpu-8gb`).

## Formatting Rules

Use the metadata block near the top of each artifact file with one key per line:

```md
- Release tag: v2.1.0-rc1
- commit_sha: a1b2c3d4
- build_id: ci-20260308-001
- runtime_profile: cpu-8gb
```

Rules:

1. Keep exact key names and punctuation as listed above.
2. Do not rename keys per artifact type.
3. Leave value blank only for template scaffolding; fill values for actual RC evidence.

## Presence Policy

- Missing any required key in an RC artifact is a validation failure.
- Placeholder values are allowed only in `_release_tag_` template scaffolding.
- Concrete release folders should contain populated values and reviewer sign-off fields.

## Artifact Sample Coverage

Canonical sample templates with the convention are maintained in:

- `artifacts/rc/_release_tag_/contracts/contract_drift_report.md`
- `artifacts/rc/_release_tag_/docs/docs_consistency_report.md`
- `artifacts/rc/_release_tag_/qa/tier1_summary.md`
- `artifacts/rc/_release_tag_/perf/benchmark_report_8gb.md`
- `artifacts/rc/_release_tag_/security/security_checks.md`

The same key set is required across all gate artifact templates in the `_release_tag_` folder.

## Validation Checklist

Before story/task closure for RC metadata convention work:

1. Confirm required keys exist in every RC markdown artifact template.
2. Run `python scripts/check_rc_evidence_pack.py _release_tag_`.
3. Confirm validator reports `OK`.
4. Attach command result and touched file paths as done evidence in the issue comment.

## Automation Contract

`scripts/check_rc_evidence_pack.py` enforces the required metadata keys and fails when keys are missing.

No changes to gate thresholds, SLA values, or pass/fail policy are part of this convention.
