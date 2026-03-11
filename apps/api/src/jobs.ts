import {
  activeRenderJobStatuses,
  renderJobStatuses,
  type RenderJobStatus,
} from "../../../packages/contracts/src/index.ts";

export interface JobStatusRecord {
  job_id: string;
  workspace_id: string;
  actor_id: string;
  status: RenderJobStatus;
  claim_version: number;
  progress: number;
  document_id?: string | null;
  snapshot_id?: string | null;
  result_url?: string | null;
  warnings?: Array<Record<string, unknown>> | null;
  fallback_applied?: boolean | null;
  fallback_reason?: string | null;
  deterministic_manifest?: Record<string, unknown> | null;
  operator_metadata?: Record<string, unknown> | null;
  error?: Record<string, unknown> | null;
  retry_after_seconds?: number | null;
  worker_lease_token?: string | null;
  retry_trace?: Array<Record<string, unknown>> | null;
  budget_pressure?: string | null;
  memory_pressure?: string | null;
}

export interface JobStatusHttpResponse {
  status_code: 200;
  headers: Record<string, string>;
  body: {
    data: Record<string, unknown>;
    meta: {
      requestId: string;
      timestamp: string;
    };
  };
}

export interface JobLookupDecision {
  action: "accept" | "reject";
  status_code: 200 | 401 | 403 | 404;
  reason: "job_status_available" | "unauthenticated" | "forbidden_scope" | "job_not_found";
  job?: JobStatusRecord;
  response?: JobStatusHttpResponse;
}

export interface JobStatusRepository {
  getByJobId(jobId: string): JobStatusRecord | undefined;
  save(job: JobStatusRecord): JobStatusRecord;
}

const ACTIVE_JOB_STATUSES = new Set<RenderJobStatus>(activeRenderJobStatuses);
const BLOCKED_PUBLIC_KEY_FRAGMENTS = [
  "workerlease",
  "leasetoken",
  "retrytrace",
  "retryhistory",
  "retrydetails",
  "retryinternal",
  "attemptcount",
  "maxattempts",
  "nextretry",
  "budgetpressure",
  "memorypressure",
  "providertrace",
  "rawprovider",
  "rawresponse",
  "internal",
] as const;

export class JobStatusContractError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "JobStatusContractError";
  }
}

