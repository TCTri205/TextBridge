# E2-S9-T3 Verification Evidence - Provider Traceability Persistence

## Context

- Issue: `TextBridge-urf.3.9.3` (`E2-S9-T3`)
- Story: `E2-S9` - Provider traceability persistence (`extraction_ingestions`, `adapter_events`, `payload_hash`) va pointer-only raw payload policy
- Sprint: `S2`
- Gate/Risk: `Forensic traceability`

## Scope

This artifact verifies the persistence-side traceability helpers and redaction-safe evidence behavior delivered for `E2-S9`.

Out of scope for this verification artifact:

1. Live provider integration or production/staging ingestion traffic.
2. Database mutation against a real PostgreSQL instance.
3. FE docs or launch/governance workflow changes.

## Verification Commands

### 1. Traceability invariant suite

- Command: `python tests/test_traceability_invariants.py`
- Result: `PASS`
- Summary: `6` tests passed.

Covered behaviors:

1. Migration SQL contains `extraction_ingestions`, `adapter_events`, and required dedupe/foreign-key constraints.
2. Ingestion registration requires pointer-style `payload_url` plus non-empty `payload_hash`.
3. Plain raw payload text is rejected at ingestion boundaries.
4. Duplicate ingestions are fenced by `(document_id, payload_hash, adapter_version)`.
5. Failed ingestions must retain at least one adapter event trail entry.
6. Trace log output keeps pointer metadata while excluding adapter-event detail payloads.

### 2. Ingestion trace report + redaction spot-check

- Command: inline Python harness against `scripts/traceability_invariants.py`
- Result: `PASS`

Observed trace log:

```text
traceability ingestion_id=ing_001 document_id=doc-e2-s9 provider=azure-document-intelligence provider_payload_version=2025-01-01 adapter_version=adapter-v2 normalization_status=FAILED payload_hash=hash-e2-s9 payload_url=s3://traceability/doc-e2-s9.json event_count=1 event_codes=ERROR_NORMALIZATION_FAILED
```

Observed sanitized event details:

```python
{'failure_stage': 'normalize', 'payload_hash': 'hash-e2-s9', 'payload_url': 's3://traceability/doc-e2-s9.json', 'provider_error_code': 'provider-timeout'}
```

Observed redaction block:

```text
REDACTION_BLOCKED: details_json.raw_payload is not allowed in adapter event details
```

## Acceptance Mapping

### Required output: Traceability persistence + redaction-safe ingestion trail evidence

Verified in `scripts/traceability_invariants.py`:

1. Every ingestion record requires `payload_hash` and pointer metadata via `payload_url`.
2. `adapter_events` retain normalization/failure trail details without allowing raw payload fields.
3. Trace log output exposes forensic identifiers (`payload_hash`, pointer metadata, event codes) without dumping nested event payload content.

### Verification: Ingestion trace report + redaction spot-check

Verified by deterministic repo-local evidence:

1. The focused unit suite passes for migration fragments, dedupe fencing, failure event-trail retention, and trace-log behavior.
2. The inline harness emits a sample ingestion trace line with pointer metadata and confirms `raw_payload` keys are rejected from adapter-event details.

### Done evidence: Moi ingestion co `payload_hash` + pointer metadata; khong log raw payload plain text

Verified contract outcomes:

1. Ingestion creation rejects missing/invalid pointer metadata and any non-empty `raw_payload_text`.
2. Failed normalization flows require adapter event retention for forensics.
3. Event detail sanitization allows `payload_hash`/`payload_url` while rejecting `raw_payload`, `provider_payload`, `request_body`, and related raw-content keys.
4. Trace log output contains `payload_hash`, pointer metadata, and event codes only.

## Evidence Files

1. `scripts/traceability_invariants.py`
2. `tests/test_traceability_invariants.py`
3. `docs/09_Execution_Governance/E2-S9-T3_Verification_Evidence.md`
4. `artifacts/rc/_release_tag_/qa/e2-s9-t3_traceability_verification.md`

## Residual Limits

1. No live provider payload object store or staging database harness is present in this repo slice.
2. For this task scope, deterministic invariant tests plus the inline trace/redaction harness are the available compensating proof for the ingestion trace report.
