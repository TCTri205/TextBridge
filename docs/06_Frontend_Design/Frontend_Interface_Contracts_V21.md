# Frontend Interface Contracts V2.1

---

## Purpose

Define implementation-ready TypeScript interfaces for frontend consumption of TextBridge V2.1 `/v2/` contracts.
This document is normative for UI DTO typing, error handling, state derivation, and conflict-safe editing behavior.

## Scope

- API DTO interfaces
- Query/mutation payloads
- Error/warning union typing
- Editor state derivation and job polling contracts
- Frontend-only view model contracts

---

## 1. Shared Scalar and Enum Types

```ts
export type DocumentStatusV2 =
  | 'UPLOADED'
  | 'PARSING'
  | 'LAYOUT_READY'
  | 'HAS_ACTIVE_RENDER_JOB'
  | 'COMPLETED'
  | 'FAILED';

export type SnapshotStatusV2 = 'DRAFT' | 'LOCKED' | 'ARCHIVED';

export type RenderJobStatusV2 = 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED';

export type BlockTypeV2 = 'TEXT' | 'FIGURE' | 'TABLE' | 'DECORATIVE';

export type RenderModeV2 = 'INPAINT_TELEA' | 'INPAINT_NS' | 'SOLID_PATCH' | 'AI_GEN';

export type QualityModeV2 = 'FAST' | 'ACCURATE';

export type DomainProfileV2 = 'UI' | 'MANGA';

export type WarningCodeV2 =
  | 'WARN_LOW_CONFIDENCE'
  | 'WARN_MISSING_CONFIDENCE'
  | 'WARN_RECTANGULAR_POLYGON_INFERRED'
  | 'WARN_MISSING_PAGE_GROUNDING'
  | 'WARN_FIGURE_BLOCK_NON_EDITABLE'
  | 'WARN_COMPLEX_BG'
  | 'WARN_OVERFLOW_UNRESOLVED';

export type WarningCodeRuntimeV2 = WarningCodeV2 | (string & {});

export type ErrorCodeV2 =
  | 'ERROR_MAPPING_FAILED'
  | 'ERROR_INVALID_POLYGON'
  | 'ERROR_PROVIDER_PAYLOAD_INVALID'
  | 'ERROR_PROVIDER_GROUNDING_INVALID'
  | 'ERROR_PROVIDER_PAGE_DIMENSIONS_MISSING'
  | 'ERROR_ANCHOR_NORMALIZATION_FAILED'
  | 'ERROR_RENDER_OVERFLOW'
  | 'ERROR_INPAINT_COMPLEXITY'
  | 'ERROR_CONTENT_POLICY_VIOLATION'
  | 'ERROR_IDEMPOTENCY_CONFLICT'
  | 'ERROR_SNAPSHOT_CONFLICT'
  | 'ERROR_RENDER_ALREADY_IN_PROGRESS'
  | 'ERROR_RATE_LIMIT_EXCEEDED'
  | 'ERROR_QUOTA_EXCEEDED'
  | 'ERROR_ADAPTER_NORMALIZATION_FAILED';

export type ErrorCodeRuntimeV2 = ErrorCodeV2 | (string & {});
```

---

## 2. Generic API Envelope

```ts
export interface ApiMetaV2 {
  requestId?: string;
  timestamp?: string;
}

export interface ApiDataEnvelopeV2<T> {
  data: T;
  meta: ApiMetaV2;
}

export interface ApiErrorV2 {
  code: ErrorCodeRuntimeV2;
  message: string;
  details?: Record<string, unknown>;
}

export interface ApiErrorEnvelopeV2 {
  error: ApiErrorV2;
}
```

---

## 3. Core DTO Interfaces

