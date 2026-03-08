# Database Physical Schema V2.1 (MVP)

---

## Purpose

Define implementation-ready PostgreSQL physical schema for TextBridge V2.1 MVP.
This file is the backend execution companion to `Database_Schema.md` and aligns with `/v2/` contracts.

## Scope

- PostgreSQL 15+
- Core and operational tables
- Column-level types, nullability, defaults
- Constraints, indexes, foreign keys, trigger contracts

---

## 1. Canonical Enums (DB)

```sql
CREATE TYPE document_status_v2 AS ENUM (
  'UPLOADED',
  'PARSING',
  'LAYOUT_READY',
  'HAS_ACTIVE_RENDER_JOB',
  'COMPLETED',
  'FAILED'
);

CREATE TYPE snapshot_status_v2 AS ENUM ('DRAFT', 'LOCKED', 'ARCHIVED');

CREATE TYPE render_job_status_v2 AS ENUM ('PENDING', 'RUNNING', 'COMPLETED', 'FAILED');

CREATE TYPE block_type_v2 AS ENUM ('TEXT', 'FIGURE', 'TABLE', 'DECORATIVE');

CREATE TYPE domain_profile_v2 AS ENUM ('UI', 'MANGA');

CREATE TYPE webhook_delivery_status_v2 AS ENUM ('PENDING', 'DELIVERING', 'DELIVERED', 'DEAD_LETTER');
```

---

## 2. Core Tables

### 2.1 `workspaces`

| column | type | null | default | notes |
| :-- | :-- | :--: | :-- | :-- |
| id | uuid | no | gen_random_uuid() | PK |
| name | text | no | - | unique business name per org scope |
| created_at | timestamptz | no | now() | |
| updated_at | timestamptz | no | now() | |

Constraints:

- `PRIMARY KEY (id)`

Indexes:

- `CREATE INDEX idx_workspaces_created_at ON workspaces(created_at);`

### 2.2 `documents`

| column | type | null | default | notes |
| :-- | :-- | :--: | :-- | :-- |
| id | uuid | no | gen_random_uuid() | PK |
| workspace_id | uuid | no | - | FK -> workspaces.id |
| filename | text | no | - | |
| status | document_status_v2 | no | 'UPLOADED' | source-of-truth state |
| current_snapshot_id | uuid | yes | null | FK -> document_layout_snapshots.id |
| last_completed_snapshot_id | uuid | yes | null | FK -> document_layout_snapshots.id |
| active_render_job_id | uuid | yes | null | FK -> render_jobs.id |
| status_reason_code | text | yes | null | optional machine code |
| created_at | timestamptz | no | now() | |
| updated_at | timestamptz | no | now() | |

Constraints:

- `PRIMARY KEY (id)`
- `FOREIGN KEY (workspace_id) REFERENCES workspaces(id) ON DELETE RESTRICT`
- `FOREIGN KEY (current_snapshot_id) REFERENCES document_layout_snapshots(id) ON DELETE RESTRICT`
- `FOREIGN KEY (last_completed_snapshot_id) REFERENCES document_layout_snapshots(id) ON DELETE RESTRICT`
- `FOREIGN KEY (active_render_job_id) REFERENCES render_jobs(id) ON DELETE RESTRICT`

Indexes:

- `CREATE INDEX idx_documents_workspace_id ON documents(workspace_id);`
- `CREATE INDEX idx_documents_workspace_status ON documents(workspace_id, status);`

### 2.3 `document_pages`

| column | type | null | default | notes |
| :-- | :-- | :--: | :-- | :-- |
| id | uuid | no | gen_random_uuid() | PK |
| document_id | uuid | no | - | FK -> documents.id |
| page_number | integer | no | - | zero-based page |
| width_px | integer | no | - | > 0 |
| height_px | integer | no | - | > 0 |
| created_at | timestamptz | no | now() | |

Constraints:

