import canonicalRuntimeProfile from "./canonical-runtime-profile.json";
import goldenSetMvpManifestJson from "./golden-set-mvp.json";
import observabilityPackJson from "./observability-pack.json";

export const defaultRuntimeProfile = {
  name: canonicalRuntimeProfile.profileName,
  maxWorkspaceGiB: canonicalRuntimeProfile.resources.memoryGiB,
  queue: "local-dev",
  worker: canonicalRuntimeProfile.worker,
  retryPolicies: canonicalRuntimeProfile.retryPolicies,
} as const;

export const canonicalRetryPolicies = canonicalRuntimeProfile.retryPolicies;

export function getCanonicalRuntimeProfile() {
  return canonicalRuntimeProfile;
}

export function getRuntimeProfileName(): string {
  return defaultRuntimeProfile.name;
}

export interface ObservabilityDashboardInventory {
  dashboardId: string;
  service: "api" | "worker-parse" | "worker-render";
  signals: Array<"latency" | "error" | "queue" | "throughput" | "memory">;
}

export interface ObservabilitySignalDefinition {
  name: string;
  metricFamily: "latency" | "error" | "queue" | "throughput" | "memory";
  services: Array<"api" | "worker-parse" | "worker-render">;
  labels: Array<
    | "service"
    | "environment"
    | "runtime_profile"
    | "stage"
    | "outcome"
    | "severity"
    | "metric_family"
  >;
}

export interface ObservabilityAlertDefinition {
  alert: string;
  metricFamily: "latency" | "error" | "queue" | "throughput" | "memory";
  severity: "warning" | "critical";
  evaluationWindowMinutes: number;
  condition: string;
}

export interface ObservabilityPack {
  storyRef: "E7-S5";
  issueId: string;
  releaseStage: "launch-readiness";
  dashboardInventory: ObservabilityDashboardInventory[];
  lowCardinalityPolicy: {
    allowedLabelKeys: Array<
      | "service"
      | "environment"
      | "runtime_profile"
      | "stage"
      | "outcome"
      | "severity"
      | "metric_family"
    >;
    forbiddenLabelKeys: string[];
  };
  signals: ObservabilitySignalDefinition[];
  alerts: ObservabilityAlertDefinition[];
}

export const canonicalObservabilityPack = observabilityPackJson as ObservabilityPack;

export function getCanonicalObservabilityPack(): ObservabilityPack {
  return canonicalObservabilityPack;
}

export interface GoldenSetDomainInventory {
  domain: "UI" | "MANGA";
  label: "UI" | "MANGA";
  collectedAt: string;
  pageIds: string[];
}

export interface GoldenSetBoundaryFixture {
  fixtureId: string;
  domain: "UI" | "MANGA";
  policyFamily: "stage3-threshold" | "overflow-fit";
  threshold: number;
  tolerance: number;
}

export interface GoldenSetMvpManifest {
  schemaVersion: string;
  manifestVersion: string;
  generatedAt: string;
  requiredDomains: Record<"UI" | "MANGA", number>;
  freshnessPolicy: {
    maxAgeDays: number;
  };
  domains: GoldenSetDomainInventory[];
  boundaryFixtures: GoldenSetBoundaryFixture[];
}

export const goldenSetMvpManifest = goldenSetMvpManifestJson as GoldenSetMvpManifest;

export function getGoldenSetMvpManifest(): GoldenSetMvpManifest {
  return goldenSetMvpManifest;
}
