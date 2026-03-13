import {
  evaluateLayoutPatch,
  parseSnapshotStatus,
  validateReadOnlySync,
  type SnapshotStatus,
} from "../../../packages/contracts/src/index.ts";

export interface LayoutDocumentRecord {
  document_id: string;
  workspace_id: string;
  actor_id: string;
  snapshot_id: string;
  status: SnapshotStatus;
  is_read_only: boolean;
  markdown: string;
  base_snapshot_id?: string | null;
}

export interface LayoutPatchRequest {
  request_id: string;
  document_id: string;
  workspace_id: string;
  actor_id: string;
  authenticated: boolean;
  base_snapshot_id: string;
  markdown: string;
  persist_as_snapshot: boolean;
}

export interface LayoutPatchAcceptedEnvelope {
  data: {
    documentId: string;
    snapshotId: string;
    baseSnapshotId: string;
    status: SnapshotStatus;
    isReadOnly: boolean;
    markdown: string;
    persistAsSnapshot: boolean;
  };
  meta: {
    requestId: string;
    timestamp: string;
  };
}

export interface LayoutPatchConflictEnvelope {
  error: {
    code: "ERROR_SNAPSHOT_CONFLICT";
    message: string;
    details: {
      requestId: string;
      expectedSnapshotId: string;
      providedBaseSnapshotId: string | null;
      latestSnapshotId: string;
    };
  };
}

export interface LayoutPatchAuthErrorEnvelope {
  error: {
    code: "ERROR_AUTH_REQUIRED" | "ERROR_FORBIDDEN_SCOPE";
    message: string;
    details: {
      requestId: string;
      documentId: string;
    };
  };
}

export interface LayoutPatchDecision {
  action: "accept" | "reject";
  status_code: 200 | 401 | 403 | 409;
  reason: "layout_patch_applied" | "unauthenticated" | "forbidden_scope" | "snapshot_conflict";
  document?: LayoutDocumentRecord;
  response: LayoutPatchAcceptedEnvelope | LayoutPatchConflictEnvelope | LayoutPatchAuthErrorEnvelope;
}

export interface LayoutDocumentRepository {
  getCurrentByDocumentId(documentId: string): LayoutDocumentRecord | undefined;
  save(document: LayoutDocumentRecord): LayoutDocumentRecord;
}

export class LayoutPatchContractError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "LayoutPatchContractError";
  }
}

function requireNonEmpty(value: string, fieldName: string): string {
  if (typeof value !== "string") {
    throw new LayoutPatchContractError(`${fieldName} must be a string`);
  }
  const normalized = value.trim();
  if (!normalized) {
    throw new LayoutPatchContractError(`${fieldName} must be non-empty`);
  }
  return normalized;
}

function normalizeDocumentRecord(document: LayoutDocumentRecord): LayoutDocumentRecord {
  const normalized: LayoutDocumentRecord = {
    document_id: requireNonEmpty(document.document_id, "document_id"),
    workspace_id: requireNonEmpty(document.workspace_id, "workspace_id"),
    actor_id: requireNonEmpty(document.actor_id, "actor_id"),
    snapshot_id: requireNonEmpty(document.snapshot_id, "snapshot_id"),
    status: parseSnapshotStatus(document.status),
    is_read_only: document.is_read_only,
    markdown: requireNonEmpty(document.markdown, "markdown"),
  };

  if (typeof normalized.is_read_only !== "boolean") {
    throw new LayoutPatchContractError("is_read_only must be a bool");
  }
  validateReadOnlySync(normalized.status, normalized.is_read_only);

  if (document.base_snapshot_id != null) {
    normalized.base_snapshot_id = requireNonEmpty(document.base_snapshot_id, "base_snapshot_id");
  }

  return normalized;
}

function buildAcceptedEnvelope(input: {
  document: LayoutDocumentRecord;
  request_id: string;
  persist_as_snapshot: boolean;
}): LayoutPatchAcceptedEnvelope {
  return {
    data: {
      documentId: input.document.document_id,
      snapshotId: input.document.snapshot_id,
      baseSnapshotId: input.document.base_snapshot_id ?? input.document.snapshot_id,
      status: input.document.status,
      isReadOnly: input.document.is_read_only,
      markdown: input.document.markdown,
      persistAsSnapshot: input.persist_as_snapshot,
    },
    meta: {
      requestId: requireNonEmpty(input.request_id, "request_id"),
      timestamp: new Date().toISOString(),
    },
  };
}

