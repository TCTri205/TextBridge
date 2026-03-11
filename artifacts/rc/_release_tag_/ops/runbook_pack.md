# E7-S6 Runbook Pack Summary

- Release tag: `_release_tag_`
- commit_sha: `repo-local-docs-validation`
- build_id: `e7-s6-docs-drill-2026-03-11`
- runtime_profile: `local-docs-validation`
- Prepared by: `Codex`
- Approved by: `Pending live drill reviewer sign-off`

## Source of truth

- Canonical runbook pack: `docs/09_Execution_Governance/E7-S6-T2_Runbook_Pack.md`
- Drill report template: `docs/09_Execution_Governance/E7-S6-T2_Drill_Report_Template.md`
- Verification note: `docs/09_Execution_Governance/E7-S6-T3_Verification_Evidence.md`

## Story scope

- Issue chain: `TextBridge-urf.8.6.2` -> `TextBridge-urf.8.6.3`
- Story: `E7-S6`
- Operational objective: keep backup/restore and emergency key rotation drills rollback-safe and evidence-ready.

## Included runbooks

1. Backup/restore drill with preflight metadata, restore-source verification, rollback checkpoints, and evidence capture requirements.
2. Emergency key rotation drill with Security Lead approval path, key inventory, validation checkpoints, and secret-safe evidence handling.
3. Shared incident and rollback checkpoints aligned to `docs/09_Execution_Governance/Launch_Rollback_and_Abort_Criteria.md`.

## Runbook-backed controls

- Release metadata (`release_tag`, `commit_sha`, `build_id`, `runtime_profile`) must be recorded before any drill starts.
- Security Lead approval is required before any key rotation action is authorized.
- Backup snapshot or restore source reference must be declared before a backup/restore drill starts.
- Every drill must record a named rollback checkpoint before the irreversible phase.
- Evidence must land in `artifacts/rc/<release_tag>/ops/drill_evidence.md` without exposing secrets.

## On-call checklist

- [x] Escalation path mapped to the incident-type and authority matrix.
- [x] Rollback checkpoint terminology matches the canonical runbook pack.
- [x] Backup/restore and key-rotation evidence destinations are declared for RC handoff.
- [x] Live-environment mutation remains out of scope for this repo-local verification artifact.

