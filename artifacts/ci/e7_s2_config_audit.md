# E7-S2 Config Audit

- canonical_profile: `local-8gb`
- pass: `true`
- sequencing_checkpoint: `E7-S2 config lock publish truoc memory/OOM suite E5-S7`

## Checks

- `profile`: `pass`
- `worker_concurrency`: `pass`
- `queue_prefetch`: `pass`
- `thread_caps`: `pass`
- `parse_profile`: `pass`
- `render_profile`: `pass`
- `parse_concurrency`: `pass`
- `render_concurrency`: `pass`
- `parse_prefetch`: `pass`
- `render_prefetch`: `pass`
- `validation_no_retry`: `pass`
- `timeout_guard_stops_retry`: `pass`
- `near_oom_retry_capped`: `pass`

## Canonical Paths

- `profile`: `packages\config\src\canonical-runtime-profile.json`
- `compose`: `infra\docker\compose.local-8gb.yml`
- `parse_worker`: `services\worker-parse\src\textbridge_worker_parse\main.py`
- `render_worker`: `services\worker-render\src\textbridge_worker_render\main.py`
