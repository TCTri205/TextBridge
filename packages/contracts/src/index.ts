export const runtimeServices = ["api", "web", "worker-parse", "worker-render"] as const;

export type RuntimeService = (typeof runtimeServices)[number];

export interface HealthSnapshot {
  service: RuntimeService;
  profile: string;
  status: "ok";
}

export interface ObservabilitySignalSnapshot {
  name: string;
  metricFamily: "latency" | "error" | "queue" | "throughput" | "memory";
  labels: Readonly<Record<string, string>>;
}

export interface ServiceObservabilitySnapshot {
  service: RuntimeService;
  profile: string;
  environment: string;
  storyRef: "E7-S5";
  signals: ObservabilitySignalSnapshot[];
}

export interface JobEnvelope {
  jobId: string;
  profile: string;
  sourceUri: string;
  stage: "parse" | "render";
}

export const snapshotStatuses = ["DRAFT", "LOCKED", "ARCHIVED"] as const;

export type SnapshotStatus = (typeof snapshotStatuses)[number];

export interface SnapshotConflictDetails {
  expectedSnapshotId: string;
  providedBaseSnapshotId: string | null;
  latestSnapshotId: string;
}

export interface LayoutPatchDecision {
  action: "create" | "reject";
  baseSnapshotIdForNewDraft: string | null;
  conflict: SnapshotConflictDetails | null;
}

export interface LoadedPageRange {
  from: number;
  to: number;
}

export interface BlocksWindowRequest {
  pageStart: number;
  pageEnd: number;
}

export const LARGE_DOCUMENT_TEXT_BLOCK_THRESHOLD = 3000;
export const LARGE_DOCUMENT_PREFETCH_RADIUS = 1;

const READ_ONLY_BY_STATUS: Record<SnapshotStatus, boolean> = {
  DRAFT: false,
  LOCKED: true,
  ARCHIVED: true,
};

const ALLOWED_FORWARD_TRANSITIONS: Record<SnapshotStatus, readonly SnapshotStatus[]> = {
  DRAFT: ["LOCKED"],
  LOCKED: ["ARCHIVED"],
  ARCHIVED: [],
};

export class SnapshotLifecycleError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "SnapshotLifecycleError";
  }
}

export function createHealthSnapshot(service: RuntimeService, profile: string): HealthSnapshot {
  return {
    service,
    profile,
    status: "ok",
  };
}

export function createServiceObservabilitySnapshot(options: {
  service: RuntimeService;
  profile: string;
  environment: string;
  signals: Array<{
    name: string;
    metricFamily: "latency" | "error" | "queue" | "throughput" | "memory";
    labels: string[];
  }>;
}): ServiceObservabilitySnapshot {
  return {
    service: options.service,
    profile: options.profile,
    environment: options.environment,
    storyRef: "E7-S5",
    signals: options.signals.map((signal) => ({
      name: signal.name,
      metricFamily: signal.metricFamily,
      labels: Object.freeze(
        signal.labels.reduce<Record<string, string>>((accumulator, label) => {
          accumulator[label] = label === "metric_family" ? signal.metricFamily : "bounded";
          return accumulator;
        }, {}),
      ),
    })),
  };
}

function assertValidSnapshotStatus(status: string): asserts status is SnapshotStatus {
  if (snapshotStatuses.includes(status as SnapshotStatus)) {
    return;
  }

  throw new SnapshotLifecycleError(
    `Unknown snapshot status '${status}'. Allowed: ${snapshotStatuses.join(", ")}`,
  );
}

export function deriveIsReadOnly(status: SnapshotStatus): boolean {
  return READ_ONLY_BY_STATUS[status];
}

export function validateReadOnlySync(status: SnapshotStatus, isReadOnly: boolean): void {
  const expected = deriveIsReadOnly(status);
  if (isReadOnly !== expected) {
    throw new SnapshotLifecycleError(
      `is_read_only out of sync for status '${status}': expected ${expected}, got ${isReadOnly}`,
    );
  }
}

export function assertTransitionAllowed(
  fromStatus: SnapshotStatus,
  toStatus: SnapshotStatus,
): void {
  if (fromStatus === toStatus) {
    return;
  }

  const allowedTargets = ALLOWED_FORWARD_TRANSITIONS[fromStatus];
  if (!allowedTargets.includes(toStatus)) {
    throw new SnapshotLifecycleError(
      `Invalid snapshot lifecycle transition '${fromStatus}' -> '${toStatus}'. Allowed next: ${
        JSON.stringify(allowedTargets)
      }`,
    );
  }
}

export function assertArchivedImmutable(
  status: SnapshotStatus,
  operation = "update",
): void {
  if (status === "ARCHIVED") {
    throw new SnapshotLifecycleError(
      `ARCHIVED snapshot is immutable: operation '${operation}' is not allowed`,
    );
  }
}

export function applyStatusTransition(
  fromStatus: SnapshotStatus,
  toStatus: SnapshotStatus,
): { status: SnapshotStatus; isReadOnly: boolean } {
  assertTransitionAllowed(fromStatus, toStatus);
  return {
    status: toStatus,
    isReadOnly: deriveIsReadOnly(toStatus),
  };
}

export function assertLayoutPatchAllowed(
  currentStatus: SnapshotStatus,
  options: { baseSnapshotMatchesCurrent: boolean },
): void {
  if (currentStatus !== "DRAFT") {
    throw new SnapshotLifecycleError(
      `Layout patch rejected: snapshot is not writable (status='${currentStatus}')`,
    );
  }

  if (!options.baseSnapshotMatchesCurrent) {
    throw new SnapshotLifecycleError(
      "Layout patch rejected: base snapshot conflict (ERROR_SNAPSHOT_CONFLICT semantics)",
    );
  }
}

export function evaluateLayoutPatch(options: {
  currentStatus: SnapshotStatus;
  currentSnapshotId: string;
  providedBaseSnapshotId: string | null | undefined;
}): LayoutPatchDecision {
  const expectedSnapshotId = options.currentSnapshotId.trim();
  if (!expectedSnapshotId) {
    throw new SnapshotLifecycleError("currentSnapshotId must be non-empty");
  }

  if (options.currentStatus !== "DRAFT") {
    throw new SnapshotLifecycleError(
      `Layout patch rejected: snapshot is not writable (status='${options.currentStatus}')`,
    );
  }

  const providedBaseSnapshotId =
    typeof options.providedBaseSnapshotId === "string"
      ? options.providedBaseSnapshotId.trim()
      : null;

  if (providedBaseSnapshotId !== expectedSnapshotId) {
    return {
      action: "reject",
      baseSnapshotIdForNewDraft: null,
      conflict: {
        expectedSnapshotId,
        providedBaseSnapshotId,
        latestSnapshotId: expectedSnapshotId,
      },
    };
  }

  return {
    action: "create",
    baseSnapshotIdForNewDraft: expectedSnapshotId,
    conflict: null,
  };
}

export function integrateRenderStart(currentStatus: SnapshotStatus): {
  status: SnapshotStatus;
  isReadOnly: boolean;
} {
  return applyStatusTransition(currentStatus, "LOCKED");
}

export function integrateRenderSuccess(currentStatus: SnapshotStatus): {
  status: SnapshotStatus;
  isReadOnly: boolean;
} {
  return applyStatusTransition(currentStatus, "ARCHIVED");
}

export function parseSnapshotStatus(status: string): SnapshotStatus {
  assertValidSnapshotStatus(status);
  return status;
}
