import { canonicalObservabilityPack, defaultRuntimeProfile } from "@textbridge/config";
import {
  createApiAuditLogEvent,
  createHealthSnapshot,
  createServiceObservabilitySnapshot,
  type ApiAuditLogEvent,
  type CreateApiAuditLogEventInput,
} from "@textbridge/contracts";

export interface ApiAuditEmitter {
  emit(input: CreateApiAuditLogEventInput): ApiAuditLogEvent;
  readonly events: readonly ApiAuditLogEvent[];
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
  };
}
