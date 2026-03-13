# E3-S6-T3 Verification Evidence - Authn/Authz + Workspace Isolation

## Context

- Issue: `TextBridge-urf.4.6.3` (`E3-S6-T3`)
- Story: `E3-S6` - Authn/authz + workspace isolation cho tat ca `/v2` handlers
- Sprint: `S3`
- Gate/Risk: `Security/access control`
- Verification timestamp: `2026-03-13T11:11:20.8915031+07:00`

## Scope

This artifact verifies the current repo-local implementation and focused contract tests for authn/authz and workspace isolation across the `/v2` handler slice covered in this repository: parse submission, layout patch, block retrieval, render submission, and job status lookup.

Out of scope for this verification artifact:

1. Live HTTP middleware wiring, token issuance, or staging environment deployment.
2. Frontend recovery UX for `401/403` responses.
3. Governance checklist changes outside this verification evidence.

## Verification Commands

### 1. Parse invariants

- Command: `python -m unittest discover -s tests -p test_parse_document_invariants.py`
- Result: `PASS`
- Summary: `13` tests passed.

Covered behaviors:

1. Parse requests reject unauthenticated callers as `401`.
2. Cross-workspace and cross-actor parse requests reject as `403`.
3. Reject paths do not mutate document state.
4. Accepted parse responses remain public-safe.

### 2. Job status invariants

- Command: `python -m unittest discover -s tests -p test_job_status_invariants.py`
- Result: `PASS`
- Summary: `7` tests passed.

Covered behaviors:

1. Job lookup rejects unauthenticated callers as `401`.
2. Job lookup rejects wrong workspace/actor scope as `403`.
3. Missing jobs stay distinguishable from forbidden access.
4. Public payloads remain scoped to the caller context.

### 3. Parse runtime contract suite

- Command: `python -m unittest discover -s tests -p test_parse_endpoint_runtime_contracts.py`
- Result: `PASS`
- Summary: `4` tests passed.

Covered behaviors:

1. Parse accepted envelope remains canonical.
2. `401/403` security failures stay public-safe.
3. Provider/internal fields remain excluded from public responses.

### 4. Job status runtime contract suite

- Command: `python -m unittest discover -s tests -p test_job_status_runtime_contracts.py`
- Result: `PASS`
- Summary: `4` tests passed.

Covered behaviors:

1. Safe job-status projection remains intact.
2. `401/403/404` semantics remain distinct and contract-safe.

### 5. Render runtime contract suite

- Command: `python -m unittest discover -s tests -p test_render_submit_runtime_contracts.py`
- Result: `PASS`
- Summary: `6` tests passed.

Covered behaviors:

1. Render submit rejects unauthenticated requests as `401` with canonical `ERROR_AUTH_REQUIRED`.
2. Cross-workspace or cross-actor access rejects as `403` with canonical `ERROR_FORBIDDEN_SCOPE`.
3. Forbidden requests do not leak active-job identifiers from another scope.
4. Audit records still capture reject-path context.

### 6. Blocks and layout runtime contract suites

- Command: `node --experimental-strip-types --test tests/blocks_runtime_contract.test.mjs tests/layout_patch_runtime_contract.test.mjs`
- Result: `PASS`
- Summary: `9` tests passed.

Covered behaviors:

1. `GET /v2/documents/{documentId}/blocks` rejects unauthenticated access before document lookup.
2. `GET /v2/documents/{documentId}/blocks` rejects out-of-scope access as `403`.
3. `PATCH /v2/documents/{documentId}/layout` rejects unauthenticated access as `401`.
4. `PATCH /v2/documents/{documentId}/layout` rejects wrong workspace/actor scope as `403`.
5. Existing payload/window/conflict semantics remain intact.

Execution note:

1. The Node test runner required `--experimental-strip-types` because these tests import repo `.ts` modules directly.
2. The same command hit sandbox `spawn EPERM`; rerunning outside the sandbox produced the passing result above.

### 7. Contract/source alignment spot-check

- Command: `rg -n "401|403|security:|workspace|ERROR_AUTH_REQUIRED|ERROR_FORBIDDEN_SCOPE|Authentication is required|Document access is outside caller scope" docs/04_API_Contracts/openapi.v2.1.full.yaml docs/04_API_Contracts/Schemas.md docs/04_API_Contracts/openapi.md docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md docs/implement_plan.md`
- Result: `PASS`

Confirmed source expectations:

1. `docs/04_API_Contracts/openapi.v2.1.full.yaml` declares `401/403` responses repeatedly across the `/v2` surface and applies top-level security requirements.
2. `docs/implement_plan.md` defines `E3-S6` with acceptance criteria `Cross-workspace access bi reject`.
3. `docs/04_API_Contracts/openapi.md` preserves the no-cross-workspace rule for list/read surfaces.
4. `docs/04_API_Contracts/Schemas.md` keeps public request/response and audit expectations aligned with caller/workspace scope.

## Acceptance Mapping

### Required output: Authn/authz + workspace isolation across all `/v2` handlers

Verified through focused runtime and invariant suites:

1. Parse, job-status, blocks, layout, and render flows all enforce caller authentication.
2. Resource-scoped handlers reject wrong workspace or actor scope before returning cross-tenant data.
3. Security failures use canonical `401/403` style responses without leaking internal/provider-only data.

### Verification: Isolation tests + negative auth cases

Verified by deterministic repo-local evidence:

1. All focused Python suites passed for parse, jobs, and render security paths.
2. The focused Node runtime suites passed for blocks and layout security paths.
3. Contract/source spot-check confirms the observed behavior matches the canonical docs.

### Done evidence: Cross-workspace access bi reject

Verified outcomes:

1. Cross-workspace parse, blocks, layout, job-status, and render access is rejected.
2. Unauthenticated access is rejected before business logic or document lookup where applicable.
3. Forbidden render rejects no longer expose another workspace's `activeJobId`.
4. Public error envelopes remain limited to canonical request/document context.

## Evidence Files

1. `apps/api/src/parse.ts`
2. `apps/api/src/jobs.ts`
3. `apps/api/src/blocks.ts`
4. `apps/api/src/layout.ts`
5. `apps/api/src/render.ts`
6. `tests/test_parse_document_invariants.py`
7. `tests/test_job_status_invariants.py`
8. `tests/test_parse_endpoint_runtime_contracts.py`
9. `tests/test_job_status_runtime_contracts.py`
10. `tests/test_render_submit_runtime_contracts.py`
11. `tests/blocks_runtime_contract.test.mjs`
12. `tests/layout_patch_runtime_contract.test.mjs`
13. `docs/09_Execution_Governance/E3-S6-T3_Verification_Evidence.md`
14. `artifacts/rc/_release_tag_/qa/e3-s6-t3_auth_workspace_verification.md`

## Residual Limits

1. This repo slice verifies deterministic handler/harness behavior, not live HTTP transport middleware or deployed auth providers.
2. Verification is limited to the `/v2` runtime surfaces represented in this repository; document list/upload/history surfaces require their own story-level evidence when implemented.
