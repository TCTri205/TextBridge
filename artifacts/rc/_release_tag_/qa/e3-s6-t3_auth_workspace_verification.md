# E3-S6-T3 RC Verification Summary - Authn/Authz + Workspace Isolation

- Issue: `TextBridge-urf.4.6.3`
- Story: `E3-S6`
- Date: `2026-03-13`
- Result: `PASS`

## Commands

1. `python -m unittest discover -s tests -p test_parse_document_invariants.py`
2. `python -m unittest discover -s tests -p test_job_status_invariants.py`
3. `python -m unittest discover -s tests -p test_parse_endpoint_runtime_contracts.py`
4. `python -m unittest discover -s tests -p test_job_status_runtime_contracts.py`
5. `python -m unittest discover -s tests -p test_render_submit_runtime_contracts.py`
6. `node --experimental-strip-types --test tests/blocks_runtime_contract.test.mjs tests/layout_patch_runtime_contract.test.mjs`
7. `rg -n "401|403|security:|workspace|ERROR_AUTH_REQUIRED|ERROR_FORBIDDEN_SCOPE|Authentication is required|Document access is outside caller scope" docs/04_API_Contracts/openapi.v2.1.full.yaml docs/04_API_Contracts/Schemas.md docs/04_API_Contracts/openapi.md docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md docs/implement_plan.md`

## Outcome

1. Focused suites passed for parse, jobs, render, blocks, and layout auth/workspace enforcement.
2. Unauthenticated requests are rejected as `401`.
3. Cross-workspace or wrong-actor access is rejected as `403`.
4. Render forbidden-path behavior avoids leaking `activeJobId` across scopes.
5. Canonical docs remain aligned on `/v2` security and workspace-safety expectations.

## Notes

1. The Node runtime tests required `--experimental-strip-types` because they import `.ts` modules directly.
2. Sandbox execution blocked the Node test runner with `spawn EPERM`; the passing result was captured by rerunning the same command outside the sandbox.