```ts
export interface BoundingBoxV2 {
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface NormalizedBoxV2 {
  left: number;
  top: number;
  right: number;
  bottom: number;
}

export type PolygonPointV2 = [number, number];
export type PolygonV2 = PolygonPointV2[];

export interface WarningV2 {
  code: WarningCodeRuntimeV2;
  message: string;
  blockId?: string;
}

export interface BlockV2 {
  id: string;
  page: number;
  blockType: BlockTypeV2;
  polygon: PolygonV2;
  boundingBox: BoundingBoxV2;
  normalizedBox?: NormalizedBoxV2;
  originalText: string;
  confidence?: number;
  readingOrder?: number;
  angle?: number;
  styleHints?: {
    fontSize?: number;
    fontColor?: string;
    isBold?: boolean;
    fontHint?: string | null;
    strokeHint?: string | null;
    shadowHint?: string | null;
    baseline?: string | null;
    direction?: string | null;
  };
  warnings?: WarningV2[];
  source?: {
    provider?: string;
    providerChunkId?: string | null;
    providerType?: string | null;
  };
}

export interface LayoutAnchorV2 {
  anchorId: string;
  blockId: string;
}

export interface MappingReportV2 {
  missingAnchors: string[];
  duplicateAnchors: string[];
  orphanAnchors: string[];
}

export interface LayoutDocumentV2 {
  snapshotId: string;
  baseSnapshotId?: string | null;
  documentId: string;
  markdown: string;
  anchors: LayoutAnchorV2[];
  status: SnapshotStatusV2;
  warnings?: WarningV2[];
  mappingReport?: MappingReportV2;
  totalPages?: number;
  loadedPageRange?: { from: number; to: number };
}

export interface DeterministicManifestV2 {
  provider: string;
  providerModelVersion: string;
  providerPayloadVersion: string;
  adapterVersion: string;
  layoutPolicyVersion: string;
  inpaintPolicyVersion: string;
  renderPolicyVersion: string;
  algoVersion: string;
  domainProfile: DomainProfileV2;
  runtimeFingerprint: string;
}

export interface OperatorMetadataV2 {
  validatorReportSummary?: {
    missingAnchorsCount: number;
    duplicateAnchorsCount: number;
    orphanAnchorsCount: number;
  };
  deterministicManifestSummary?: {
    layoutPolicyVersion: string;
    inpaintPolicyVersion: string;
    renderPolicyVersion: string;
    algoVersion: string;
    runtimeFingerprint: string;
  };
  telemetrySafeDiagnostics?: {
    budgetPressure?: boolean;
    memoryPressure?: boolean;
    queuePressureClass?: 'normal' | 'elevated' | 'critical';
  };
}

export interface RenderJobV2 {
  jobId: string;
  documentId?: string;
  snapshotId?: string;
  status: RenderJobStatusV2;
  claimVersion: number;
  progress: number;
  resultUrl?: string | null;
  warnings?: WarningV2[];
  fallbackApplied?: boolean;
  fallbackReason?: string | null;
  deterministicManifest?: DeterministicManifestV2;
  operatorMetadata?: OperatorMetadataV2;
  error?: ApiErrorV2;
}
```

---

## 4. Request Payload Interfaces

```ts
export interface UploadUrlRequestV2 {
  filename: string;
  contentType: string;
  sizeBytes: number;
}

export interface UploadUrlResponseV2 {
  uploadUrl: string;
  objectKey: string;
  expiresAt: string;
  requiredHeaders: Record<string, string>;
  maxSizeBytes: number;
  allowedContentTypes: string[];
}

export interface ParseDocumentRequestV2 {
  fileUrl: string;
  options?: {
    forceOcr?: boolean;
    providerHint?: string;
  };
}

export interface ParseDocumentAcceptedV2 {
  documentId: string;
  status: DocumentStatusV2;
}

export interface PatchLayoutRequestV2 {
  baseSnapshotId: string;
  markdown: string;
  persistAsSnapshot: true;
}

export interface RenderRequestV2 {
  snapshotId: string;
  renderMode: RenderModeV2;
  qualityMode: QualityModeV2;
  domainProfile: DomainProfileV2;
  webhookUrl?: string;
}
```