- `PRIMARY KEY (id)`
- `UNIQUE (document_id, page_number)`
- `CHECK (page_number >= 0)`
- `CHECK (width_px > 0 AND height_px > 0)`
- `FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE`

### 2.4 `document_blocks`

| column | type | null | default | notes |
| :-- | :-- | :--: | :-- | :-- |
| id | uuid | no | gen_random_uuid() | PK |
| document_id | uuid | no | - | FK -> documents.id |
| block_id | text | no | - | canonical stable id (`block_...`) |
| page | integer | no | - | zero-based page |
| block_type | block_type_v2 | no | - | |
| polygon | jsonb | no | - | canonical geometry |
| bounding_box_json | jsonb | no | - | derived helper |
| normalized_box | jsonb | yes | null | optional |
| original_text | text | no | '' | |
| confidence | numeric(5,4) | yes | null | 0..1 |
| angle | numeric(7,3) | yes | null | |
| reading_order | integer | yes | null | |
| style_hints | jsonb | yes | null | |
| warnings_json | jsonb | no | '[]'::jsonb | warning codes/messages |
| source_provider | text | yes | null | |
| source_chunk_id | text | yes | null | |
| source_type | text | yes | null | |
| created_at | timestamptz | no | now() | |
| updated_at | timestamptz | no | now() | |

Constraints:

- `PRIMARY KEY (id)`
- `UNIQUE (document_id, block_id)`
- `CHECK (page >= 0)`
- `CHECK (confidence IS NULL OR (confidence >= 0 AND confidence <= 1))`
- `CHECK (jsonb_typeof(polygon) = 'array')`
- `FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE RESTRICT`

Indexes:

- `CREATE INDEX idx_document_blocks_document_page ON document_blocks(document_id, page);`
- `CREATE INDEX idx_document_blocks_type ON document_blocks(document_id, block_type);`

### 2.5 `document_layout_snapshots`

| column | type | null | default | notes |
| :-- | :-- | :--: | :-- | :-- |
| id | uuid | no | gen_random_uuid() | PK |
| document_id | uuid | no | - | FK -> documents.id |
| version | integer | no | - | per-document monotonic |
| base_snapshot_id | uuid | yes | null | edit chain pointer |
| markdown_content | text | no | - | public source of truth |
| anchor_map | jsonb | no | - | projection from markdown |
| validator_report_json | jsonb | no | '{}'::jsonb | missing/duplicate/orphan |
| status | snapshot_status_v2 | no | 'DRAFT' | source-of-truth lifecycle |
| is_read_only | boolean | no | false | synced by trigger from status |
| lock_reason | text | yes | null | |
| locked_at | timestamptz | yes | null | |
| archived_at | timestamptz | yes | null | |
| created_at | timestamptz | no | now() | |
| updated_at | timestamptz | no | now() | |

Constraints:

- `PRIMARY KEY (id)`
- `UNIQUE (document_id, version)`
- `FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE RESTRICT`
- `FOREIGN KEY (base_snapshot_id) REFERENCES document_layout_snapshots(id) ON DELETE RESTRICT`

Indexes:

- `CREATE INDEX idx_snapshots_document_status ON document_layout_snapshots(document_id, status);`
- `CREATE INDEX idx_snapshots_document_created_at ON document_layout_snapshots(document_id, created_at DESC);`

### 2.6 `block_revisions`

| column | type | null | default | notes |
| :-- | :-- | :--: | :-- | :-- |
| id | uuid | no | gen_random_uuid() | PK |
| block_id | uuid | no | - | FK -> document_blocks.id |
| snapshot_id | uuid | no | - | FK -> document_layout_snapshots.id |
| base_snapshot_id | uuid | yes | null | optional chain reference |
| revision_group_id | uuid | yes | null | group one patch operation |
| actor_id | text | yes | null | |
| edit_source | text | no | - | USER_MARKDOWN/API_PATCH/SYSTEM_NORMALIZATION |
| previous_text | text | no | '' | |
| new_text | text | no | '' | |
| created_at | timestamptz | no | now() | |

