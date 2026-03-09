# E3-S1-T3 Verification Evidence - Parse State Flow

## Context

- Issue: `TextBridge-urf.4.1.3` (`E3-S1-T3`)
- Story: `E3-S1` - Implement `POST /v2/documents/parse` state flow
- Sprint: `S2`
- Gate/Risk: `G-01`

## Scope

This artifact verifies the parse-state orchestration helpers and focused contract tests delivered for `E3-S1`.

Out of scope for this verification artifact:

1. Live API server wiring or HTTP transport middleware.
2. Real provider integration or object-store mutation.
3. Governance checklist or release sign-off document edits.

## Verification Commands

### 1. Parse contract invariant suite

- Command: `python -m unittest discover -s tests -p test_parse_document_invariants.py`
- Result: `PASS`
- Summary: `8` tests passed.

Covered behaviors:

1. Successful parse start transitions a document from `UPLOADED` to `PARSING`.
2. The accepted `202` envelope matches the public contract shape exactly.
3. Unauthenticated requests return `401` without mutating document state.
4. Cross-workspace or cross-actor requests return `403` without mutating document state.
5. Unknown file URLs return `400`.
6. Parse cannot restart once the document has left `UPLOADED`.
7. Internal dispatch payloads retain provider metadata for downstream internal processing only.
8. Public payload guards reject internal-only keys such as `providerPayloadRef`.

### 2. Deterministic parse flow harness

- Command: `python -c "<inline parse harness>"`
- Result: `PASS`

Observed decision:

```python
{'action': 'accept', 'status_code': 202, 'reason': 'parse_accepted', 'status': 'PARSING'}
```

Observed internal dispatch payload:

```python
{'document_id': 'doc-1', 'workspace_id': 'ws-e3-s1', 'actor_id': 'actor-e3-s1', 'file_url': 'https://storage.example.com/uploads/e3-s1-doc.png', 'force_ocr': True, 'provider_hint': 'auto', 'provider_payload_ref': 's3://provider/raw/e3-s1.json', 'provider_payload_hash': 'hash-e3-s1'}
```

Observed public response envelope:

```python
{'data': {'documentId': 'doc-1', 'status': 'PARSING'}, 'meta': {'requestId': 'req-e3-s1-resp', 'timestamp': '2026-03-09T10:15:00+00:00'}}
```

Assessment:

1. Internal dispatch retains provider metadata for internal processing.
2. The public response remains limited to `documentId`, `status`, and envelope metadata.
3. No provider payload reference, payload hash, or hint leaks into the public response.

### 3. Contract/source alignment spot-check

- Command: `rg -n "POST /v2/documents/parse|UPLOADED -> PARSING|provider payload" docs/04_API_Contracts/openapi.v2.1.full.yaml docs/04_API_Contracts/openapi.md docs/02_Architecture/Data_Flow_and_States.md docs/04_API_Contracts/Schemas.md docs/implement_plan.md`
- Result: `PASS`

Confirmed source expectations:

1. `docs/04_API_Contracts/openapi.v2.1.full.yaml` defines `POST /v2/documents/parse` with `202`, `400`, `401`, and `403` responses.
2. `docs/04_API_Contracts/openapi.md` and `docs/04_API_Contracts/Schemas.md` keep provider payload data internal-only.
3. `docs/implement_plan.md` and `docs/02_Architecture/Data_Flow_and_States.md` require the `UPLOADED -> PARSING` state transition.

## Acceptance Mapping

### Required output: `POST /v2/documents/parse` flow implementation + contract tests

Verified in `scripts/parse_document_invariants.py` and `tests/test_parse_document_invariants.py`:

1. Parse start authorization and workspace/actor boundary checks are enforced before state mutation.
2. Accepted parse requests move the document into `PARSING`.
3. The public response envelope matches the expected parse-accepted contract.
4. Negative contract cases (`400/401/403`) are covered by focused tests.

### Verification: API contract tests cho parse state flow

Verified by deterministic repo-local evidence:

1. The focused unittest suite passes for success and canonical negative cases.
2. The inline harness confirms internal dispatch metadata is preserved while the public envelope remains public-safe.
3. Source-document spot-checks match the tested behavior.

### Done evidence: State transition parse dung contract; provider payload internal-only

Verified contract outcomes:

1. Parse transitions only from `UPLOADED` to `PARSING`.
2. Public responses expose only the accepted envelope fields.
3. Provider payload references and hashes remain internal-only dispatch data.
4. Forbidden or unauthenticated calls do not mutate document state.

## Evidence Files

1. `scripts/parse_document_invariants.py`
2. `tests/test_parse_document_invariants.py`
3. `docs/09_Execution_Governance/E3-S1-T3_Verification_Evidence.md`
4. `artifacts/rc/_release_tag_/qa/e3-s1-t3_parse_state_flow_verification.md`

## Residual Limits

1. No live HTTP server, auth middleware, or staging API deployment is present in this repo slice.
2. For this task scope, deterministic invariant tests plus the inline parse harness are the available compensating proof for API contract verification.
