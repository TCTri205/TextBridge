import { canonicalObservabilityPack, defaultRuntimeProfile } from "@textbridge/config";
import { createInMemoryWebhookDeliveryRepository, createWebhookDeliveryGateway } from "./webhooks.ts";
import {
  buildV2CompatibilityHeaders,
  createApiAuditLogEvent,
  createHealthSnapshot,
  createServiceObservabilitySnapshot,
  evaluateApiRequestLimits,
  evaluateWebhookRequest,
  getApiRequestLimitPolicy,
  listApiRequestLimitPolicies,
  validateDeprecationPlan,
  type ApiAuditLogEvent,
  type ApiRequestLimitDecision,
  type ApiRequestLimitEndpoint,
  type ApiRequestLimitPolicy,
  type CreateApiAuditLogEventInput,
  type DeprecationPlan,
  type WebhookVerificationDecision,
} from "@textbridge/contracts";

export {
  assertPublicParseResponseSafe,
  buildParseAcceptedEnvelope,
  createInMemoryAuditSink,
  createInMemoryDispatchSink,
  createInMemoryParseDocumentRepository,
  createParseEndpointOrchestrator,
  parseDocumentStatuses,
  type ParseAcceptedEnvelope,
  type ParseDispatchPayload,
  type ParseDocumentRecord,
  type ParseDocumentRepository,
  type ParseDocumentStatus,
  type ParseStartDecision,
  type StartParseRequest,
} from "./parse.ts";

export {
  buildBlocksEnvelope,
  createBlocksGateway,
  createInMemoryBlocksDocumentRepository,
  type BlockType,
  type BlocksDocumentRecord,
  type BlocksDocumentRepository,
  type BlocksErrorEnvelope,
  type BlocksResponseEnvelope,
  type CanonicalBlockRecord,
  type GetBlocksDecision,
  type GetBlocksRequest,
  type LayoutAnchorRecord,
  type LoadedPageRange,
} from "./blocks.ts";

export {
  assertPublicJobStatusResponseSafe,
  buildJobStatusEnvelope,
  buildJobStatusResponse,
  createInMemoryJobStatusRepository,
  createJobStatusGateway,
  evaluateJobLookup,
  requireRenderJobStatus,
  type JobLookupDecision,
  type JobStatusRecord,
  type JobStatusRepository,
} from "./jobs.ts";
export {
  createInMemoryLayoutDocumentRepository,
  createLayoutPatchGateway,
  type LayoutDocumentRecord,
  type LayoutDocumentRepository,
  type LayoutPatchAcceptedEnvelope,
  type LayoutPatchConflictEnvelope,
  type LayoutPatchDecision,
  type LayoutPatchRequest,
} from "./layout.ts";
export {
  createInMemoryRenderAuditSink,
  createInMemoryRenderJobRepository,
  createRenderSubmitGateway,
  resolveRenderExecutionProfile,
  type RenderAuditSink,
  type RenderDeliveryMode,
  type RenderExecutionProfile,
  type RenderJobRecord,
  type RenderJobRepository,
  type RenderSubmitAcceptedEnvelope,
  type RenderSubmitDecision,
  type RenderSubmitErrorEnvelope,
  type RenderSubmitRequest,
} from "./render.ts";

export {
  createInMemoryWebhookDeliveryRepository,
  createWebhookDeliveryGateway,
  type WebhookCallbackRequest,
  type WebhookCompletedCallbackRequest,
  type WebhookDeliveryGateway,
  type WebhookDeliveryRepository,
  type WebhookFailedCallbackRequest,
} from "./webhooks.ts";

export interface ApiAuditEmitter {
  emit(input: CreateApiAuditLogEventInput): ApiAuditLogEvent;
  readonly events: readonly ApiAuditLogEvent[];
}

export interface WebhookSecurityVerifier {
  verify(input: {
    nowUtcMs: number;
    signature: string | null | undefined;
    timestamp: string | null | undefined;
    nonce: string | null | undefined;
  }): WebhookVerificationDecision;
  readonly seenNonces: ReadonlySet<string>;
}

export interface ApiRequestLimitVerifier {
  evaluate(input: {
    request_id: string;
    actor_id: string;
    workspace_id: string;
    endpoint: ApiRequestLimitEndpoint;
    payload_size_bytes?: number | null;
    page_count?: number | null;
    elapsed_seconds?: number | null;
  }): ApiRequestLimitDecision;
  policyFor(endpoint: ApiRequestLimitEndpoint): ApiRequestLimitPolicy;
  readonly policies: readonly ApiRequestLimitPolicy[];
}

export interface CompatibilityHeaderGateway {
  setDeprecationPlan(endpoint: string, plan: DeprecationPlan): DeprecationPlan;
  buildHeaders(input: {
    endpoint: string;
    status_code: number;
    compatibility_policy?: string;
  }): Record<string, string>;
  readonly deprecationPlans: ReadonlyMap<string, DeprecationPlan>;
}

export function createApiAuditEmitter(): ApiAuditEmitter {
  const events: ApiAuditLogEvent[] = [];

  return {
    emit(input) {
      const event = createApiAuditLogEvent(input);
      events.push(event);
      return event;
    },
    get events() {
      return events;
    },
  };
}

export function createWebhookSecurityVerifier(): WebhookSecurityVerifier {
  const seenNonces = new Set<string>();

  return {
    verify(input) {
      return evaluateWebhookRequest({
        ...input,
        seenNonces,
      });
    },
    get seenNonces() {
      return seenNonces;
    },
  };
}

export function createApiRequestLimitVerifier(): ApiRequestLimitVerifier {
  return {
    evaluate(input) {
      return evaluateApiRequestLimits(input);
    },
    policyFor(endpoint) {
      return getApiRequestLimitPolicy(endpoint);
    },
    get policies() {
      return listApiRequestLimitPolicies();
    },
  };
}

export function createCompatibilityHeaderGateway(): CompatibilityHeaderGateway {
  const deprecationPlans = new Map<string, DeprecationPlan>();

  return {
    setDeprecationPlan(endpoint, plan) {
      const normalizedPlan = validateDeprecationPlan(plan);
      deprecationPlans.set(endpoint.trim(), normalizedPlan);
      return normalizedPlan;
    },
    buildHeaders(input) {
      return buildV2CompatibilityHeaders({
        endpoint: input.endpoint,
        status_code: input.status_code,
        compatibility_policy: input.compatibility_policy,
        deprecation_plan: deprecationPlans.get(input.endpoint.trim()) ?? null,
      });
    },
    get deprecationPlans() {
      return deprecationPlans;
    },
  };
}

export function bootstrapApi() {
  return {
    health: createHealthSnapshot("api", defaultRuntimeProfile.name),
    observability: createServiceObservabilitySnapshot({
      service: "api",
      profile: defaultRuntimeProfile.name,
      environment: "local-dev",
      signals: canonicalObservabilityPack.signals.filter((signal) => signal.services.includes("api")),
    }),
    audit: createApiAuditEmitter(),
    requestLimits: createApiRequestLimitVerifier(),
    compatibilityHeaders: createCompatibilityHeaderGateway(),
    webhookSecurity: createWebhookSecurityVerifier(),
    webhookDeliveries: createWebhookDeliveryGateway({
      repository: createInMemoryWebhookDeliveryRepository(),
    }),
  };
}