---

## 5. Response Payload Interfaces

```ts
export interface DocumentSummaryV2 {
  documentId: string;
  filename: string;
  status: DocumentStatusV2;
  activeJobId?: string | null;
  currentSnapshotId?: string | null;
  createdAt: string;
  updatedAt: string;
}

export interface DocumentListDataV2 {
  items: DocumentSummaryV2[];
  page: number;
  pageSize: number;
  total: number;
}

export interface SnapshotHistoryItemV2 {
  snapshotId: string;
  status: SnapshotStatusV2;
  version: number;
  createdAt: string;
}

export interface JobHistoryItemV2 {
  jobId: string;
  status: RenderJobStatusV2;
  createdAt: string;
  completedAt?: string | null;
}

export interface DocumentHistoryV2 {
  documentId: string;
  snapshots: SnapshotHistoryItemV2[];
  jobs: JobHistoryItemV2[];
}

export interface BlocksDataV2 {
  documentId: string;
  blocks: BlockV2[];
  totalPages?: number;
  loadedPageRange?: { from: number; to: number };
}

export type UploadUrlEnvelopeV2 = ApiDataEnvelopeV2<UploadUrlResponseV2>;
export type ParseDocumentEnvelopeV2 = ApiDataEnvelopeV2<ParseDocumentAcceptedV2>;
export type DocumentListEnvelopeV2 = ApiDataEnvelopeV2<DocumentListDataV2>;
export type DocumentHistoryEnvelopeV2 = ApiDataEnvelopeV2<DocumentHistoryV2>;
export type LayoutEnvelopeV2 = ApiDataEnvelopeV2<LayoutDocumentV2>;
export type BlocksEnvelopeV2 = ApiDataEnvelopeV2<BlocksDataV2>;
export type RenderJobEnvelopeV2 = ApiDataEnvelopeV2<RenderJobV2>;
```

---

## 6. Error-Detail Specializations (Frontend Narrowing)

```ts
export interface SnapshotConflictDetailsV2 {
  expectedSnapshotId: string;
  providedBaseSnapshotId: string;
  latestSnapshotId: string;
}

export interface MappingFailedDetailsV2 {
  missingAnchors: string[];
  duplicateAnchors: string[];
  orphanAnchors: string[];
}

export interface RenderAlreadyInProgressDetailsV2 {
  documentId: string;
  activeJobId: string;
  activeJobStatus: 'PENDING' | 'RUNNING';
}

export type SnapshotConflictErrorV2 = ApiErrorV2 & {
  code: 'ERROR_SNAPSHOT_CONFLICT';
  details: SnapshotConflictDetailsV2;
};

export type MappingFailedErrorV2 = ApiErrorV2 & {
  code: 'ERROR_MAPPING_FAILED';
  details: MappingFailedDetailsV2;
};

export type RenderAlreadyInProgressErrorV2 = ApiErrorV2 & {
  code: 'ERROR_RENDER_ALREADY_IN_PROGRESS';
  details: RenderAlreadyInProgressDetailsV2;
};
```

---

## 7. Query and Mutation Contracts

```ts
export interface ListDocumentsQueryV2 {
  page?: number;
  pageSize?: number;
  status?: DocumentStatusV2;
}

export interface GetBlocksQueryV2 {
  pageStart?: number;
  pageEnd?: number;
  pageSize?: number;
}

export interface RequestContextHeadersV2 {
  Authorization: `Bearer ${string}`;
  'X-Workspace-Id': string;
  'Idempotency-Key'?: string;
}

export interface RenderRequestHeadersV2 extends RequestContextHeadersV2 {
  'Idempotency-Key': string;
}
```

---

## 8. Editor Runtime ViewModel Contracts