function requireNonEmpty(value: string, fieldName: string): string {
  if (typeof value !== "string") {
    throw new JobStatusContractError(`${fieldName} must be a string`);
  }
  const normalized = value.trim();
  if (!normalized) {
    throw new JobStatusContractError(`${fieldName} must be non-empty`);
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
  return requireNonEmpty(value, fieldName);
}

function requireNonNegativeInt(value: number, fieldName: string): number {
  if (!Number.isInteger(value)) {
    throw new JobStatusContractError(`${fieldName} must be an integer`);
  }
  if (value < 0) {
    throw new JobStatusContractError(`${fieldName} must be >= 0`);
  }
  return value;
}

function normalizeOptionalPositiveInt(
  value: number | null | undefined,
  fieldName: string,
): number | undefined {
  if (value == null) {
    return undefined;
  }
  const normalized = requireNonNegativeInt(value, fieldName);
  if (normalized <= 0) {
    throw new JobStatusContractError(`${fieldName} must be > 0`);
  }
  return normalized;
}

function normalizeOptionalRecord(
  value: Record<string, unknown> | null | undefined,
  fieldName: string,
): Record<string, unknown> | undefined {
  if (value == null) {
    return undefined;
  }
  if (typeof value !== "object" || Array.isArray(value)) {
    throw new JobStatusContractError(`${fieldName} must be an object`);
  }
  return { ...value };
}

function normalizeOptionalObjectList(
  value: Array<Record<string, unknown>> | null | undefined,
  fieldName: string,
): Array<Record<string, unknown>> | undefined {
  if (value == null) {
    return undefined;
  }
  if (!Array.isArray(value)) {
    throw new JobStatusContractError(`${fieldName} must be a list`);
  }
  return value.map((item, index) => {
    if (typeof item !== "object" || item == null || Array.isArray(item)) {
      throw new JobStatusContractError(`${fieldName}[${index}] must be an object`);
    }
    return { ...item };
  });
}

export function requireRenderJobStatus(status: string): RenderJobStatus {
  const normalized = requireNonEmpty(status, "status").toUpperCase();
  if (!renderJobStatuses.includes(normalized as RenderJobStatus)) {
    throw new JobStatusContractError(
      `Unknown render job status '${normalized}'. Allowed: ${renderJobStatuses.join(", ")}`,
    );
  }
  return normalized as RenderJobStatus;
}

export function assertPublicJobStatusResponseSafe(payload: unknown): void {
  walkPublicPayload(payload, "payload");
}

function walkPublicPayload(value: unknown, path: string): void {
  if (Array.isArray(value)) {
    value.forEach((item, index) => walkPublicPayload(item, `${path}[${index}]`));
    return;
  }
  if (value && typeof value === "object") {
    for (const [key, nested] of Object.entries(value)) {
      const normalized = key.replaceAll("_", "").replaceAll("-", "").toLowerCase();
      if (BLOCKED_PUBLIC_KEY_FRAGMENTS.some((fragment) => normalized.includes(fragment))) {
        throw new JobStatusContractError(`${path}.${key} is internal-only and must not be public`);
      }
      walkPublicPayload(nested, `${path}.${key}`);
    }
    return;
  }
  if (value == null || ["string", "number", "boolean"].includes(typeof value)) {
    return;
  }
  throw new JobStatusContractError(`${path} contains unsupported value type`);
}

export function buildJobStatusEnvelope(options: {
  job: JobStatusRecord;
  request_id: string;
  timestamp?: string;
  include_operator_metadata?: boolean;
}): JobStatusHttpResponse["body"] {
  const status = requireRenderJobStatus(options.job.status);
  const payload: Record<string, unknown> = {
    jobId: requireNonEmpty(options.job.job_id, "job_id"),
    status,
    claimVersion: requireNonNegativeInt(options.job.claim_version, "claim_version"),
    progress: requireNonNegativeInt(options.job.progress, "progress"),
  };

  if ((payload.progress as number) > 100) {
    throw new JobStatusContractError("progress must be <= 100");
  }

  const documentId = normalizeOptionalString(options.job.document_id, "document_id");
  if (documentId !== undefined) {
    payload.documentId = documentId;
  }
  const snapshotId = normalizeOptionalString(options.job.snapshot_id, "snapshot_id");
  if (snapshotId !== undefined) {
    payload.snapshotId = snapshotId;
  }
  const resultUrl = normalizeOptionalString(options.job.result_url, "result_url");
  if (resultUrl !== undefined) {
    payload.resultUrl = resultUrl;
  }
  const warnings = normalizeOptionalObjectList(options.job.warnings, "warnings");
  if (warnings !== undefined) {
    payload.warnings = warnings;
  }
  if (options.job.fallback_applied != null) {
    if (typeof options.job.fallback_applied !== "boolean") {
      throw new JobStatusContractError("fallback_applied must be a bool");
    }
    payload.fallbackApplied = options.job.fallback_applied;
  }
  const fallbackReason = normalizeOptionalString(options.job.fallback_reason, "fallback_reason");
  if (fallbackReason !== undefined) {
    payload.fallbackReason = fallbackReason;
  }
  const deterministicManifest = normalizeOptionalRecord(
    options.job.deterministic_manifest,
    "deterministic_manifest",
  );
  if (deterministicManifest !== undefined) {
    payload.deterministicManifest = deterministicManifest;
  }
  if (options.include_operator_metadata && options.job.operator_metadata != null) {
    payload.operatorMetadata = normalizeOptionalRecord(
      options.job.operator_metadata,
      "operator_metadata",
    );
  }
  const error = normalizeOptionalRecord(options.job.error, "error");
  if (error !== undefined) {
    payload.error = error;
  }

  const envelope = {
    data: payload,
    meta: {
      requestId: requireNonEmpty(options.request_id, "request_id"),
      timestamp: options.timestamp
        ? requireNonEmpty(options.timestamp, "timestamp")
        : new Date().toISOString(),
    },
  };
  assertPublicJobStatusResponseSafe(envelope);
  return envelope;
}

export function buildJobStatusResponse(options: {
  job: JobStatusRecord;
  request_id: string;
  timestamp?: string;
  include_operator_metadata?: boolean;
}): JobStatusHttpResponse {
  const status = requireRenderJobStatus(options.job.status);
  const retryAfterSeconds = normalizeOptionalPositiveInt(
    options.job.retry_after_seconds,
    "retry_after_seconds",
  );
  const headers: Record<string, string> = {};
  if (ACTIVE_JOB_STATUSES.has(status) && retryAfterSeconds !== undefined) {
    headers["Retry-After"] = String(retryAfterSeconds);
  }

  return {
    status_code: 200,
    headers,
    body: buildJobStatusEnvelope(options),
  };
}

export function evaluateJobLookup(input: {
  job?: JobStatusRecord;
  workspace_id: string;
  actor_id: string;
  authenticated: boolean;
}): JobLookupDecision {
  const workspaceId = requireNonEmpty(input.workspace_id, "workspace_id");
  const actorId = requireNonEmpty(input.actor_id, "actor_id");

  if (!input.authenticated) {
    return {
      action: "reject",
      status_code: 401,
      reason: "unauthenticated",
      job: input.job,
    };
  }

  if (!input.job) {
    return {
      action: "reject",
      status_code: 404,
      reason: "job_not_found",
    };
  }

  if (input.job.workspace_id !== workspaceId || input.job.actor_id !== actorId) {
    return {
      action: "reject",
      status_code: 403,
      reason: "forbidden_scope",
      job: input.job,
    };
  }

  return {
    action: "accept",
    status_code: 200,
    reason: "job_status_available",
    job: input.job,
  };
}

export function createInMemoryJobStatusRepository(seed: JobStatusRecord[] = []): JobStatusRepository {
  const jobs = new Map<string, JobStatusRecord>();

  for (const item of seed) {
    const normalized = normalizeJobRecord(item);
    if (jobs.has(normalized.job_id)) {
      throw new JobStatusContractError(`Duplicate job id '${normalized.job_id}'`);
    }
    jobs.set(normalized.job_id, normalized);
  }

  return {
    getByJobId(jobId) {
      return jobs.get(requireNonEmpty(jobId, "job_id"));
    },
    save(job) {
      const normalized = normalizeJobRecord(job);
      jobs.set(normalized.job_id, normalized);
      return normalized;
    },
  };
}

function normalizeJobRecord(job: JobStatusRecord): JobStatusRecord {
  const normalized: JobStatusRecord = {
    job_id: requireNonEmpty(job.job_id, "job_id"),
    workspace_id: requireNonEmpty(job.workspace_id, "workspace_id"),
    actor_id: requireNonEmpty(job.actor_id, "actor_id"),
    status: requireRenderJobStatus(job.status),
    claim_version: requireNonNegativeInt(job.claim_version, "claim_version"),
    progress: requireNonNegativeInt(job.progress, "progress"),
  };

  if (normalized.progress > 100) {
    throw new JobStatusContractError("progress must be <= 100");
  }

  const documentId = normalizeOptionalString(job.document_id, "document_id");
  if (documentId !== undefined) {
    normalized.document_id = documentId;
  }
  const snapshotId = normalizeOptionalString(job.snapshot_id, "snapshot_id");
  if (snapshotId !== undefined) {
    normalized.snapshot_id = snapshotId;
  }
  const resultUrl = normalizeOptionalString(job.result_url, "result_url");
  if (resultUrl !== undefined) {
    normalized.result_url = resultUrl;
  }
  const warnings = normalizeOptionalObjectList(job.warnings, "warnings");
  if (warnings !== undefined) {
    normalized.warnings = warnings;
  }
  if (job.fallback_applied != null) {
    if (typeof job.fallback_applied !== "boolean") {
      throw new JobStatusContractError("fallback_applied must be a bool");
    }
    normalized.fallback_applied = job.fallback_applied;
  }
  const fallbackReason = normalizeOptionalString(job.fallback_reason, "fallback_reason");
  if (fallbackReason !== undefined) {
    normalized.fallback_reason = fallbackReason;
  }
  const deterministicManifest = normalizeOptionalRecord(job.deterministic_manifest, "deterministic_manifest");
  if (deterministicManifest !== undefined) {
    normalized.deterministic_manifest = deterministicManifest;
  }
  const operatorMetadata = normalizeOptionalRecord(job.operator_metadata, "operator_metadata");
  if (operatorMetadata !== undefined) {
    normalized.operator_metadata = operatorMetadata;
  }
  const error = normalizeOptionalRecord(job.error, "error");
  if (error !== undefined) {
    normalized.error = error;
  }
  const retryAfterSeconds = normalizeOptionalPositiveInt(job.retry_after_seconds, "retry_after_seconds");
  if (retryAfterSeconds !== undefined) {
    normalized.retry_after_seconds = retryAfterSeconds;
  }
  const workerLeaseToken = normalizeOptionalString(job.worker_lease_token, "worker_lease_token");
  if (workerLeaseToken !== undefined) {
    normalized.worker_lease_token = workerLeaseToken;
  }
  const retryTrace = normalizeOptionalObjectList(job.retry_trace, "retry_trace");
  if (retryTrace !== undefined) {
    normalized.retry_trace = retryTrace;
  }
  const budgetPressure = normalizeOptionalString(job.budget_pressure, "budget_pressure");
  if (budgetPressure !== undefined) {
    normalized.budget_pressure = budgetPressure;
  }
  const memoryPressure = normalizeOptionalString(job.memory_pressure, "memory_pressure");
  if (memoryPressure !== undefined) {
    normalized.memory_pressure = memoryPressure;
  }

  return normalized;
}

export function createJobStatusGateway(deps: { repository: JobStatusRepository }) {
  return {
    getStatus(input: {
      job_id: string;
      workspace_id: string;
      actor_id: string;
      authenticated: boolean;
      request_id: string;
      timestamp?: string;
      include_operator_metadata?: boolean;
    }): JobLookupDecision {
      const requestId = requireNonEmpty(input.request_id, "request_id");
      const jobId = requireNonEmpty(input.job_id, "job_id");
      const job = deps.repository.getByJobId(jobId);
      const decision = evaluateJobLookup({
        job,
        workspace_id: input.workspace_id,
        actor_id: input.actor_id,
        authenticated: input.authenticated,
      });
      if (decision.action !== "accept" || !decision.job) {
        return decision;
      }

      return {
        action: "accept",
        status_code: 200,
        reason: "job_status_available",
        job: decision.job,
        response: buildJobStatusResponse({
          job: decision.job,
          request_id: requestId,
          timestamp: input.timestamp,
          include_operator_metadata: input.include_operator_metadata,
        }),
      };
    },
  };
}
