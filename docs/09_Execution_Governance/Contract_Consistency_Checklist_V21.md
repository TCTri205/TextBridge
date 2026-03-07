# Contract Consistency Checklist V2.1

---

## Purpose

PR review checklist to prevent contract drift across Backend, Frontend, QA, and Docs for TextBridge V2.1 MVP.

## Scope

- `/v2/` public API contracts
- DB lifecycle invariants that impact API semantics
- Frontend interface and runtime behavior alignment
- QA evidence for contract-safe rollout

---

## 1. Required References in Every Contract-Impact PR

PR must explicitly mention impacted files (if applicable):

- `docs/04_API_Contracts/openapi.v2.1.full.yaml`
- `docs/04_API_Contracts/Schemas.md`
- `docs/04_API_Contracts/Enums_and_Error_Registry.md`
- `docs/04_API_Contracts/jsonschema/*.json`
- `docs/03_Database_Design/Database_Physical_Schema_V21.md`
- `docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md`

---

## 2. Backend Checklist (Owner: API/DB)

- [ ] Public endpoint change reflected in `openapi.v2.1.full.yaml`.
- [ ] Added/changed field has type, nullability, and semantics documented.
- [ ] Error response code belongs to canonical `ERROR_*` registry only.
- [ ] Warning response code belongs to canonical `WARN_*` registry only.
- [ ] `PATCH /layout` keeps required `baseSnapshotId` semantics.
- [ ] `ERROR_SNAPSHOT_CONFLICT` still returns:
  - `expectedSnapshotId`
  - `providedBaseSnapshotId`
  - `latestSnapshotId`
- [ ] `POST /v2/render` still enforces idempotency scope and active-job guard.
- [ ] `ERROR_RENDER_ALREADY_IN_PROGRESS` semantics unchanged.
- [ ] No internal-only fields leaked to public API (lease token, internal retry traces, raw provider payload).
- [ ] DB changes preserve lifecycle invariants (`DRAFT -> LOCKED -> ARCHIVED`, single active render job).

---

## 3. Frontend Checklist (Owner: FE)

- [ ] TS interfaces updated in `Frontend_Interface_Contracts_V21.md` (or confirmed unchanged).
- [ ] UI still treats anchor token `[Text]{#block_id}` as canonical editing unit.
- [ ] Conflict handling for `ERROR_SNAPSHOT_CONFLICT` remains refresh/merge-safe (no silent overwrite).
- [ ] Render CTA state derivation still follows validator + lock + active-job semantics.
- [ ] Unknown optional fields do not crash parsing.
- [ ] Unknown `WARN_*` renders via generic warning fallback.
- [ ] Unknown `ERROR_*` renders via generic error fallback with message/details preserved.

---

## 4. QA Checklist (Owner: QA)

- [ ] Contract drift check executed (OpenAPI/schema artifacts current).
- [ ] Positive/negative API contract tests updated for modified endpoint.
- [ ] Snapshot conflict test cases pass.
- [ ] Idempotency conflict and replay test cases pass.
- [ ] Active render in-progress conflict test cases pass.
- [ ] No warning/error code drift against canonical registry.
- [ ] RC evidence updated if release-critical behavior changed.

---

## 5. Release Gate Quick Mapping

- G-01: OpenAPI + contract drift checks
- G-02: Cross-doc consistency
- G-04/G-05/G-06: idempotency, active-job, snapshot conflict lifecycle
- G-07/G-10: deterministic and memory-safe behavior impact
- G-11/G-12: webhook security and redaction impact

---

## 6. PR Template Snippet (Copy/Paste)

```md
## Contract Impact
- Endpoints changed:
- Schemas changed:
- Error/Warning codes changed:

## Consistency Checks
- [ ] openapi.v2.1.full.yaml updated
- [ ] jsonschema bundle updated
- [ ] frontend interfaces aligned
- [ ] DB physical schema aligned (if needed)
- [ ] tests for conflict/idempotency/active-job updated
```

---

## 7. Pass/Fail Rule

- Pass: all applicable checklist items checked with evidence links.
- Fail: any canonical enum/error/warning drift, missing conflict semantics, or undocumented public payload change.
