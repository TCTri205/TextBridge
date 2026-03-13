import {
  buildApiCapacityLimitErrorResponse,
  buildApiRequestLimitErrorResponse,
  createApiAuditLogEvent,
  evaluateApiCapacityLimits,
  evaluateApiRequestLimits,
  type ApiAuditLogEvent,
  type ApiCapacityLimitDecision,
  type ApiRequestLimitDecision,
  type RenderJobStatus,
} from "../../../packages/contracts/src/index.ts";

const RENDER_ENDPOINT = "/v2/render" as const;
const ACTIVE_RENDER_JOB_STATUSES = new Set<RenderJobStatus>(["PENDING", "RUNNING"]);
const TERMINAL_RENDER_JOB_STATUSES = new Set<RenderJobStatus>(["COMPLETED", "FAILED"]);
const RENDER_DELIVERY_MODES = ["preview", "export"] as const;

export type RenderDeliveryMode = (typeof RENDER_DELIVERY_MODES)[number];

export interface RenderExecutionProfile {
  delivery_mode: RenderDeliveryMode;
  quality_mode: "balanced" | "high";
  artifact_type: "stage4-preview" | "stage4-render";
  optimization_goal: "latency_first" | "quality_first";
  allow_budget_pressure_degrade: boolean;
}

export interface RenderJobRecord {
  job_id: string;
  workspace_id: string;
  document_id: string;
  endpoint: typeof RENDER_ENDPOINT;
  actor_id: string;
  idempotency_key_hash: string;
  request_hash: string;
  status: RenderJobStatus;
  delivery_mode: RenderDeliveryMode;
}

export interface RenderSubmitErrorEnvelope {
  error: {
    code:
      | "ERROR_AUTH_REQUIRED"
      | "ERROR_FORBIDDEN_SCOPE"
      | "ERROR_IDEMPOTENCY_CONFLICT"
      | "ERROR_RENDER_ALREADY_IN_PROGRESS"
      | "ERROR_RATE_LIMIT_EXCEEDED"
      | "ERROR_QUOTA_EXCEEDED"
      | "ERROR_PAYLOAD_TOO_LARGE"
      | "ERROR_PAGE_COUNT_LIMIT_EXCEEDED"
      | "ERROR_REQUEST_TIMEOUT";
    message: string;
    details: Record<string, string | number>;
  };
}

export interface RenderSubmitAcceptedEnvelope {
  data: {
    jobId: string;
    status: "PENDING";
    deliveryMode: RenderDeliveryMode;
  };
  meta: {
    requestId: string;
    timestamp: string;
  };
}

export interface RenderSubmitDecision {
  action: "create" | "reuse" | "reject";
  status_code: 200 | 202 | 401 | 403 | 409 | 429 | 413 | 422 | 408;
  reason:
    | "render_accepted"
    | "render_reused"
    | "unauthenticated"
    | "forbidden_scope"
    | "idempotency_conflict"
    | "render_already_in_progress"
    | "rate_limit_exceeded"
    | "quota_exceeded"
    | "payload_size_exceeded"
    | "page_count_exceeded"
    | "timeout_exceeded";
  job?: RenderJobRecord;
  error_code?: RenderSubmitErrorEnvelope["error"]["code"];
  audit_event: ApiAuditLogEvent;
  execution_profile: RenderExecutionProfile;
  response: RenderSubmitAcceptedEnvelope | RenderSubmitErrorEnvelope;
}

export interface RenderSubmitRequest {
  workspace_id: string;
  document_id: string;
  actor_id: string;
  authenticated: boolean;
  request_id: string;
  idempotency_key_hash: string;
  request_hash: string;
  payload_size_bytes?: number | null;
  page_count?: number | null;
  elapsed_seconds?: number | null;
  rate_limit_remaining?: number | null;
  quota_remaining?: number | null;
  retry_after_seconds?: number | null;
  delivery_mode?: RenderDeliveryMode;
}

export interface RenderJobRepository {
  listByDocumentId(documentId: string): RenderJobRecord[];
  listByIdempotencyScope(scope: {
    workspace_id: string;
    actor_id: string;
    idempotency_key_hash: string;
    delivery_mode: RenderDeliveryMode;
  }): RenderJobRecord[];
  save(job: RenderJobRecord): RenderJobRecord;
}

export interface RenderAuditSink {
  emit(event: ApiAuditLogEvent): ApiAuditLogEvent;
  readonly events: readonly ApiAuditLogEvent[];
}

