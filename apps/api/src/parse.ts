import {
  buildApiCapacityLimitErrorResponse,
  buildApiRequestLimitErrorResponse,
  createApiAuditLogEvent,
  evaluateApiCapacityLimits,
  evaluateApiRequestLimits,
  type ApiAuditLogEvent,
  type ApiCapacityLimitDecision,
  type ApiRequestLimitDecision,
} from "../../../packages/contracts/src/index.ts";

export const parseDocumentStatuses = [
  "UPLOADED",
  "PARSING",
  "LAYOUT_READY",
  "HAS_ACTIVE_RENDER_JOB",
  "COMPLETED",
  "FAILED",
] as const;

export type ParseDocumentStatus = (typeof parseDocumentStatuses)[number];

export interface ParseDocumentRecord {
  document_id: string;
  workspace_id: string;
  actor_id: string;
  file_url: string;
  status: ParseDocumentStatus;
  provider_payload_ref?: string | null;
  provider_payload_hash?: string | null;
}

export interface ParseDispatchPayload {
  document_id: string;
  workspace_id: string;
  actor_id: string;
  file_url: string;
  force_ocr: boolean;
  provider_hint?: string | null;
  provider_payload_ref?: string | null;
  provider_payload_hash?: string | null;
}

export interface ParseAcceptedEnvelope {
  data: {
    documentId: string;
    status: "PARSING";
  };
  meta: {
    requestId: string;
    timestamp: string;
  };
}

export interface ParseErrorEnvelope {
  error: {
    code: string;
    message: string;
    details: Record<string, string | number>;
  };
}

export interface ParseStartDecision {
  action: "accept" | "reject";
  status_code: number;
  reason:
    | "parse_accepted"
    | "unauthenticated"
    | "unknown_file_url"
    | "forbidden_scope"
    | "invalid_document_state"
    | "rate_limit_exceeded"
    | "quota_exceeded"
    | "payload_size_exceeded"
    | "page_count_exceeded"
    | "timeout_exceeded";
  document?: ParseDocumentRecord;
  error_code?: string;
  audit_event: ApiAuditLogEvent;
  response: ParseAcceptedEnvelope | ParseErrorEnvelope;
}

export interface StartParseRequest {
  workspace_id: string;
  actor_id: string;
  file_url: string;
  authenticated: boolean;
  request_id: string;
  force_ocr?: boolean;
  provider_hint?: string | null;
  payload_size_bytes?: number | null;
  page_count?: number | null;
  elapsed_seconds?: number | null;
  rate_limit_remaining?: number | null;
  quota_remaining?: number | null;
  retry_after_seconds?: number | null;
}

export interface ParseDocumentRepository {
  getByFileUrl(fileUrl: string): ParseDocumentRecord | undefined;
  save(document: ParseDocumentRecord): ParseDocumentRecord;
}

export interface ParseDispatchSink {
  dispatch(payload: ParseDispatchPayload): void;
}

export interface ParseAuditSink {
  emit(event: ApiAuditLogEvent): ApiAuditLogEvent;
  readonly events: readonly ApiAuditLogEvent[];
}

const PARSE_ENDPOINT = "/v2/documents/parse" as const;
const PARSE_STARTABLE_STATUSES = new Set<ParseDocumentStatus>(["UPLOADED"]);
const BLOCKED_PUBLIC_KEY_FRAGMENTS = [
  "providerpayload",
  "providerpayloadhash",
  "providerpayloadref",
  "providerpayloadurl",
  "rawpayload",
  "rawtext",
  "rawresponse",
  "leasetoken",
  "workerlease",
  "dispatchpayload",
  "internal",
] as const;
const ERROR_MESSAGES: Record<string, string> = {
  ERROR_PAYLOAD_TOO_LARGE: "Payload exceeds the configured size limit",
  ERROR_PAGE_COUNT_LIMIT_EXCEEDED: "Document page count exceeds the configured page limit",
  ERROR_REQUEST_TIMEOUT: "Request exceeded the configured timeout budget",
  ERROR_RATE_LIMIT_EXCEEDED: "Rate limit exceeded for this endpoint",
  ERROR_QUOTA_EXCEEDED: "Workspace quota exceeded for this endpoint",
  ERROR_AUTH_REQUIRED: "Authentication is required for this endpoint",
  ERROR_UNKNOWN_FILE_URL: "Requested file URL is unknown",
  ERROR_FORBIDDEN_SCOPE: "Document access is outside caller scope",
  ERROR_INVALID_DOCUMENT_STATE: "Document is not in a parse-startable state",
};

