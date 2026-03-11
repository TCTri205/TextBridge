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

export const WEBHOOK_REPLAY_WINDOW_SECONDS = 5 * 60;
export const WEBHOOK_SKEW_TOLERANCE_SECONDS = 90;

export interface WebhookVerificationDecision {
  action: "accept" | "reject";
  error_code?: string;
  reason?: string;
}

export const apiAuditDecisions = ["allow", "reject"] as const;

export type ApiAuditDecision = (typeof apiAuditDecisions)[number];

export interface ApiAuditLogEvent {
  request_id: string;
  actor_id: string;
  workspace_id: string;
  endpoint: string;
  result_code: number;
  decision?: ApiAuditDecision;
  reason?: string;
  error_code?: string | null;
  retry_after_seconds?: number | null;
  limit_name?: string;
  observed_value?: number;
  limit_value?: number;
  timestamp?: string;
}

export interface CreateApiAuditLogEventInput {
  request_id: string;
  actor_id: string;
  workspace_id: string;
  endpoint: string;
  result_code: number;
  decision?: ApiAuditDecision;
  reason?: string;
  error_code?: string | null;
  retry_after_seconds?: number | null;
  limit_name?: string;
  observed_value?: number;
  limit_value?: number;
  timestamp?: string;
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

export class ApiAuditLogEventError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "ApiAuditLogEventError";
  }
}

export class WebhookSecurityContractError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "WebhookSecurityContractError";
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

function normalizeRequiredString(value: string, fieldName: string): string {
  const normalized = value.trim();
  if (!normalized) {
    throw new ApiAuditLogEventError(`${fieldName} must be non-empty`);
  }
  return normalized;
}

function normalizeOptionalString(
  value: string | null | undefined,
  fieldName: string,
): string | undefined {
  if (value == null) {
    return undefined;
  }

  const normalized = value.trim();
  if (!normalized) {
    throw new ApiAuditLogEventError(`${fieldName} must be non-empty when provided`);
  }
  return normalized;
}

function validateOptionalNonNegativeInteger(
  value: number | null | undefined,
  fieldName: string,
): number | null | undefined {
  if (value == null) {
    return value;
  }

  if (!Number.isInteger(value) || value < 0) {
    throw new ApiAuditLogEventError(`${fieldName} must be a non-negative integer`);
  }
  return value;
}

function normalizeWebhookRequiredString(value: string, fieldName: string): string {
  if (typeof value !== "string") {
    throw new WebhookSecurityContractError(`${fieldName} must be a string`);
  }

  const normalized = value.trim();
  if (!normalized) {
    throw new WebhookSecurityContractError(`${fieldName} must be non-empty`);
  }

  return normalized;
}

function parseWebhookTimestamp(timestamp: string): number {
  const normalized = normalizeWebhookRequiredString(timestamp, "timestamp");
  const parsed = Date.parse(normalized);
  if (Number.isNaN(parsed)) {
    throw new WebhookSecurityContractError("timestamp must be valid ISO-8601");
  }
  return parsed;
}