Constraints:

- `PRIMARY KEY (id)`
- `FOREIGN KEY (block_id) REFERENCES document_blocks(id) ON DELETE RESTRICT`
- `FOREIGN KEY (snapshot_id) REFERENCES document_layout_snapshots(id) ON DELETE RESTRICT`

Indexes:

- `CREATE INDEX idx_block_revisions_snapshot_id ON block_revisions(snapshot_id);`

### 2.7 `render_jobs`

| column | type | null | default | notes |
| :-- | :-- | :--: | :-- | :-- |
| id | uuid | no | gen_random_uuid() | PK |
| workspace_id | uuid | no | - | FK -> workspaces.id |
| document_id | uuid | no | - | FK -> documents.id |
| snapshot_id | uuid | no | - | FK -> document_layout_snapshots.id |
| endpoint | text | no | '/v2/render' | idempotency scope part |
| actor_id | text | no | - | idempotency scope part |
| request_hash | text | no | - | business hash |
| idempotency_key_hash | text | no | - | incoming key hash |
| status | render_job_status_v2 | no | 'PENDING' | |
| render_mode | text | no | - | canonical render mode |
| quality_mode | text | no | - | FAST/ACCURATE |
| domain_profile | domain_profile_v2 | no | - | UI/MANGA |
| progress | integer | no | 0 | 0..100 |
| result_url | text | yes | null | |
| error_code | text | yes | null | ERROR_* terminal only |
| error_message | text | yes | null | |
| fallback_applied | boolean | no | false | |
| fallback_reason | text | yes | null | |
| deterministic_manifest_json | jsonb | no | - | required for RC runs |
| lease_expires_at | timestamptz | yes | null | |
| last_heartbeat_at | timestamptz | yes | null | |
| worker_lease_token | text | yes | null | internal only |
| claim_version | bigint | no | 0 | fencing counter |
| attempt_count | integer | no | 0 | retry count |
| superseded_by_job_id | uuid | yes | null | optional pointer |
| terminal_written_at | timestamptz | yes | null | |
| last_claimed_at | timestamptz | yes | null | |
| created_at | timestamptz | no | now() | |
| updated_at | timestamptz | no | now() | |

Constraints:

- `PRIMARY KEY (id)`
- `CHECK (progress >= 0 AND progress <= 100)`
- `FOREIGN KEY (workspace_id) REFERENCES workspaces(id) ON DELETE RESTRICT`
- `FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE RESTRICT`
- `FOREIGN KEY (snapshot_id) REFERENCES document_layout_snapshots(id) ON DELETE RESTRICT`
- `FOREIGN KEY (superseded_by_job_id) REFERENCES render_jobs(id) ON DELETE RESTRICT`

Indexes:

- `CREATE UNIQUE INDEX uq_render_jobs_active_per_document ON render_jobs(document_id) WHERE status IN ('PENDING', 'RUNNING');`
- `CREATE UNIQUE INDEX uq_render_jobs_idempotency_key_scope ON render_jobs(workspace_id, endpoint, actor_id, idempotency_key_hash);`
- `CREATE INDEX idx_render_jobs_request_scope_hash ON render_jobs(workspace_id, endpoint, actor_id, request_hash);`
- `CREATE INDEX idx_render_jobs_status_lease ON render_jobs(status, lease_expires_at);`
- `CREATE INDEX idx_render_jobs_doc_created_at ON render_jobs(document_id, created_at DESC);`
- `CREATE INDEX idx_render_jobs_fencing ON render_jobs(id, claim_version, worker_lease_token);`

---

## 3. Adapter and Trace Tables

### 3.1 `extraction_ingestions`

| column | type | null | default | notes |
| :-- | :-- | :--: | :-- | :-- |
| id | uuid | no | gen_random_uuid() | PK |
| document_id | uuid | no | - | FK -> documents.id |
| provider | text | no | - | |
| provider_payload_version | text | no | - | |
| payload_url | text | no | - | object pointer only |
| payload_hash | text | no | - | required |
| adapter_version | text | no | - | |
| reprocess_reason | text | yes | null | |
| normalization_status | text | no | - | COMPLETED/FAILED |
| duration_ms | integer | yes | null | |
| credit_usage | integer | yes | null | |
| created_at | timestamptz | no | now() | |

