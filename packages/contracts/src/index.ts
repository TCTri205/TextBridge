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

export interface LoadedPageRange {
  from: number;
  to: number;
}

export interface BlocksWindowRequest {
  pageStart: number;
  pageEnd: number;
}

export const LARGE_DOCUMENT_TEXT_BLOCK_THRESHOLD = 3000;
export const LARGE_DOCUMENT_PREFETCH_RADIUS = 1;

export function createHealthSnapshot(service: RuntimeService, profile: string): HealthSnapshot {
  return {
    service,
    profile,
    status: "ok",
  };
}