export class ParseEndpointContractError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "ParseEndpointContractError";
  }
}

function requireNonEmpty(value: string, fieldName: string): string {
  if (typeof value !== "string") {
    throw new ParseEndpointContractError(`${fieldName} must be a string`);
  }
  const normalized = value.trim();
  if (!normalized) {
    throw new ParseEndpointContractError(`${fieldName} must be non-empty`);
  }
  return normalized;
}

function requireHttpUrl(fileUrl: string): string {
  const normalized = requireNonEmpty(fileUrl, "file_url");
  if (!normalized.startsWith("http://") && !normalized.startsWith("https://")) {
    throw new ParseEndpointContractError("file_url must be an http(s) URL");
  }
  return normalized;
}

function normalizeOptionalString(value: string | null | undefined, fieldName: string): string | null {
  if (value == null) {
    return null;
  }
  return requireNonEmpty(value, fieldName);
}

function normalizeOptionalNonNegativeInt(value: number | null | undefined, fieldName: string): number | null {
  if (value == null) {
    return null;
  }
  if (!Number.isInteger(value) || value < 0) {
    throw new ParseEndpointContractError(`${fieldName} must be a non-negative integer`);
  }
  return value;
}

function createParseAuditEvent(input: {
  request_id: string;
  workspace_id: string;
  actor_id: string;
  result_code: number;
  decision: "allow" | "reject";
  reason: string;
  error_code?: string;
  retry_after_seconds?: number | null;
}): ApiAuditLogEvent {
  return createApiAuditLogEvent({
    request_id: input.request_id,
    workspace_id: input.workspace_id,
    actor_id: input.actor_id,
    endpoint: PARSE_ENDPOINT,
    result_code: input.result_code,
    decision: input.decision,
    reason: input.reason,
    error_code: input.error_code,
    retry_after_seconds: input.retry_after_seconds ?? undefined,
  });
}

function createRejectEnvelope(options: {
  request_id: string;
  error_code: string;
  retry_after_seconds?: number | null;
}): ParseErrorEnvelope {
  const details: Record<string, string | number> = {
    requestId: requireNonEmpty(options.request_id, "request_id"),
  };
  if (options.retry_after_seconds != null) {
    details.retryAfterSeconds = options.retry_after_seconds;
  }

  const envelope: ParseErrorEnvelope = {
    error: {
      code: options.error_code,
      message: ERROR_MESSAGES[options.error_code] ?? "Parse request rejected",
      details,
    },
  };
  assertPublicParseResponseSafe(envelope);
  return envelope;
}

function mapLimitDecisionToEnvelope(
  decision: ApiRequestLimitDecision | ApiCapacityLimitDecision,
): ParseErrorEnvelope {
  if (decision.error_code === "ERROR_RATE_LIMIT_EXCEEDED" || decision.error_code === "ERROR_QUOTA_EXCEEDED") {
    return buildApiCapacityLimitErrorResponse(decision);
  }
  return buildApiRequestLimitErrorResponse(decision);
}

export function assertPublicParseResponseSafe(payload: unknown): void {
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
        throw new ParseEndpointContractError(`${path}.${key} is internal-only and must not be public`);
      }
      walkPublicPayload(nested, `${path}.${key}`);
    }
    return;
  }
  if (value == null || ["string", "number", "boolean"].includes(typeof value)) {
    return;
  }
  throw new ParseEndpointContractError(`${path} contains unsupported value type`);
}

