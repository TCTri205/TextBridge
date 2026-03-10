# Log Redaction Report

- Release tag: `_release_tag_`
- commit_sha: `f6d13ab`
- build_id: `local-redaction-audit-2026-03-10`
- runtime_profile: `local-docs-validation`
- dataset_version: `repo-local-security-fixtures`
- Generated at: `2026-03-10T22:24:18.8735069+07:00`
- Prepared by: `Codex`
- Approved by: `Pending Security Lead sign-off`
- Issue: `TextBridge-urf.8.4.2` (`E7-S4-T2`)

## Scope

This audit is the bounded verification artifact for `E7-S4-T2`. It checks the repo-local RC evidence surface that currently exists for `G-12`:

1. Provider-traceability helpers reject raw payload persistence/logging and retain pointer-plus-hash for forensics.
2. Public parse responses stay free of provider payload references and other internal-only keys.
3. RC security evidence wiring points to the dedicated redaction report artifact instead of collapsing `G-12` into the generic security-check report.

## Verification Runs

| command | result | notes |
| :-- | :--: | :-- |
| `python -m unittest tests/test_traceability_invariants.py` | PASS | `6` tests passed. Covers pointer-only ingestion registration, nested raw-payload rejection, event-trail requirements, and trace-log shaping without raw payload text. |
| `python -m unittest tests/test_parse_document_invariants.py` | PASS | `13` tests passed. Confirms public parse envelopes reject provider payload refs/hashes and other internal-only response keys. |
| `python -m unittest tests/test_security_checks.py` | PASS | Focused regression coverage for RC security artifact generation, including the log-redaction artifact pointer. |
| `python scripts/check_rc_evidence_pack.py _release_tag_` | PASS | RC pack still contains the expected `security/log_redaction_report.md` artifact with required metadata tokens. |
| `rg -n "raw_payload|raw provider payload|plain logs|payload_hash|provider_payload_ref|provider_payload_hash" scripts tests docs/07_Infrastructure_DevOps/Deployment.md artifacts/rc/_release_tag_/security` | PASS | Static scan shows raw payload handling is blocked in scripts/tests, deployment policy forbids plain-log raw payload dumps, and the RC security directory contains a dedicated redaction report. |

## Redaction Findings

- Raw provider payload leak count: `0`
- Sensitive field masking coverage: `PASS`
- Provider payload references remain internal-only in public parse response envelopes: `PASS`
- Pointer-only forensic metadata (`payload_hash`, `payload_url`) remains available for auditability without plaintext payload dumps: `PASS`
- RC evidence pointer for `log_redaction_report` now targets `artifacts/rc/_release_tag_/security/log_redaction_report.md`: `PASS`

## Audit Notes

Sample safe trace-log shape validated by `tests/test_traceability_invariants.py`:

```text
traceability ingestion_id=ing_001 document_id=doc-4 provider=azure-document-intelligence provider_payload_version=2025-01-01 adapter_version=adapter-v2 normalization_status=FAILED payload_hash=hash-abc payload_url=s3://bucket/raw/doc-4.json event_count=1 event_codes=ERROR_NORMALIZATION_FAILED
```

Assessment:

- The log keeps audit-safe identifiers required for forensics.
- The log does not expose `raw_payload`, provider response bodies, or nested plaintext event details.
- This preserves the rollout/rollback need for secure log verification without weakening the `G-12` hard-blocker boundary.

## Residual Limits

- This task does not execute a live staging/production workload. Evidence is bounded to repo-local invariants and RC artifact wiring available in the current workspace.
- Final release sign-off for `G-12` still requires Security Lead review and RC workload execution under the concrete release tag.

## Gate Outcome

- Gate outcome (`G-12`): `PASS` for repo-local verification scope
- Release recommendation impact: `No repo-local evidence of raw provider payload leakage; proceed to Security Lead review and concrete RC workload execution.`