```ts
export interface EditorV21State {
  documentId: string;
  currentSnapshotId: string | null;
  baseSnapshotId: string | null;
  layoutMarkdown: string;
  serverMarkdown: string;
  selectedBlockId: string | null;
  hoveredBlockId: string | null;
  isMappingValid: boolean;
  hasUnsavedChanges: boolean;
  saveStatus: 'idle' | 'debouncing' | 'saving' | 'saved' | 'conflict' | 'error';
  mappingReport: MappingReportV2;
  snapshotStatus: SnapshotStatusV2 | null;
  documentStatus: DocumentStatusV2 | null;
  jobStatus: RenderJobStatusV2 | null;
  activeJobId: string | null;
  renderActionState:
    | 'enabled'
    | 'blocked_by_validator'
    | 'blocked_by_lock'
    | 'blocked_by_active_job';
  syncStatus: 'in_sync' | 'stale_local' | 'stale_server' | 'merging';
  domainProfile: DomainProfileV2 | null;
  userMode: 'EDITOR' | 'OPERATOR';
}
```

Derived rule contract (must be deterministic):

```ts
export interface ComputeRenderActionStateInput {
  isMappingValid: boolean;
  snapshotStatus: SnapshotStatusV2 | null;
  activeJobStatus: RenderJobStatusV2 | null;
}

export type ComputeRenderActionState = (
  input: ComputeRenderActionStateInput
) => EditorV21State['renderActionState'];
```

Expected behavior:

- invalid mapping => `blocked_by_validator`
- snapshot `LOCKED` or `ARCHIVED` => `blocked_by_lock`
- active job `PENDING|RUNNING` => `blocked_by_active_job`
- otherwise => `enabled`

---

## 9. Polling Contract

```ts
export interface JobPollingPolicyV2 {
  pendingMs: number; // 2000-3000
  runningMs: number; // 1000-2000
  backgroundMultiplier: number; // >= 3
}

export interface JobPollingServerHintsV2 {
  retryAfterSeconds?: number;
}

export interface JobPollingStateV2 {
  jobId: string;
  status: RenderJobStatusV2;
  nextPollInMs: number;
  isBackground: boolean;
  serverHints?: JobPollingServerHintsV2;
}
```

Server-driven polling rule:

- If `GET /v2/jobs/{jobId}` returns `Retry-After`, frontend must use it as authoritative poll delay.
- Local cadence (`pendingMs`/`runningMs`) is fallback only when `Retry-After` is absent.
- Background multiplier still applies when no server hint is present.

---

## 10. Conflict and Recovery Flow Contract

When `PATCH /layout` returns `ERROR_SNAPSHOT_CONFLICT`, frontend must:

1. Keep local draft unchanged.
2. Set `saveStatus='conflict'` and `syncStatus='stale_local'`.
3. Block auto-persist until user chooses refresh or merge.
4. Use `details.expectedSnapshotId`, `details.providedBaseSnapshotId`, `details.latestSnapshotId` to render conflict UI.

---

## 11. DTO <-> State Mapping (Normative)

| API DTO source | Editor state target |
| :-- | :-- |
| `layout.snapshotId` | `currentSnapshotId`, `baseSnapshotId` (seed value for next PATCH precondition token) |
| `layout.markdown` | `serverMarkdown` and initial `layoutMarkdown` |
| `layout.status` | `snapshotStatus` |
| `layout.mappingReport` | `mappingReport` |
| `job.status` | `jobStatus` |
| `job.jobId` | `activeJobId` |

---

## 12. Forward Compatibility Rules

- Unknown `WARN_*` must be renderable as generic warning UI.
- Unknown optional fields in `data` must not break parsing.
- Unknown `ERROR_*` should map to generic error surface with preserved `message` and raw `details`.

---

## 13. Alignment References

- `docs/04_API_Contracts/openapi.v2.1.full.yaml`
- `docs/04_API_Contracts/Enums_and_Error_Registry.md`
- `docs/02_Architecture/Data_Flow_and_States.md`
- `docs/06_Frontend_Design/Component_Architecture.md`