export class RenderSubmitContractError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "RenderSubmitContractError";
  }
}

function requireNonEmpty(value: string, fieldName: string): string {
  if (typeof value !== "string") {
    throw new RenderSubmitContractError(`${fieldName} must be a string`);
  }
  const normalized = value.trim();
  if (!normalized) {
    throw new RenderSubmitContractError(`${fieldName} must be non-empty`);
  }
  return normalized;
}

function normalizeOptionalNonNegativeInt(
  value: number | null | undefined,
  fieldName: string,
): number | null {
  if (value == null) {
    return null;
  }
  if (!Number.isInteger(value) || value < 0) {
    throw new RenderSubmitContractError(`${fieldName} must be a non-negative integer`);
  }
  return value;
}

function normalizeDeliveryMode(value: RenderDeliveryMode | undefined): RenderDeliveryMode {
  if (value == null) {
    return "preview";
  }
  const normalized = requireNonEmpty(value, "delivery_mode").toLowerCase();
  if (!RENDER_DELIVERY_MODES.includes(normalized as RenderDeliveryMode)) {
    throw new RenderSubmitContractError(
      `delivery_mode must be one of ${RENDER_DELIVERY_MODES.join(", ")}`,
    );
  }
  return normalized as RenderDeliveryMode;
}

function createRenderAuditEvent(input: {
  request_id: string;
  workspace_id: string;
  actor_id: string;
  result_code: RenderSubmitDecision["status_code"];
  reason: RenderSubmitDecision["reason"];
  error_code?: RenderSubmitDecision["error_code"];
  retry_after_seconds?: number | null;
}): ApiAuditLogEvent {
  return createApiAuditLogEvent({
    request_id: input.request_id,
    workspace_id: input.workspace_id,
    actor_id: input.actor_id,
    endpoint: RENDER_ENDPOINT,
    result_code: input.result_code,
    decision: input.error_code ? "reject" : "allow",
    reason: input.reason,
    error_code: input.error_code,
    retry_after_seconds: input.retry_after_seconds ?? undefined,
  });
}

export function resolveRenderExecutionProfile(
  deliveryMode: RenderDeliveryMode | undefined,
): RenderExecutionProfile {
  const normalizedMode = normalizeDeliveryMode(deliveryMode);
  if (normalizedMode === "export") {
    return {
      delivery_mode: "export",
      quality_mode: "high",
      artifact_type: "stage4-render",
      optimization_goal: "quality_first",
      allow_budget_pressure_degrade: false,
    };
  }
  return {
    delivery_mode: "preview",
    quality_mode: "balanced",
    artifact_type: "stage4-preview",
    optimization_goal: "latency_first",
    allow_budget_pressure_degrade: true,
  };
}

function isActiveRenderStatus(status: RenderJobStatus): boolean {
  return ACTIVE_RENDER_JOB_STATUSES.has(status);
}

function assertDocumentHasSingleActiveJob(
  jobs: Iterable<RenderJobRecord>,
  nextJob: RenderJobRecord,
): void {
  if (!isActiveRenderStatus(nextJob.status)) {
    return;
  }
  for (const job of jobs) {
    if (job.job_id === nextJob.job_id) {
      continue;
    }
    if (job.document_id !== nextJob.document_id) {
      continue;
    }
    if (!isActiveRenderStatus(job.status)) {
      continue;
    }
    throw new RenderSubmitContractError(
      `single active render job invariant violated: ${JSON.stringify([[nextJob.document_id, 2]])}`,
    );
  }
}

function assertNoDuplicateActiveJobs(jobs: RenderJobRecord[]): void {
  const counts = new Map<string, number>();
  for (const job of jobs) {
    if (!isActiveRenderStatus(job.status)) {
      continue;
    }
    counts.set(job.document_id, (counts.get(job.document_id) ?? 0) + 1);
  }
  const violations = Array.from(counts.entries()).filter(([, count]) => count > 1);
  if (violations.length > 0) {
    throw new RenderSubmitContractError(
      `single active render job invariant violated: ${JSON.stringify(violations)}`,
    );
  }
}

function buildAcceptedEnvelope(options: {
  job: RenderJobRecord;
  request_id: string;
}): RenderSubmitAcceptedEnvelope {
  return {
    data: {
      jobId: options.job.job_id,
      status: "PENDING",
      deliveryMode: options.job.delivery_mode,
    },
    meta: {
      requestId: requireNonEmpty(options.request_id, "request_id"),
      timestamp: new Date().toISOString(),
    },
  };
}