export function buildParseAcceptedEnvelope(options: {
  document: ParseDocumentRecord;
  request_id: string;
  timestamp?: string;
}): ParseAcceptedEnvelope {
  if (options.document.status !== "PARSING") {
    throw new ParseEndpointContractError("parse accepted envelope requires document status 'PARSING'");
  }

  const envelope: ParseAcceptedEnvelope = {
    data: {
      documentId: options.document.document_id,
      status: "PARSING",
    },
    meta: {
      requestId: requireNonEmpty(options.request_id, "request_id"),
      timestamp: options.timestamp ? requireNonEmpty(options.timestamp, "timestamp") : new Date().toISOString(),
    },
  };
  assertPublicParseResponseSafe(envelope);
  return envelope;
}

function rejectDecision(options: {
  request_id: string;
  workspace_id: string;
  actor_id: string;
  status_code: number;
  reason: ParseStartDecision["reason"];
  error_code: string;
  retry_after_seconds?: number | null;
  document?: ParseDocumentRecord;
  audit_event?: ApiAuditLogEvent;
  response?: ParseErrorEnvelope;
}): ParseStartDecision {
  const auditEvent =
    options.audit_event ??
    createParseAuditEvent({
      request_id: options.request_id,
      workspace_id: options.workspace_id,
      actor_id: options.actor_id,
      result_code: options.status_code,
      decision: "reject",
      reason: options.reason,
      error_code: options.error_code,
      retry_after_seconds: options.retry_after_seconds,
    });

  return {
    action: "reject",
    status_code: options.status_code,
    reason: options.reason,
    document: options.document,
    error_code: options.error_code,
    audit_event: auditEvent,
    response:
      options.response ??
      createRejectEnvelope({
        request_id: options.request_id,
        error_code: options.error_code,
        retry_after_seconds: options.retry_after_seconds,
      }),
  };
}