Constraints/indexes:

- `UNIQUE (document_id, payload_hash, adapter_version)`
- `FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE RESTRICT`

### 3.2 `adapter_events`

| column | type | null | default |
| :-- | :-- | :--: | :-- |
| id | uuid | no | gen_random_uuid() |
| ingestion_id | uuid | no | - |
| event_type | text | no | - |
| code | text | no | - |
| details_json | jsonb | no | '{}'::jsonb |
| created_at | timestamptz | no | now() |

- `FOREIGN KEY (ingestion_id) REFERENCES extraction_ingestions(id) ON DELETE RESTRICT`

### 3.3 `processing_cache_index`

| column | type | null | default |
| :-- | :-- | :--: | :-- |
| id | uuid | no | gen_random_uuid() |
| workspace_id | uuid | no | - |
| document_id | uuid | no | - |
| snapshot_id | uuid | no | - |
| block_id | uuid | yes | null |
| cache_key | text | no | - |
| cache_type | text | no | - |
| algo_version | text | no | - |
| artifact_size_bytes | bigint | no | 0 |
| eviction_priority | integer | no | 0 |
| expires_at | timestamptz | no | - |
| last_accessed_at | timestamptz | no | now() |
| created_at | timestamptz | no | now() |

- `UNIQUE (cache_key)`
- `FOREIGN KEY (snapshot_id) REFERENCES document_layout_snapshots(id) ON DELETE CASCADE`
- `CREATE INDEX idx_cache_lookup ON processing_cache_index(snapshot_id, block_id, cache_type, algo_version);`
- `CREATE INDEX idx_cache_workspace_eviction ON processing_cache_index(workspace_id, expires_at, last_accessed_at);`

### 3.4 `document_transition_audit_logs`

| column | type | null | default |
| :-- | :-- | :--: | :-- |
| id | uuid | no | gen_random_uuid() |
| workspace_id | uuid | no | - |
| document_id | uuid | no | - |
| snapshot_id | uuid | yes | null |
| job_id | uuid | yes | null |
| entity_type | text | no | - |
| entity_id | text | no | - |
| from_state | text | yes | null |
| to_state | text | yes | null |
| event_code | text | no | - |
| reason_code | text | yes | null |
| details_json | jsonb | no | '{}'::jsonb |
| actor_id | text | yes | null |
| actor_type | text | no | 'SYSTEM' |
| claim_version | bigint | yes | null |
| created_at | timestamptz | no | now() |

- `FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE RESTRICT`
- `FOREIGN KEY (job_id) REFERENCES render_jobs(id) ON DELETE RESTRICT`
- `CREATE INDEX idx_audit_document_created_at ON document_transition_audit_logs(document_id, created_at DESC);`
- `CREATE INDEX idx_audit_job_created_at ON document_transition_audit_logs(job_id, created_at DESC);`

### 3.5 `webhook_deliveries`

| column | type | null | default |
| :-- | :-- | :--: | :-- |
| id | uuid | no | gen_random_uuid() |
| workspace_id | uuid | no | - |
| document_id | uuid | no | - |
| job_id | uuid | no | - |
| event_type | text | no | - |
| callback_url | text | no | - |
| status | webhook_delivery_status_v2 | no | 'PENDING' |
| payload_hash | text | no | - |
| signature_version | text | no | - |
| max_attempts | integer | no | 3 |
| attempt_count | integer | no | 0 |
| next_retry_at | timestamptz | yes | null |
| delivered_at | timestamptz | yes | null |
| dead_lettered_at | timestamptz | yes | null |
| last_error_code | text | yes | null |
| last_error_message | text | yes | null |
| created_at | timestamptz | no | now() |
| updated_at | timestamptz | no | now() |