function buildRejectEnvelope(options: {
  request_id: string;
  error_code: RenderSubmitErrorEnvelope["error"]["code"];
  active_job?: RenderJobRecord;
  retry_after_seconds?: number | null;
  details?: Record<string, string | number>;
}): RenderSubmitErrorEnvelope {
  const details: Record<string, string | number> = {
    requestId: requireNonEmpty(options.request_id, "request_id"),
  };
  if (options.retry_after_seconds != null) {
    details.retryAfterSeconds = options.retry_after_seconds;
  }
  if (options.active_job) {
    details.documentId = options.active_job.document_id;
    details.activeJobId = options.active_job.job_id;
    details.activeJobStatus = options.active_job.status;
  }
  if (options.details) {
    Object.assign(details, options.details);
  }

  const messageByCode: Record<RenderSubmitErrorEnvelope["error"]["code"], string> = {
    ERROR_AUTH_REQUIRED: "Authentication is required for this endpoint",
    ERROR_FORBIDDEN_SCOPE: "Document access is outside caller scope",
    ERROR_IDEMPOTENCY_CONFLICT: "Idempotency key is already bound to a different render request",
    ERROR_RENDER_ALREADY_IN_PROGRESS: "A render job is already active for this document",
    ERROR_RATE_LIMIT_EXCEEDED: "Rate limit exceeded for this endpoint",
    ERROR_QUOTA_EXCEEDED: "Workspace quota exceeded for this endpoint",
    ERROR_PAYLOAD_TOO_LARGE: "Payload exceeds the configured size limit",
    ERROR_PAGE_COUNT_LIMIT_EXCEEDED: "Document page count exceeds the configured page limit",
    ERROR_REQUEST_TIMEOUT: "Request exceeded the configured timeout budget",
  };

  return {
    error: {
      code: options.error_code,
      message: messageByCode[options.error_code],
      details,
    },
  };
}

function mapRequestLimitRejectDecision(
  decision: ApiRequestLimitDecision | ApiCapacityLimitDecision,
  requestId: string,
  executionProfile: RenderExecutionProfile,
): RenderSubmitDecision {
  const envelope =
    decision.error_code === "ERROR_RATE_LIMIT_EXCEEDED" || decision.error_code === "ERROR_QUOTA_EXCEEDED"
      ? buildApiCapacityLimitErrorResponse(decision)
      : buildApiRequestLimitErrorResponse(decision);
  return {
    action: "reject",
    status_code: decision.status_code,
    reason: decision.reason ?? "payload_size_exceeded",
    error_code: decision.error_code,
    audit_event: decision.audit_event,
    execution_profile: executionProfile,
    response: {
      error: {
        ...envelope.error,
        details: {
          ...envelope.error.details,
          requestId,
        },
      },
    },
  };
}