export function createParseEndpointOrchestrator(deps: {
  repository: ParseDocumentRepository;
  dispatch: ParseDispatchSink;
  audit: ParseAuditSink;
}) {
  return {
    startParse(input: StartParseRequest): ParseStartDecision {
      const requestId = requireNonEmpty(input.request_id, "request_id");
      const workspaceId = requireNonEmpty(input.workspace_id, "workspace_id");
      const actorId = requireNonEmpty(input.actor_id, "actor_id");
      const fileUrl = requireHttpUrl(input.file_url);
      const providerHint = normalizeOptionalString(input.provider_hint, "provider_hint");
      const rateLimitRemaining = normalizeOptionalNonNegativeInt(input.rate_limit_remaining, "rate_limit_remaining");
      const quotaRemaining = normalizeOptionalNonNegativeInt(input.quota_remaining, "quota_remaining");
      const retryAfterSeconds = normalizeOptionalNonNegativeInt(input.retry_after_seconds, "retry_after_seconds");

      const existing = deps.repository.getByFileUrl(fileUrl);
      if (!input.authenticated) {
        const decision = rejectDecision({
          request_id: requestId,
          workspace_id: workspaceId,
          actor_id: actorId,
          status_code: 401,
          reason: "unauthenticated",
          error_code: "ERROR_AUTH_REQUIRED",
        });
        deps.audit.emit(decision.audit_event);
        return decision;
      }

      if (!existing) {
        const decision = rejectDecision({
          request_id: requestId,
          workspace_id: workspaceId,
          actor_id: actorId,
          status_code: 400,
          reason: "unknown_file_url",
          error_code: "ERROR_UNKNOWN_FILE_URL",
        });
        deps.audit.emit(decision.audit_event);
        return decision;
      }

      if (existing.workspace_id !== workspaceId || existing.actor_id !== actorId) {
        const decision = rejectDecision({
          request_id: requestId,
          workspace_id: workspaceId,
          actor_id: actorId,
          status_code: 403,
          reason: "forbidden_scope",
          error_code: "ERROR_FORBIDDEN_SCOPE",
          document: existing,
        });
        deps.audit.emit(decision.audit_event);
        return decision;
      }

      if (!PARSE_STARTABLE_STATUSES.has(existing.status)) {
        const decision = rejectDecision({
          request_id: requestId,
          workspace_id: workspaceId,
          actor_id: actorId,
          status_code: 400,
          reason: "invalid_document_state",
          error_code: "ERROR_INVALID_DOCUMENT_STATE",
          document: existing,
        });
        deps.audit.emit(decision.audit_event);
        return decision;
      }

      const capacityDecision = evaluateApiCapacityLimits({
        request_id: requestId,
        actor_id: actorId,
        workspace_id: workspaceId,
        endpoint: PARSE_ENDPOINT,
        rate_limit_remaining: rateLimitRemaining,
        quota_remaining: quotaRemaining,
        retry_after_seconds: retryAfterSeconds,
      });
      if (capacityDecision.action === "reject") {
        const decision = rejectDecision({
          request_id: requestId,
          workspace_id: workspaceId,
          actor_id: actorId,
          status_code: capacityDecision.status_code,
          reason: capacityDecision.reason,
          error_code: capacityDecision.error_code,
          retry_after_seconds: capacityDecision.audit_event.retry_after_seconds,
          document: existing,
          audit_event: capacityDecision.audit_event,
          response: mapLimitDecisionToEnvelope(capacityDecision),
        });
        deps.audit.emit(decision.audit_event);
        return decision;
      }

      const requestLimitDecision = evaluateApiRequestLimits({
        request_id: requestId,
        actor_id: actorId,
        workspace_id: workspaceId,
        endpoint: PARSE_ENDPOINT,
        payload_size_bytes: normalizeOptionalNonNegativeInt(input.payload_size_bytes, "payload_size_bytes") ?? undefined,
        page_count: normalizeOptionalNonNegativeInt(input.page_count, "page_count") ?? undefined,
        elapsed_seconds: normalizeOptionalNonNegativeInt(input.elapsed_seconds, "elapsed_seconds") ?? undefined,
      });
      if (requestLimitDecision.action === "reject") {
        const decision = rejectDecision({
          request_id: requestId,
          workspace_id: workspaceId,
          actor_id: actorId,
          status_code: requestLimitDecision.status_code,
          reason: requestLimitDecision.reason,
          error_code: requestLimitDecision.error_code,
          document: existing,
          audit_event: requestLimitDecision.audit_event,
          response: mapLimitDecisionToEnvelope(requestLimitDecision),
        });
        deps.audit.emit(decision.audit_event);
        return decision;
      }

      const updated: ParseDocumentRecord = {
        ...existing,
        status: "PARSING",
      };
      deps.repository.save(updated);
      deps.dispatch.dispatch({
        document_id: updated.document_id,
        workspace_id: updated.workspace_id,
        actor_id: updated.actor_id,
        file_url: updated.file_url,
        force_ocr: input.force_ocr ?? false,
        provider_hint: providerHint,
        provider_payload_ref: updated.provider_payload_ref ?? null,
        provider_payload_hash: updated.provider_payload_hash ?? null,
      });
      const auditEvent = deps.audit.emit(requestLimitDecision.audit_event);
      return {
        action: "accept",
        status_code: 202,
        reason: "parse_accepted",
        document: updated,
        audit_event: auditEvent,
        response: buildParseAcceptedEnvelope({
          document: updated,
          request_id: requestId,
        }),
      };
    },
  };
}

export function createInMemoryParseDocumentRepository(seed: ParseDocumentRecord[] = []) {
  const documents = new Map<string, ParseDocumentRecord>();
  for (const item of seed) {
    documents.set(requireHttpUrl(item.file_url), { ...item });
  }

  return {
    getByFileUrl(fileUrl: string) {
      return documents.get(requireHttpUrl(fileUrl));
    },
    save(document: ParseDocumentRecord) {
      documents.set(requireHttpUrl(document.file_url), { ...document });
      return document;
    },
  } satisfies ParseDocumentRepository;
}

export function createInMemoryDispatchSink() {
  const payloads: ParseDispatchPayload[] = [];
  return {
    dispatch(payload: ParseDispatchPayload) {
      payloads.push({ ...payload });
    },
    get payloads() {
      return payloads;
    },
  };
}

export function createInMemoryAuditSink(): ParseAuditSink {
  const events: ApiAuditLogEvent[] = [];
  return {
    emit(event: ApiAuditLogEvent) {
      events.push(event);
      return event;
    },
    get events() {
      return events;
    },
  };
}

