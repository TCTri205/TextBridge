# E6-S6 FE Safety Checks

- story: `E6-S6`
- issue: `TextBridge-urf.7.6.2`
- result: `pass`

## Runtime Touchpoints

- `apps/web/app/page.tsx`
- `packages/ui/src/index.tsx`

## Focused Verification

- `python -m unittest discover -s tests -p 'test_editor_canvas_invariants.py'` -> `16 tests passed`
- `python -m unittest discover -s tests -p 'test_web_editor_safety_shell.py'` -> `2 tests passed`

## Covered Safety Semantics

- unsaved local edits trigger `beforeunload` guard until save completes
- degraded-network state keeps local draft and surfaces retry guidance
- snapshot conflict keeps local draft and blocks blind auto-persist
- polling hint honors server-driven `Retry-After`