export function createRenderSubmitGateway(deps: {
  repository: RenderJobRepository;
  audit: RenderAuditSink;
}) {
  let counter = 0;

  return {
    submit(input: RenderSubmitRequest): RenderSubmitDecision {
      const requestId = requireNonEmpty(input.request_id, "request_id");
      const workspaceId = requireNonEmpty(input.workspace_id, "workspace_id");
      const documentId = requireNonEmpty(input.document_id, "document_id");
      const actorId = requireNonEmpty(input.actor_id, "actor_id");
      const idempotencyKeyHash = requireNonEmpty(input.idempotency_key_hash, "idempotency_key_hash");
      const requestHash = requireNonEmpty(input.request_hash, "request_hash");
      const executionProfile = resolveRenderExecutionProfile(input.delivery_mode);
      if (!input.authenticated) {
        const auditEvent = deps.audit.emit(
          createRenderAuditEvent({
            request_id: requestId,
            workspace_id: workspaceId,
            actor_id: actorId,
            result_code: 401,
            reason: "unauthenticated",
            error_code: "ERROR_AUTH_REQUIRED",
          }),
        );
        return {
          action: "reject",
          status_code: 401,
          reason: "unauthenticated",
          error_code: "ERROR_AUTH_REQUIRED",
          audit_event: auditEvent,
          execution_profile: executionProfile,
          response: buildRejectEnvelope({
            request_id: requestId,
            error_code: "ERROR_AUTH_REQUIRED",
          }),
        };
      }

      const rateLimitRemaining = normalizeOptionalNonNegativeInt(
        input.rate_limit_remaining,
        "rate_limit_remaining",
      );
      const quotaRemaining = normalizeOptionalNonNegativeInt(
        input.quota_remaining,
        "quota_remaining",
      );
      const retryAfterSeconds = normalizeOptionalNonNegativeInt(
        input.retry_after_seconds,
        "retry_after_seconds",
      );

      const requestLimitDecision = evaluateApiRequestLimits({
        request_id: requestId,
        actor_id: actorId,
        workspace_id: workspaceId,
        endpoint: RENDER_ENDPOINT,
        payload_size_bytes: normalizeOptionalNonNegativeInt(input.payload_size_bytes, "payload_size_bytes") ?? undefined,
        page_count: normalizeOptionalNonNegativeInt(input.page_count, "page_count") ?? undefined,
        elapsed_seconds: normalizeOptionalNonNegativeInt(input.elapsed_seconds, "elapsed_seconds") ?? undefined,
      });
      if (requestLimitDecision.action === "reject") {
        const decision = mapRequestLimitRejectDecision(
          requestLimitDecision,
          requestId,
          executionProfile,
        );
        deps.audit.emit(decision.audit_event);
        return decision;
      }

      const capacityDecision = evaluateApiCapacityLimits({
        request_id: requestId,
        actor_id: actorId,
        workspace_id: workspaceId,
        endpoint: RENDER_ENDPOINT,
        rate_limit_remaining: rateLimitRemaining,
        quota_remaining: quotaRemaining,
        retry_after_seconds: retryAfterSeconds,
      });
      if (capacityDecision.action === "reject") {
        const decision = mapRequestLimitRejectDecision(
          capacityDecision,
          requestId,
          executionProfile,
        );
        deps.audit.emit(decision.audit_event);
        return decision;
      }

      const scopedJobs = deps.repository.listByIdempotencyScope({
        workspace_id: workspaceId,
        actor_id: actorId,
        idempotency_key_hash: idempotencyKeyHash,
        delivery_mode: executionProfile.delivery_mode,
      });
      const documentJobs = deps.repository.listByDocumentId(documentId);
      assertNoDuplicateActiveJobs(documentJobs);
      const foreignScopeJob = documentJobs.find(
        (job) => job.workspace_id !== workspaceId || job.actor_id !== actorId,
      );
      if (foreignScopeJob) {
        const auditEvent = deps.audit.emit(
          createRenderAuditEvent({
            request_id: requestId,
            workspace_id: workspaceId,
            actor_id: actorId,
            result_code: 403,
            reason: "forbidden_scope",
            error_code: "ERROR_FORBIDDEN_SCOPE",
          }),
        );
        return {
          action: "reject",
          status_code: 403,
          reason: "forbidden_scope",
          job: foreignScopeJob,
          error_code: "ERROR_FORBIDDEN_SCOPE",
          audit_event: auditEvent,
          execution_profile: executionProfile,
          response: buildRejectEnvelope({
            request_id: requestId,
            error_code: "ERROR_FORBIDDEN_SCOPE",
            details: {
              documentId,
            },
          }),
        };
      }

      if (scopedJobs.length > 0) {
        const existingJob = scopedJobs[0];
        if (existingJob.request_hash === requestHash) {
          const auditEvent = deps.audit.emit(
            createRenderAuditEvent({
              request_id: requestId,
              workspace_id: workspaceId,
              actor_id: actorId,
              result_code: 200,
              reason: "render_reused",
            }),
          );
          return {
            action: "reuse",
            status_code: 200,
            reason: "render_reused",
            job: existingJob,
            audit_event: auditEvent,
            execution_profile: executionProfile,
            response: buildAcceptedEnvelope({
              job: existingJob,
              request_id: requestId,
            }),
          };
        }

        const auditEvent = deps.audit.emit(
          createRenderAuditEvent({
            request_id: requestId,
            workspace_id: workspaceId,
            actor_id: actorId,
            result_code: 409,
            reason: "idempotency_conflict",
            error_code: "ERROR_IDEMPOTENCY_CONFLICT",
          }),
        );
        return {
          action: "reject",
          status_code: 409,
          reason: "idempotency_conflict",
          error_code: "ERROR_IDEMPOTENCY_CONFLICT",
          job: existingJob,
          audit_event: auditEvent,
          execution_profile: executionProfile,
          response: buildRejectEnvelope({
            request_id: requestId,
            error_code: "ERROR_IDEMPOTENCY_CONFLICT",
          }),
        };
      }

      const activeJob = documentJobs.find((job) => isActiveRenderStatus(job.status));
      if (activeJob) {
        const auditEvent = deps.audit.emit(
          createRenderAuditEvent({
            request_id: requestId,
            workspace_id: workspaceId,
            actor_id: actorId,
            result_code: 409,
            reason: "render_already_in_progress",
            error_code: "ERROR_RENDER_ALREADY_IN_PROGRESS",
          }),
        );
        return {
          action: "reject",
          status_code: 409,
          reason: "render_already_in_progress",
          error_code: "ERROR_RENDER_ALREADY_IN_PROGRESS",
          job: activeJob,
          audit_event: auditEvent,
          execution_profile: executionProfile,
          response: buildRejectEnvelope({
            request_id: requestId,
            error_code: "ERROR_RENDER_ALREADY_IN_PROGRESS",
            active_job: activeJob,
          }),
        };
      }

      counter += 1;
      const job = deps.repository.save({
        job_id: `job-${counter}`,
        workspace_id: workspaceId,
        document_id: documentId,
        endpoint: RENDER_ENDPOINT,
        actor_id: actorId,
        idempotency_key_hash: idempotencyKeyHash,
        request_hash: requestHash,
        status: "PENDING",
        delivery_mode: executionProfile.delivery_mode,
      });
      const auditEvent = deps.audit.emit(
        createRenderAuditEvent({
          request_id: requestId,
          workspace_id: workspaceId,
          actor_id: actorId,
          result_code: 202,
          reason: "render_accepted",
        }),
      );
      return {
        action: "create",
        status_code: 202,
        reason: "render_accepted",
        job,
        audit_event: auditEvent,
        execution_profile: executionProfile,
        response: buildAcceptedEnvelope({
          job,
          request_id: requestId,
        }),
      };
    },
  };
}

