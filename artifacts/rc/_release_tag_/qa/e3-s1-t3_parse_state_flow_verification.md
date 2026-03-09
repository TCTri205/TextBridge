# E3-S1-T3 Parse State Flow Verification Log

- issue_id: `TextBridge-urf.4.1.3`
- story_ref: `E3-S1`
- release_tag: `_release_tag_`
- environment: `local-contract-validation`
- timestamp: `2026-03-09T10:47:10.2216233+07:00`
- operator: `Codex`
- commit_sha: `53447de`

## Verification Targets

1. Confirm parse start accepts only the canonical `UPLOADED -> PARSING` transition.
2. Confirm unauthenticated, forbidden-scope, and unknown-document cases return canonical errors without state mutation.
3. Confirm provider payload metadata remains internal-only and does not leak into the public `202` envelope.

## Deterministic Verification Runs

| command | result | notes |
| :-- | :--: | :-- |
| `python -m unittest discover -s tests -p test_parse_document_invariants.py` | PASS | `8` tests passed. Covers success, `400/401/403`, restart rejection, internal dispatch retention, and public-payload guard behavior. |
| `python -c "<inline parse harness>"` | PASS | Produced a `202` parse-accepted decision, preserved provider metadata in the internal dispatch payload, and emitted a public-safe envelope with only `documentId`, `status`, and `meta`. |
| `rg -n "POST /v2/documents/parse|UPLOADED -> PARSING|provider payload" docs/04_API_Contracts/openapi.v2.1.full.yaml docs/04_API_Contracts/openapi.md docs/02_Architecture/Data_Flow_and_States.md docs/04_API_Contracts/Schemas.md docs/implement_plan.md` | PASS | Authoritative contract/state docs align with the verified parse route, canonical transition, and provider-payload boundary. |

## Observed Parse Decision

```python
{'action': 'accept', 'status_code': 202, 'reason': 'parse_accepted', 'status': 'PARSING'}
```

Assessment:

- The success path returns the expected accepted decision.
- The document state is moved into `PARSING`, matching the story acceptance criteria.

## Internal/Public Payload Boundary Check

Observed internal dispatch payload:

```python
{'document_id': 'doc-1', 'workspace_id': 'ws-e3-s1', 'actor_id': 'actor-e3-s1', 'file_url': 'https://storage.example.com/uploads/e3-s1-doc.png', 'force_ocr': True, 'provider_hint': 'auto', 'provider_payload_ref': 's3://provider/raw/e3-s1.json', 'provider_payload_hash': 'hash-e3-s1'}
```

Observed public envelope:

```python
{'data': {'documentId': 'doc-1', 'status': 'PARSING'}, 'meta': {'requestId': 'req-e3-s1-resp', 'timestamp': '2026-03-09T10:15:00+00:00'}}
```

Assessment:

- Internal dispatch preserves provider metadata for downstream internal processing.
- Public output exposes only contract-safe fields.
- No `provider_payload_ref`, `provider_payload_hash`, or other internal keys appear in the public envelope.

## Outcome

- verification_status: `PASS`
- done_evidence: `Parse start follows the canonical contract-safe state transition; provider payload metadata remains internal-only and does not leak into the public response.`
- unblock_statement: `E3-S1 verification/evidence is ready for story closure review.`
