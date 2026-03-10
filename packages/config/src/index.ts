import canonicalRuntimeProfile from "./canonical-runtime-profile.json";
import goldenSetMvpManifestJson from "./golden-set-mvp.json";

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
