import { canonicalObservabilityPack, defaultRuntimeProfile } from "@textbridge/config";
import {
  createApiAuditLogEvent,
  createHealthSnapshot,
  createServiceObservabilitySnapshot,
  evaluateWebhookRequest,
  type ApiAuditLogEvent,
  type CreateApiAuditLogEventInput,
  type WebhookVerificationDecision,
} from "@textbridge/contracts";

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
    webhookSecurity: createWebhookSecurityVerifier(),
  };
}
