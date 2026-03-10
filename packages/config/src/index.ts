export const defaultRuntimeProfile = {
  name: "local-8gb",
  maxWorkspaceGiB: 8,
  queue: "local-dev",
} as const;

export function getRuntimeProfileName(): string {
  return defaultRuntimeProfile.name;
}