function buildConflictEnvelope(input: {
  request_id: string;
  expected_snapshot_id: string;
  provided_base_snapshot_id: string | null;
  latest_snapshot_id: string;
}): LayoutPatchConflictEnvelope {
  return {
    error: {
      code: "ERROR_SNAPSHOT_CONFLICT",
      message: "Layout patch base snapshot is stale relative to the current server draft",
      details: {
        requestId: requireNonEmpty(input.request_id, "request_id"),
        expectedSnapshotId: requireNonEmpty(input.expected_snapshot_id, "expected_snapshot_id"),
        providedBaseSnapshotId: input.provided_base_snapshot_id,
        latestSnapshotId: requireNonEmpty(input.latest_snapshot_id, "latest_snapshot_id"),
      },
    },
  };
}

function buildAuthErrorEnvelope(input: {
  request_id: string;
  document_id: string;
  code: "ERROR_AUTH_REQUIRED" | "ERROR_FORBIDDEN_SCOPE";
  message: string;
}): LayoutPatchAuthErrorEnvelope {
  return {
    error: {
      code: input.code,
      message: input.message,
      details: {
        requestId: requireNonEmpty(input.request_id, "request_id"),
        documentId: requireNonEmpty(input.document_id, "document_id"),
      },
    },
  };
}

export function createInMemoryLayoutDocumentRepository(
  seed: LayoutDocumentRecord[] = [],
): LayoutDocumentRepository {
  const documents = new Map<string, LayoutDocumentRecord>();
  for (const item of seed) {
    const normalized = normalizeDocumentRecord(item);
    documents.set(normalized.document_id, normalized);
  }

  return {
    getCurrentByDocumentId(documentId) {
      const document = documents.get(requireNonEmpty(documentId, "document_id"));
      return document ? { ...document } : undefined;
    },
    save(document) {
      const normalized = normalizeDocumentRecord(document);
      documents.set(normalized.document_id, normalized);
      return { ...normalized };
    },
  };
}

export function createLayoutPatchGateway(deps: {
  repository: LayoutDocumentRepository;
}) {
  let snapshotCounter = 0;

  return {
    patch(input: LayoutPatchRequest): LayoutPatchDecision {
      const requestId = requireNonEmpty(input.request_id, "request_id");
      const documentId = requireNonEmpty(input.document_id, "document_id");
      const workspaceId = requireNonEmpty(input.workspace_id, "workspace_id");
      const actorId = requireNonEmpty(input.actor_id, "actor_id");
      const baseSnapshotId = requireNonEmpty(input.base_snapshot_id, "base_snapshot_id");
      const markdown = requireNonEmpty(input.markdown, "markdown");
      if (!input.authenticated) {
        return {
          action: "reject",
          status_code: 401,
          reason: "unauthenticated",
          response: buildAuthErrorEnvelope({
            request_id: requestId,
            document_id: documentId,
            code: "ERROR_AUTH_REQUIRED",
            message: "Authentication is required for PATCH /layout",
          }),
        };
      }
      const currentDocument = deps.repository.getCurrentByDocumentId(documentId);
      if (!currentDocument) {
        throw new LayoutPatchContractError(`document '${documentId}' was not found`);
      }
      if (currentDocument.workspace_id !== workspaceId || currentDocument.actor_id !== actorId) {
        return {
          action: "reject",
          status_code: 403,
          reason: "forbidden_scope",
          document: currentDocument,
          response: buildAuthErrorEnvelope({
            request_id: requestId,
            document_id: documentId,
            code: "ERROR_FORBIDDEN_SCOPE",
            message: "Document access is outside caller scope",
          }),
        };
      }

      const decision = evaluateLayoutPatch({
        currentStatus: currentDocument.status,
        currentSnapshotId: currentDocument.snapshot_id,
        providedBaseSnapshotId: baseSnapshotId,
      });
      if (decision.action === "reject" && decision.conflict) {
        return {
          action: "reject",
          status_code: 409,
          reason: "snapshot_conflict",
          document: currentDocument,
          response: buildConflictEnvelope({
            request_id: requestId,
            expected_snapshot_id: decision.conflict.expectedSnapshotId,
            provided_base_snapshot_id: decision.conflict.providedBaseSnapshotId,
            latest_snapshot_id: decision.conflict.latestSnapshotId,
          }),
        };
      }

      snapshotCounter += 1;
      const nextDocument = deps.repository.save({
        ...currentDocument,
        snapshot_id: `snap-${snapshotCounter}`,
        status: "DRAFT",
        is_read_only: false,
        markdown,
        base_snapshot_id: decision.baseSnapshotIdForNewDraft,
      });

      return {
        action: "accept",
        status_code: 200,
        reason: "layout_patch_applied",
        document: nextDocument,
        response: buildAcceptedEnvelope({
          document: nextDocument,
          request_id: requestId,
          persist_as_snapshot: input.persist_as_snapshot,
        }),
      };
    },
  };
}