export function createInMemoryRenderJobRepository(seed: RenderJobRecord[] = []): RenderJobRepository {
  const jobs = new Map<string, RenderJobRecord>();
  for (const item of seed) {
    jobs.set(item.job_id, { ...item });
  }

  return {
    listByDocumentId(documentId) {
      const normalizedDocumentId = requireNonEmpty(documentId, "document_id");
      return Array.from(jobs.values())
        .filter((job) => job.document_id === normalizedDocumentId)
        .map((job) => ({ ...job }));
    },
    listByIdempotencyScope(scope) {
      const workspaceId = requireNonEmpty(scope.workspace_id, "workspace_id");
      const actorId = requireNonEmpty(scope.actor_id, "actor_id");
      const idempotencyKeyHash = requireNonEmpty(scope.idempotency_key_hash, "idempotency_key_hash");
      const deliveryMode = normalizeDeliveryMode(scope.delivery_mode);
      return Array.from(jobs.values())
        .filter(
          (job) =>
            job.workspace_id === workspaceId &&
            job.actor_id === actorId &&
            job.idempotency_key_hash === idempotencyKeyHash &&
            job.delivery_mode === deliveryMode,
        )
        .map((job) => ({ ...job }));
    },
    save(job) {
      const normalized: RenderJobRecord = {
        job_id: requireNonEmpty(job.job_id, "job_id"),
        workspace_id: requireNonEmpty(job.workspace_id, "workspace_id"),
        document_id: requireNonEmpty(job.document_id, "document_id"),
        endpoint: RENDER_ENDPOINT,
        actor_id: requireNonEmpty(job.actor_id, "actor_id"),
        idempotency_key_hash: requireNonEmpty(job.idempotency_key_hash, "idempotency_key_hash"),
        request_hash: requireNonEmpty(job.request_hash, "request_hash"),
        status: job.status,
        delivery_mode: normalizeDeliveryMode(job.delivery_mode),
      };
      if (!ACTIVE_RENDER_JOB_STATUSES.has(normalized.status) && !TERMINAL_RENDER_JOB_STATUSES.has(normalized.status)) {
        throw new RenderSubmitContractError(`Unknown render status '${normalized.status}'`);
      }
      assertDocumentHasSingleActiveJob(jobs.values(), normalized);
      jobs.set(normalized.job_id, normalized);
      return { ...normalized };
    },
  };
}

export function createInMemoryRenderAuditSink(): RenderAuditSink {
  const events: ApiAuditLogEvent[] = [];
  return {
    emit(event) {
      events.push(event);
      return event;
    },
    get events() {
      return events;
    },
  };
}