- `FOREIGN KEY (job_id) REFERENCES render_jobs(id) ON DELETE RESTRICT`
- `FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE RESTRICT`
- `CREATE INDEX idx_webhook_deliveries_next_retry ON webhook_deliveries(status, next_retry_at) WHERE status IN ('PENDING', 'DELIVERING');`

### 3.6 `webhook_delivery_attempts`

| column | type | null | default |
| :-- | :-- | :--: | :-- |
| id | uuid | no | gen_random_uuid() |
| delivery_id | uuid | no | - |
| attempt_no | integer | no | - |
| request_headers_json | jsonb | no | '{}'::jsonb |
| request_body_hash | text | no | - |
| response_status | integer | yes | null |
| response_body_redacted | text | yes | null |
| network_error_code | text | yes | null |
| duration_ms | integer | yes | null |
| scheduled_at | timestamptz | no | now() |
| sent_at | timestamptz | yes | null |
| finished_at | timestamptz | yes | null |
| decision | text | no | - |

- `FOREIGN KEY (delivery_id) REFERENCES webhook_deliveries(id) ON DELETE CASCADE`
- `UNIQUE (delivery_id, attempt_no)`

---

## 4. Trigger Contracts (Mandatory)

1. Snapshot status/read-only sync trigger:
   - `DRAFT -> is_read_only=false`
   - `LOCKED|ARCHIVED -> is_read_only=true`

2. Snapshot immutable trigger:
   - Block business updates/deletes when `status='ARCHIVED'`.

3. Snapshot forward-only transition trigger:
   - Allow only `DRAFT -> LOCKED -> ARCHIVED`.

4. Stale-write guard trigger/function:
   - Reject layout patch if `base_snapshot_id` does not match `documents.current_snapshot_id`.
   - API must map to `ERROR_SNAPSHOT_CONFLICT`.

5. Render ownership fencing write-check:
   - Terminal writes require latest `worker_lease_token` and `claim_version`.

6. Document active-job consistency trigger:
   - `documents.active_render_job_id` must reference `PENDING|RUNNING` job only.

---

## 5. API <-> DB Field Mapping (Normative)

| API field (camelCase) | DB field (snake_case) |
| :-- | :-- |
| snapshotId | snapshot_id |
| baseSnapshotId | base_snapshot_id |
| claimVersion | claim_version |
| eventType | event_type |
| resultUrl | result_url |
| fallbackApplied | fallback_applied |
| fallbackReason | fallback_reason |
| idempotencyKey | idempotency_key_hash (hashed at boundary) |

Idempotency scope note:

- Canonical business scope remains `workspace + endpoint + actor + request_hash`.
- DB persists both `request_hash` and `idempotency_key_hash`.
- `request_hash` uniqueness in tenant scope (`workspace_id + endpoint + actor_id + request_hash`) is the replay source of truth.
- `idempotency_key_hash` uniqueness in tenant scope (`workspace_id + endpoint + actor_id + idempotency_key_hash`) enforces key-reuse conflict detection.
- `request_hash` and `idempotency_key_hash` are not interchangeable; conflict/replay logic must evaluate both.

---

## 6. Retention Baseline (Operational)

- 7 years: archived snapshots, block revisions, render job metadata, transition audits, webhook delivery lifecycle metadata.
- 30-90 days: provider raw payload objects (pointer target), cache artifacts, temporary debug artifacts.
- Webhook attempts: 30-90 days, redacted response payload only.

---

## 7. Implementation Notes

- All tables should include standard `updated_at` trigger where mutable.
- Partitioning is optional for MVP; recommended first candidate is `document_transition_audit_logs` by month.
- Any schema change that touches enums/status contracts must be synchronized with:
  - `docs/04_API_Contracts/Enums_and_Error_Registry.md`
  - `docs/04_API_Contracts/openapi.v2.1.full.yaml`
  - `docs/02_Architecture/Data_Flow_and_States.md`
