export const runtimeServices = ["api", "web", "worker-parse", "worker-render"] as const;

export type RuntimeService = (typeof runtimeServices)[number];

export interface HealthSnapshot {
  service: RuntimeService;
  profile: string;
  status: "ok";
}

export interface JobEnvelope {
  jobId: string;
  profile: string;
  sourceUri: string;
  stage: "parse" | "render";
}

export function createHealthSnapshot(service: RuntimeService, profile: string): HealthSnapshot {
  return {
    service,
    profile,
    status: "ok",
  };
}