export function createApiAuditLogEvent(
  input: CreateApiAuditLogEventInput,
): ApiAuditLogEvent {
  const endpoint = normalizeRequiredString(input.endpoint, "endpoint");
  if (!endpoint.startsWith("/v2")) {
    throw new ApiAuditLogEventError("endpoint must stay within the /v2 API boundary");
  }

  if (!Number.isInteger(input.result_code) || input.result_code < 100 || input.result_code > 599) {
    throw new ApiAuditLogEventError("result_code must be an integer between 100 and 599");
  }

  if (input.decision !== undefined && !apiAuditDecisions.includes(input.decision)) {
    throw new ApiAuditLogEventError("decision must be either 'allow' or 'reject'");
  }

  const errorCode = normalizeOptionalString(input.error_code ?? undefined, "error_code");
  if (errorCode !== undefined && !/^ERROR_[A-Z0-9_]+$/.test(errorCode)) {
    throw new ApiAuditLogEventError("error_code must match ^ERROR_[A-Z0-9_]+$");
  }

  const timestamp = normalizeOptionalString(input.timestamp, "timestamp");
  if (timestamp !== undefined && Number.isNaN(Date.parse(timestamp))) {
    throw new ApiAuditLogEventError("timestamp must be a valid date-time string");
  }

  const event: ApiAuditLogEvent = {
    request_id: normalizeRequiredString(input.request_id, "request_id"),
    actor_id: normalizeRequiredString(input.actor_id, "actor_id"),
    workspace_id: normalizeRequiredString(input.workspace_id, "workspace_id"),
    endpoint,
    result_code: input.result_code,
  };

  if (input.decision !== undefined) {
    event.decision = input.decision;
  }

  const reason = normalizeOptionalString(input.reason, "reason");
  if (reason !== undefined) {
    event.reason = reason;
  }

  if (input.error_code === null) {
    event.error_code = null;
  } else if (errorCode !== undefined) {
    event.error_code = errorCode;
  }

  const retryAfterSeconds = validateOptionalNonNegativeInteger(
    input.retry_after_seconds,
    "retry_after_seconds",
  );
  if (retryAfterSeconds !== undefined) {
    event.retry_after_seconds = retryAfterSeconds;
  }

  const limitName = normalizeOptionalString(input.limit_name, "limit_name");
  if (limitName !== undefined) {
    event.limit_name = limitName;
  }

  const observedValue = validateOptionalNonNegativeInteger(
    input.observed_value,
    "observed_value",
  );
  if (observedValue !== undefined) {
    event.observed_value = observedValue;
  }

  const limitValue = validateOptionalNonNegativeInteger(input.limit_value, "limit_value");
  if (limitValue !== undefined) {
    event.limit_value = limitValue;
  }

  if (timestamp !== undefined) {
    event.timestamp = timestamp;
  }

  return event;
}

export function evaluateWebhookRequest(options: {
  nowUtcMs: number;
  signature: string | null | undefined;
  timestamp: string | null | undefined;
  nonce: string | null | undefined;
  seenNonces: Set<string>;
}): WebhookVerificationDecision {
  if (!Number.isFinite(options.nowUtcMs)) {
    throw new WebhookSecurityContractError("nowUtcMs must be a finite epoch-millisecond number");
  }

  if (options.signature == null) {
    return {
      action: "reject",
      error_code: "ERROR_CALLBACK_UNAUTHORIZED",
      reason: "missing_signature",
    };
  }

  if (options.timestamp == null) {
    return {
      action: "reject",
      error_code: "ERROR_CALLBACK_UNAUTHORIZED",
      reason: "missing_timestamp",
    };
  }

  if (options.nonce == null) {
    return {
      action: "reject",
      error_code: "ERROR_CALLBACK_UNAUTHORIZED",
      reason: "missing_nonce",
    };
  }

  normalizeWebhookRequiredString(options.signature, "signature");
  const timestampMs = parseWebhookTimestamp(options.timestamp);
  const normalizedNonce = normalizeWebhookRequiredString(options.nonce, "nonce");

  const oldestAllowed = options.nowUtcMs - WEBHOOK_REPLAY_WINDOW_SECONDS * 1000;
  const newestAllowed = options.nowUtcMs + WEBHOOK_SKEW_TOLERANCE_SECONDS * 1000;

  if (timestampMs < oldestAllowed) {
    return {
      action: "reject",
      error_code: "ERROR_CALLBACK_REPLAY_REJECTED",
      reason: "timestamp_too_old",
    };
  }

  if (timestampMs > newestAllowed) {
    return {
      action: "reject",
      error_code: "ERROR_CALLBACK_REPLAY_REJECTED",
      reason: "timestamp_too_new",
    };
  }

  if (options.seenNonces.has(normalizedNonce)) {
    return {
      action: "reject",
      error_code: "ERROR_CALLBACK_REPLAY_REJECTED",
      reason: "nonce_replayed",
    };
  }

  options.seenNonces.add(normalizedNonce);
  return { action: "accept" };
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
