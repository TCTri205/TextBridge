import canonicalRuntimeProfile from "./canonical-runtime-profile.json";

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
