import { canonicalObservabilityPack, defaultRuntimeProfile } from "@textbridge/config";
import { createHealthSnapshot, createServiceObservabilitySnapshot } from "@textbridge/contracts";

export function bootstrapApi() {
  return {
    health: createHealthSnapshot("api", defaultRuntimeProfile.name),
    observability: createServiceObservabilitySnapshot({
      service: "api",
      profile: defaultRuntimeProfile.name,
      environment: "local-dev",
      signals: canonicalObservabilityPack.signals.filter((signal) => signal.services.includes("api")),
    }),
  };
}
