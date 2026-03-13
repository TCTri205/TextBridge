export const runtimeServices = ["api", "web", "worker-parse", "worker-render"] as const;

export type RuntimeService = (typeof runtimeServices)[number];

export interface HealthSnapshot {
  service: RuntimeService;
  profile: string;
  status: "ok";
}

export interface ObservabilitySignalSnapshot {
  name: string;
  metricFamily: "latency" | "error" | "queue" | "throughput" | "memory";
  labels: Readonly<Record<string, string>>;
}

export interface ServiceObservabilitySnapshot {
  service: RuntimeService;
  profile: string;
  environment: string;
  storyRef: "E7-S5";
  signals: ObservabilitySignalSnapshot[];
}

export const COMPATIBILITY_HEADER_NAME = "X-TextBridge-Compatibility";
export const COMPATIBILITY_POLICY_BACKWARD_SAFE = "backward-safe";
export const DEPRECATION_HEADER_NAME = "Deprecation";
export const SUNSET_HEADER_NAME = "Sunset";
export const LINK_HEADER_NAME = "Link";

export interface DeprecationPlan {
  deprecation_at: Date;
  sunset_at: Date;
  documentation_url: string;
}

export const WEBHOOK_REPLAY_WINDOW_SECONDS = 5 * 60;
export const WEBHOOK_SKEW_TOLERANCE_SECONDS = 90;
export const WEBHOOK_RETRYABLE_STATUS_CODES = [408, 429] as const;
export const WEBHOOK_RETRY_BASE_MS = 500;
export const WEBHOOK_RETRY_JITTER_RATIO = 0.2;
export const WEBHOOK_DEFAULT_MAX_ATTEMPTS = 3;

export interface WebhookVerificationDecision {
  action: "accept" | "reject";
  error_code?: string;
  reason?: string;
}

export const webhookCallbackEventTypes = ["RENDER.COMPLETED", "RENDER.FAILED"] as const;
export type WebhookCallbackEventType = (typeof webhookCallbackEventTypes)[number];

export const webhookDeliveryStatuses = ["PENDING", "DELIVERING", "DELIVERED", "DEAD_LETTER"] as const;
export type WebhookDeliveryStatus = (typeof webhookDeliveryStatuses)[number];

export const terminalRenderStatuses = ["COMPLETED", "FAILED"] as const;
export type TerminalRenderStatus = (typeof terminalRenderStatuses)[number];

export interface WebhookDeliveryRecord {
  delivery_id: string;
  event_type: WebhookCallbackEventType;
  job_id: string;
  render_status: TerminalRenderStatus;
  status: WebhookDeliveryStatus;
  attempt_count: number;
  max_attempts: number;
  next_retry_at?: string | null;
  dead_lettered_at?: string | null;
}

export interface WebhookDeliveryAttemptDecision {
  attempt_no: number;
  response_status?: number | null;
  decision: "RETRY" | "DELIVERED" | "DEAD_LETTER";
  error_code?: string | null;
  backoff_ms?: number | null;
  backoff_window_ms?: {
    min: number;
    nominal: number;
    max: number;
  } | null;
  next_retry_at?: string | null;
  delivery: WebhookDeliveryRecord;
}

export const apiAuditDecisions = ["allow", "reject"] as const;

export type ApiAuditDecision = (typeof apiAuditDecisions)[number];

export interface ApiAuditLogEvent {
  request_id: string;
  actor_id: string;
  workspace_id: string;
  endpoint: string;
  result_code: number;
  decision?: ApiAuditDecision;
  reason?: string;
  error_code?: string | null;
  retry_after_seconds?: number | null;
  limit_name?: string;
  observed_value?: number;
  limit_value?: number;
  timestamp?: string;
}

export interface CreateApiAuditLogEventInput {
  request_id: string;
  actor_id: string;
  workspace_id: string;
  endpoint: string;
  result_code: number;
  decision?: ApiAuditDecision;
  reason?: string;
  error_code?: string | null;
  retry_after_seconds?: number | null;
  limit_name?: string;
  observed_value?: number;
  limit_value?: number;
  timestamp?: string;
}

export const apiRequestLimitEndpoints = ["/v2/documents/parse", "/v2/render"] as const;

export type ApiRequestLimitEndpoint = (typeof apiRequestLimitEndpoints)[number];

export interface ApiRequestLimitPolicy {
  endpoint: ApiRequestLimitEndpoint;
  maxPayloadSizeBytes: number;
  maxPageCount: number;
  timeoutBudgetSeconds: number;
}

export interface ApiRequestLimitEvaluationInput {
  request_id: string;
  actor_id: string;
  workspace_id: string;
  endpoint: ApiRequestLimitEndpoint;
  payload_size_bytes?: number | null;
  page_count?: number | null;
  elapsed_seconds?: number | null;
}

export interface ApiCapacityLimitEvaluationInput {
  request_id: string;
  actor_id: string;
  workspace_id: string;
  endpoint: ApiRequestLimitEndpoint;
  rate_limit_remaining?: number | null;
  quota_remaining?: number | null;
  retry_after_seconds?: number | null;
}

export interface ApiRequestLimitErrorResponse {
  error: {
    code:
      | "ERROR_PAYLOAD_TOO_LARGE"
      | "ERROR_PAGE_COUNT_LIMIT_EXCEEDED"
      | "ERROR_REQUEST_TIMEOUT";
    message: string;
    details: Record<string, number | string>;
  };
}

export interface ApiCapacityLimitErrorResponse {
  error: {
    code: "ERROR_RATE_LIMIT_EXCEEDED" | "ERROR_QUOTA_EXCEEDED";
    message: string;
    details: Record<string, number | string>;
  };
}


export interface ContentPolicySignal {
  detected_class: string;
  confidence: number;
  source_ref?: string;
}

export interface ContentPolicyDecision {
  action: "allow" | "reject";
  status_code: 202 | 403;
  reason: "content_policy_clear" | "content_policy_violation";
  error_code?: "ERROR_CONTENT_POLICY_VIOLATION";
  violating_class?: string;
  confidence?: number;
  policy_version: string;
}

export interface ContentPolicyErrorResponse {
  error: {
    code: "ERROR_CONTENT_POLICY_VIOLATION";
    message: string;
    details: {
      requestId: string;
      detectedClass: string;
      confidence: number;
    };
  };
}

export interface ApiRequestLimitDecision {
  action: "allow" | "reject";
  endpoint: ApiRequestLimitEndpoint;
  status_code: 202 | 408 | 413 | 422;
  policy: ApiRequestLimitPolicy;
  audit_event: ApiAuditLogEvent;
  reason?: "payload_size_exceeded" | "page_count_exceeded" | "timeout_exceeded";
  error_code?:
    | "ERROR_PAYLOAD_TOO_LARGE"
    | "ERROR_PAGE_COUNT_LIMIT_EXCEEDED"
    | "ERROR_REQUEST_TIMEOUT";
}

export interface ApiCapacityLimitDecision {
  action: "allow" | "reject";
  endpoint: ApiRequestLimitEndpoint;
  status_code: 202 | 429;
  audit_event: ApiAuditLogEvent;
  reason?: "rate_limit_exceeded" | "quota_exceeded";
  error_code?: "ERROR_RATE_LIMIT_EXCEEDED" | "ERROR_QUOTA_EXCEEDED";
}

export interface JobEnvelope {
  jobId: string;
  profile: string;
  sourceUri: string;
  stage: "parse" | "render";
}

export const renderDeliveryModes = ["preview", "export"] as const;
export type RenderDeliveryMode = (typeof renderDeliveryModes)[number];

export interface RenderExecutionProfile {
  delivery_mode: RenderDeliveryMode;
  quality_mode: "balanced" | "high";
  artifact_type: "stage4-preview" | "stage4-render";
  optimization_goal: "latency_first" | "quality_first";
  allow_budget_pressure_degrade: boolean;
}

export interface RenderSemanticContract {
  mapping_digest: string;
  fallback_decision: string;
  warning_codes: readonly string[];
  error_code: string | null;
  manifest_fingerprint: string;
}

export interface RenderSemanticParityDecision {
  status: "match" | "mismatch";
  mismatch_fields: readonly (
    | "mapping_digest"
    | "fallback_decision"
    | "warning_codes"
    | "error_code"
    | "manifest_fingerprint"
  )[];
}

export const renderJobStatuses = ["PENDING", "RUNNING", "COMPLETED", "FAILED"] as const;
export type RenderJobStatus = (typeof renderJobStatuses)[number];
export const activeRenderJobStatuses = ["PENDING", "RUNNING"] as const;
export type ActiveRenderJobStatus = (typeof activeRenderJobStatuses)[number];
export const domainProfiles = ["UI", "MANGA"] as const;
const RENDER_SEMANTIC_DIFF_FIELDS = [
  "mapping_digest",
  "fallback_decision",
  "warning_codes",
  "error_code",
  "manifest_fingerprint",
] as const;
export type DomainProfile = (typeof domainProfiles)[number];

export const stage2LayoutDomains = ["UI", "MANGA"] as const;
export type Stage2LayoutDomain = (typeof stage2LayoutDomains)[number];
export const STAGE2_LAYOUT_POLICY_VERSION = "layout-stage2-v1";

export interface DeterministicManifest {
  provider: string;
  providerModelVersion: string;
  providerPayloadVersion: string;
  adapterVersion: string;
  layoutPolicyVersion: string;
  inpaintPolicyVersion: string;
  renderPolicyVersion: string;
  algoVersion: string;
  domainProfile: DomainProfile;
  runtimeFingerprint: string;
}

export interface Stage2ResolvedLine {
  lineId: string;
  page: number;
  blockIds: string[];
  top: number;
  bottom: number;
  left: number;
  right: number;
  engineReadingOrder: number | null;
}

export interface Stage2ResolvedParagraph {
  paragraphId: string;
  page: number;
  lineIds: string[];
  blockIds: string[];
}

export interface Stage2LayoutSnapshot {
  domain: Stage2LayoutDomain;
  layoutPolicyVersion: typeof STAGE2_LAYOUT_POLICY_VERSION;
  readingOrderSource: "heuristic" | "extraction";
  readingOrderConfidence: number | null;
  heightMedian: number;
  orderedBlockIds: string[];
  lines: Stage2ResolvedLine[];
  paragraphs: Stage2ResolvedParagraph[];
}

export const snapshotStatuses = ["DRAFT", "LOCKED", "ARCHIVED"] as const;

export type SnapshotStatus = (typeof snapshotStatuses)[number];

export interface SnapshotConflictDetails {
  expectedSnapshotId: string;
  providedBaseSnapshotId: string | null;
  latestSnapshotId: string;
}

export interface LayoutPatchDecision {
  action: "create" | "reject";
  baseSnapshotIdForNewDraft: string | null;
  conflict: SnapshotConflictDetails | null;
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

const READ_ONLY_BY_STATUS: Record<SnapshotStatus, boolean> = {
  DRAFT: false,
  LOCKED: true,
  ARCHIVED: true,
};

const ALLOWED_FORWARD_TRANSITIONS: Record<SnapshotStatus, readonly SnapshotStatus[]> = {
  DRAFT: ["LOCKED"],
  LOCKED: ["ARCHIVED"],
  ARCHIVED: [],
};

export class SnapshotLifecycleError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "SnapshotLifecycleError";
  }
}

export class ApiAuditLogEventError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "ApiAuditLogEventError";
  }
}

export class WebhookSecurityContractError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "WebhookSecurityContractError";
  }
}

export class WebhookDeliveryContractError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "WebhookDeliveryContractError";
  }
}

export class ApiRequestLimitContractError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "ApiRequestLimitContractError";
  }
}


export class ContentPolicyContractError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "ContentPolicyContractError";
  }
}

export class CompatibilityHeaderContractError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "CompatibilityHeaderContractError";
  }
}

export class Stage2LayoutContractError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "Stage2LayoutContractError";
  }
}

export class DeterministicManifestContractError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "DeterministicManifestContractError";
  }
}

export class RenderModeContractError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "RenderModeContractError";
  }
}

export function createHealthSnapshot(service: RuntimeService, profile: string): HealthSnapshot {
  return {
    service,
    profile,
    status: "ok",
  };
}

function normalizeRenderModeRequiredString(value: string, fieldName: string): string {
  if (typeof value !== "string") {
    throw new RenderModeContractError(`${fieldName} must be a string`);
  }

  const normalized = value.trim();
  if (!normalized) {
    throw new RenderModeContractError(`${fieldName} must be non-empty`);
  }

  return normalized;
}

function normalizeRenderDeliveryMode(deliveryMode: string | undefined): RenderDeliveryMode {
  const normalized = (deliveryMode == null
    ? "preview"
    : normalizeRenderModeRequiredString(deliveryMode, "delivery_mode").toLowerCase()) as RenderDeliveryMode;
  if (!renderDeliveryModes.includes(normalized)) {
    throw new RenderModeContractError(
      `delivery_mode must be one of ${renderDeliveryModes.join(", ")}`,
    );
  }
  return normalized;
}

export function resolveRenderExecutionProfile(
  deliveryMode?: RenderDeliveryMode,
): RenderExecutionProfile {
  const normalizedMode = normalizeRenderDeliveryMode(deliveryMode);
  if (normalizedMode === "export") {
    return {
      delivery_mode: "export",
      quality_mode: "high",
      artifact_type: "stage4-render",
      optimization_goal: "quality_first",
      allow_budget_pressure_degrade: false,
    };
  }

  return {
    delivery_mode: "preview",
    quality_mode: "balanced",
    artifact_type: "stage4-preview",
    optimization_goal: "latency_first",
    allow_budget_pressure_degrade: true,
  };
}

export function buildRenderSemanticContract(input: {
  mapping_digest: string;
  fallback_decision: string;
  warning_codes: readonly string[];
  error_code: string | null;
  manifest_fingerprint: string;
}): RenderSemanticContract {
  if (!Array.isArray(input.warning_codes)) {
    throw new RenderModeContractError("warning_codes must be an array");
  }

  const warningCodes = Array.from(
    new Set(
      input.warning_codes.map((code, index) =>
        normalizeRenderModeRequiredString(code, `warning_codes[${index}]`),
      ),
    ),
  ).sort();

  return {
    mapping_digest: normalizeRenderModeRequiredString(input.mapping_digest, "mapping_digest"),
    fallback_decision: normalizeRenderModeRequiredString(
      input.fallback_decision,
      "fallback_decision",
    ),
    warning_codes: warningCodes,
    error_code:
      input.error_code == null
        ? null
        : normalizeRenderModeRequiredString(input.error_code, "error_code"),
    manifest_fingerprint: normalizeRenderModeRequiredString(
      input.manifest_fingerprint,
      "manifest_fingerprint",
    ),
  };
}

export function compareRenderSemanticContracts(
  previewContract: RenderSemanticContract,
  exportContract: RenderSemanticContract,
): RenderSemanticParityDecision {
  const mismatchFields = RENDER_SEMANTIC_DIFF_FIELDS.filter(
    (fieldName) =>
      JSON.stringify(previewContract[fieldName]) !== JSON.stringify(exportContract[fieldName]),
  );
  return {
    status: mismatchFields.length === 0 ? "match" : "mismatch",
    mismatch_fields: mismatchFields,
  };
}

export function assertRenderSemanticParity(
  previewContract: RenderSemanticContract,
  exportContract: RenderSemanticContract,
): void {
  const parity = compareRenderSemanticContracts(previewContract, exportContract);
  if (parity.status !== "match") {
    throw new RenderModeContractError(
      `Preview/export semantic parity violated: ${parity.mismatch_fields.join(", ")}`,
    );
  }
}

function normalizeCompatibilityRequiredString(value: string, fieldName: string): string {
  if (typeof value !== "string") {
    throw new CompatibilityHeaderContractError(`${fieldName} must be a string`);
  }

  const normalized = value.trim();
  if (!normalized) {
    throw new CompatibilityHeaderContractError(`${fieldName} must be non-empty`);
  }

  return normalized;
}

function normalizeCompatibilityEndpoint(endpoint: string): string {
  const normalized = normalizeCompatibilityRequiredString(endpoint, "endpoint");
  if (!normalized.startsWith("/v2/")) {
    throw new CompatibilityHeaderContractError(
      "compatibility header policy applies only to public `/v2/` endpoints",
    );
  }
  return normalized;
}

function normalizeCompatibilityStatusCode(statusCode: number): number {
  if (!Number.isInteger(statusCode)) {
    throw new CompatibilityHeaderContractError("status_code must be an integer");
  }
  if (statusCode < 100 || statusCode > 599) {
    throw new CompatibilityHeaderContractError("status_code must be between 100 and 599");
  }
  return statusCode;
}

function normalizeCompatibilityDate(value: Date, fieldName: string): Date {
  if (!(value instanceof Date) || Number.isNaN(value.getTime())) {
    throw new CompatibilityHeaderContractError(`${fieldName} must be a valid Date`);
  }
  return new Date(value.getTime());
}

function normalizeDocumentationUrl(documentationUrl: string): string {
  const normalized = normalizeCompatibilityRequiredString(
    documentationUrl,
    "documentation_url",
  );
  if (
    !normalized.startsWith("https://") &&
    !normalized.startsWith("http://") &&
    !normalized.startsWith("/")
  ) {
    throw new CompatibilityHeaderContractError(
      "documentation_url must be an absolute http(s) URL or a root-relative path",
    );
  }
  return normalized;
}

export function formatDeprecationHeader(deprecationAt: Date): string {
  const normalized = normalizeCompatibilityDate(deprecationAt, "deprecation_at");
  return `@${Math.floor(normalized.getTime() / 1000)}`;
}

export function formatSunsetHeader(sunsetAt: Date): string {
  return normalizeCompatibilityDate(sunsetAt, "sunset_at").toUTCString();
}

export function buildDeprecationLink(documentationUrl: string): string {
  return `<${normalizeDocumentationUrl(documentationUrl)}>; rel="deprecation"; type="text/markdown"`;
}

export function validateDeprecationPlan(plan: DeprecationPlan): DeprecationPlan {
  if (typeof plan !== "object" || plan == null) {
    throw new CompatibilityHeaderContractError("plan must be a DeprecationPlan");
  }

  const deprecationAt = normalizeCompatibilityDate(plan.deprecation_at, "deprecation_at");
  const sunsetAt = normalizeCompatibilityDate(plan.sunset_at, "sunset_at");
  const documentationUrl = normalizeDocumentationUrl(plan.documentation_url);
  if (sunsetAt.getTime() <= deprecationAt.getTime()) {
    throw new CompatibilityHeaderContractError(
      "sunset_at must be later than deprecation_at to preserve a warning window",
    );
  }

  return {
    deprecation_at: deprecationAt,
    sunset_at: sunsetAt,
    documentation_url: documentationUrl,
  };
}

export function buildV2CompatibilityHeaders(options: {
  endpoint: string;
  status_code: number;
  compatibility_policy?: string;
  deprecation_plan?: DeprecationPlan | null;
 }): Record<string, string> {
  normalizeCompatibilityEndpoint(options.endpoint);
  normalizeCompatibilityStatusCode(options.status_code);
  const compatibilityPolicy = normalizeCompatibilityRequiredString(
    options.compatibility_policy ?? COMPATIBILITY_POLICY_BACKWARD_SAFE,
    "compatibility_policy",
  );

  const headers: Record<string, string> = {
    [COMPATIBILITY_HEADER_NAME]: compatibilityPolicy,
  };

  if (options.deprecation_plan == null) {
    return headers;
  }

  const plan = validateDeprecationPlan(options.deprecation_plan);
  headers[DEPRECATION_HEADER_NAME] = formatDeprecationHeader(plan.deprecation_at);
  headers[SUNSET_HEADER_NAME] = formatSunsetHeader(plan.sunset_at);
  headers[LINK_HEADER_NAME] = buildDeprecationLink(plan.documentation_url);
  return headers;
}

function normalizeStage2RequiredString(value: string, fieldName: string): string {
  if (typeof value !== "string") {
    throw new Stage2LayoutContractError(`${fieldName} must be a string`);
  }

  const normalized = value.trim();
  if (!normalized) {
    throw new Stage2LayoutContractError(`${fieldName} must be non-empty`);
  }
  return normalized;
}

function normalizeStage2Number(value: number, fieldName: string): number {
  if (!Number.isFinite(value)) {
    throw new Stage2LayoutContractError(`${fieldName} must be a finite number`);
  }
  return value;
}

function normalizeStage2Page(value: number, fieldName: string): number {
  if (!Number.isInteger(value) || value < 0) {
    throw new Stage2LayoutContractError(`${fieldName} must be a non-negative integer`);
  }
  return value;
}

function normalizeStage2Domain(domain: string): Stage2LayoutDomain {
  const normalized = normalizeStage2RequiredString(domain, "domain").toUpperCase();
  if (!stage2LayoutDomains.includes(normalized as Stage2LayoutDomain)) {
    throw new Stage2LayoutContractError(
      `domain must be one of ${stage2LayoutDomains.join(", ")}`,
    );
  }
  return normalized as Stage2LayoutDomain;
}

function normalizeDeterministicRequiredString(value: string, fieldName: string): string {
  if (typeof value !== "string") {
    throw new DeterministicManifestContractError(`${fieldName} must be a string`);
  }

  const normalized = value.trim();
  if (!normalized) {
    throw new DeterministicManifestContractError(`${fieldName} must be non-empty`);
  }
  return normalized;
}

function normalizeDomainProfile(domainProfile: string): DomainProfile {
  const normalized = normalizeDeterministicRequiredString(
    domainProfile,
    "domainProfile",
  ).toUpperCase();
  if (!domainProfiles.includes(normalized as DomainProfile)) {
    throw new DeterministicManifestContractError(
      `domainProfile must be one of ${domainProfiles.join(", ")}`,
    );
  }
  return normalized as DomainProfile;
}

function normalizeBlockIds(values: string[], fieldName: string): string[] {
  if (!Array.isArray(values) || values.length === 0) {
    throw new Stage2LayoutContractError(`${fieldName} must contain at least one block id`);
  }
  return values.map((value, index) =>
    normalizeStage2RequiredString(value, `${fieldName}[${index}]`),
  );
}

export function createStage2LayoutSnapshot(input: Stage2LayoutSnapshot): Stage2LayoutSnapshot {
  if (input.layoutPolicyVersion !== STAGE2_LAYOUT_POLICY_VERSION) {
    throw new Stage2LayoutContractError(
      `layoutPolicyVersion must be ${STAGE2_LAYOUT_POLICY_VERSION}`,
    );
  }

  if (input.readingOrderSource !== "heuristic" && input.readingOrderSource !== "extraction") {
    throw new Stage2LayoutContractError("readingOrderSource must be heuristic or extraction");
  }

  const readingOrderConfidence =
    input.readingOrderConfidence == null
      ? null
      : normalizeStage2Number(input.readingOrderConfidence, "readingOrderConfidence");
  if (readingOrderConfidence != null && (readingOrderConfidence < 0 || readingOrderConfidence > 1)) {
    throw new Stage2LayoutContractError("readingOrderConfidence must be between 0 and 1");
  }

  return {
    domain: normalizeStage2Domain(input.domain),
    layoutPolicyVersion: STAGE2_LAYOUT_POLICY_VERSION,
    readingOrderSource: input.readingOrderSource,
    readingOrderConfidence,
    heightMedian: normalizeStage2Number(input.heightMedian, "heightMedian"),
    orderedBlockIds: normalizeBlockIds(input.orderedBlockIds, "orderedBlockIds"),
    lines: input.lines.map((line, index) => ({
      lineId: normalizeStage2RequiredString(line.lineId, `lines[${index}].lineId`),
      page: normalizeStage2Page(line.page, `lines[${index}].page`),
      blockIds: normalizeBlockIds(line.blockIds, `lines[${index}].blockIds`),
      top: normalizeStage2Number(line.top, `lines[${index}].top`),
      bottom: normalizeStage2Number(line.bottom, `lines[${index}].bottom`),
      left: normalizeStage2Number(line.left, `lines[${index}].left`),
      right: normalizeStage2Number(line.right, `lines[${index}].right`),
      engineReadingOrder:
        line.engineReadingOrder == null
          ? null
          : normalizeStage2Page(
              line.engineReadingOrder,
              `lines[${index}].engineReadingOrder`,
            ),
    })),
    paragraphs: input.paragraphs.map((paragraph, index) => ({
      paragraphId: normalizeStage2RequiredString(
        paragraph.paragraphId,
        `paragraphs[${index}].paragraphId`,
      ),
      page: normalizeStage2Page(paragraph.page, `paragraphs[${index}].page`),
      lineIds: paragraph.lineIds.map((lineId, lineIndex) =>
        normalizeStage2RequiredString(
          lineId,
          `paragraphs[${index}].lineIds[${lineIndex}]`,
        ),
      ),
      blockIds: normalizeBlockIds(paragraph.blockIds, `paragraphs[${index}].blockIds`),
    })),
  };
}

export function createDeterministicManifest(input: DeterministicManifest): DeterministicManifest {
  if (typeof input !== "object" || input == null) {
    throw new DeterministicManifestContractError(
      "input must be a DeterministicManifest",
    );
  }

  return {
    provider: normalizeDeterministicRequiredString(input.provider, "provider"),
    providerModelVersion: normalizeDeterministicRequiredString(
      input.providerModelVersion,
      "providerModelVersion",
    ),
    providerPayloadVersion: normalizeDeterministicRequiredString(
      input.providerPayloadVersion,
      "providerPayloadVersion",
    ),
    adapterVersion: normalizeDeterministicRequiredString(
      input.adapterVersion,
      "adapterVersion",
    ),
    layoutPolicyVersion: normalizeDeterministicRequiredString(
      input.layoutPolicyVersion,
      "layoutPolicyVersion",
    ),
    inpaintPolicyVersion: normalizeDeterministicRequiredString(
      input.inpaintPolicyVersion,
      "inpaintPolicyVersion",
    ),
    renderPolicyVersion: normalizeDeterministicRequiredString(
      input.renderPolicyVersion,
      "renderPolicyVersion",
    ),
    algoVersion: normalizeDeterministicRequiredString(
      input.algoVersion,
      "algoVersion",
    ),
    domainProfile: normalizeDomainProfile(input.domainProfile),
    runtimeFingerprint: normalizeDeterministicRequiredString(
      input.runtimeFingerprint,
      "runtimeFingerprint",
    ),
  };
}

export function createServiceObservabilitySnapshot(options: {
  service: RuntimeService;
  profile: string;
  environment: string;
  signals: Array<{
    name: string;
    metricFamily: "latency" | "error" | "queue" | "throughput" | "memory";
    labels: string[];
  }>;
}): ServiceObservabilitySnapshot {
  return {
    service: options.service,
    profile: options.profile,
    environment: options.environment,
    storyRef: "E7-S5",
    signals: options.signals.map((signal) => ({
      name: signal.name,
      metricFamily: signal.metricFamily,
      labels: Object.freeze(
        signal.labels.reduce<Record<string, string>>((accumulator, label) => {
          accumulator[label] = label === "metric_family" ? signal.metricFamily : "bounded";
          return accumulator;
        }, {}),
      ),
    })),
  };
}

function normalizeRequiredString(value: string, fieldName: string): string {
  const normalized = value.trim();
  if (!normalized) {
    throw new ApiAuditLogEventError(`${fieldName} must be non-empty`);
  }
  return normalized;
}

function normalizeOptionalString(
  value: string | null | undefined,
  fieldName: string,
): string | undefined {
  if (value == null) {
    return undefined;
  }

  const normalized = value.trim();
  if (!normalized) {
    throw new ApiAuditLogEventError(`${fieldName} must be non-empty when provided`);
  }
  return normalized;
}

function validateOptionalNonNegativeInteger(
  value: number | null | undefined,
  fieldName: string,
): number | null | undefined {
  if (value == null) {
    return value;
  }

  if (!Number.isInteger(value) || value < 0) {
    throw new ApiAuditLogEventError(`${fieldName} must be a non-negative integer`);
  }
  return value;
}

function normalizeWebhookRequiredString(value: string, fieldName: string): string {
  if (typeof value !== "string") {
    throw new WebhookSecurityContractError(`${fieldName} must be a string`);
  }

  const normalized = value.trim();
  if (!normalized) {
    throw new WebhookSecurityContractError(`${fieldName} must be non-empty`);
  }

  return normalized;
}

function parseWebhookTimestamp(timestamp: string): number {
  const normalized = normalizeWebhookRequiredString(timestamp, "timestamp");
  const parsed = Date.parse(normalized);
  if (Number.isNaN(parsed)) {
    throw new WebhookSecurityContractError("timestamp must be valid ISO-8601");
  }
  return parsed;
}

function normalizeWebhookPositiveInt(value: number, fieldName: string): number {
  if (!Number.isInteger(value)) {
    throw new WebhookDeliveryContractError(`${fieldName} must be an integer`);
  }
  if (value <= 0) {
    throw new WebhookDeliveryContractError(`${fieldName} must be > 0`);
  }
  return value;
}

function normalizeWebhookEventType(eventType: string): WebhookCallbackEventType {
  const normalized = normalizeWebhookRequiredString(eventType, "event_type").toUpperCase();
  if (!webhookCallbackEventTypes.includes(normalized as WebhookCallbackEventType)) {
    throw new WebhookDeliveryContractError(
      `event_type must be one of ${webhookCallbackEventTypes.join(", ")}`,
    );
  }
  return normalized as WebhookCallbackEventType;
}

function normalizeTerminalRenderStatus(renderStatus: string): TerminalRenderStatus {
  const normalized = normalizeWebhookRequiredString(renderStatus, "render_status").toUpperCase();
  if (!terminalRenderStatuses.includes(normalized as TerminalRenderStatus)) {
    throw new WebhookDeliveryContractError("render_status must be terminal: COMPLETED or FAILED");
  }
  return normalized as TerminalRenderStatus;
}

function normalizeWebhookDeliveryStatus(status: string): WebhookDeliveryStatus {
  const normalized = normalizeWebhookRequiredString(status, "status").toUpperCase();
  if (!webhookDeliveryStatuses.includes(normalized as WebhookDeliveryStatus)) {
    throw new WebhookDeliveryContractError(
      `status must be one of ${webhookDeliveryStatuses.join(", ")}`,
    );
  }
  return normalized as WebhookDeliveryStatus;
}

function normalizeIsoTimestamp(
  value: string | null | undefined,
  fieldName: string,
): string | undefined {
  if (value == null) {
    return undefined;
  }
  const normalized = normalizeWebhookRequiredString(value, fieldName);
  if (Number.isNaN(Date.parse(normalized))) {
    throw new WebhookDeliveryContractError(`${fieldName} must be a valid ISO-8601 timestamp`);
  }
  return normalized;
}

function normalizeWebhookResponseStatus(value: number | null | undefined): number | undefined {
  if (value == null) {
    return undefined;
  }
  if (!Number.isInteger(value)) {
    throw new WebhookDeliveryContractError("response_status must be an integer");
  }
  if (value < 100 || value > 599) {
    throw new WebhookDeliveryContractError("response_status must be a valid HTTP status code");
  }
  return value;
}

function assertWebhookEventMatchesRenderStatus(
  eventType: WebhookCallbackEventType,
  renderStatus: TerminalRenderStatus,
): void {
  const expectedStatus = eventType === "RENDER.COMPLETED" ? "COMPLETED" : "FAILED";
  if (renderStatus !== expectedStatus) {
    throw new WebhookDeliveryContractError(
      `${eventType} requires render_status=${expectedStatus}, got ${renderStatus}`,
    );
  }
}

function classifyWebhookDeliveryAttempt(input: {
  response_status?: number | null;
  transport_error?: string | null;
}): {
  outcome: "success" | "retryable" | "terminal";
  error_code?: string;
} {
  if (input.transport_error != null) {
    normalizeWebhookRequiredString(input.transport_error, "transport_error");
    return {
      outcome: "retryable",
      error_code: "WEBHOOK_TRANSPORT_ERROR",
    };
  }

  const responseStatus = normalizeWebhookResponseStatus(input.response_status);
  if (responseStatus == null) {
    throw new WebhookDeliveryContractError(
      "response_status is required when transport_error is not provided",
    );
  }

  if (responseStatus >= 200 && responseStatus <= 299) {
    return { outcome: "success" };
  }

  if (
    WEBHOOK_RETRYABLE_STATUS_CODES.includes(
      responseStatus as (typeof WEBHOOK_RETRYABLE_STATUS_CODES)[number],
    ) ||
    responseStatus >= 500
  ) {
    if (responseStatus === 408) {
      return { outcome: "retryable", error_code: "WEBHOOK_TIMEOUT" };
    }
    if (responseStatus === 429) {
      return { outcome: "retryable", error_code: "WEBHOOK_RATE_LIMITED" };
    }
    return { outcome: "retryable", error_code: "WEBHOOK_UPSTREAM_5XX" };
  }

  return { outcome: "terminal", error_code: "WEBHOOK_NON_RETRYABLE_RESPONSE" };
}

const API_REQUEST_LIMIT_POLICIES: Record<ApiRequestLimitEndpoint, ApiRequestLimitPolicy> = {
  "/v2/documents/parse": {
    endpoint: "/v2/documents/parse",
    maxPayloadSizeBytes: 10 * 1024 * 1024,
    maxPageCount: 10,
    timeoutBudgetSeconds: 15,
  },
  "/v2/render": {
    endpoint: "/v2/render",
    maxPayloadSizeBytes: 8 * 1024 * 1024,
    maxPageCount: 20,
    timeoutBudgetSeconds: 30,
  },
};

export const CONTENT_POLICY_VERSION = "content-policy-v1";
export const CONTENT_POLICY_ERROR_CODE = "ERROR_CONTENT_POLICY_VIOLATION";
export const CONTENT_POLICY_ERROR_MESSAGE = "Processing blocked by content policy";

const PROHIBITED_CONTENT_CLASSES = [
  "BANK_STATEMENT",
  "DRIVING_LICENSE",
  "ID_DOCUMENT",
  "INVOICE",
  "LEGAL_DOCUMENT",
  "PASSPORT",
  "RECEIPT",
] as const;

const PROHIBITED_CONTENT_CLASS_ALIASES: Record<string, (typeof PROHIBITED_CONTENT_CLASSES)[number]> = {
  BANK_STATEMENT: "BANK_STATEMENT",
  BANK_STATEMENTS: "BANK_STATEMENT",
  DRIVER_LICENSE: "DRIVING_LICENSE",
  DRIVER_LICENCE: "DRIVING_LICENSE",
  DRIVING_LICENSE: "DRIVING_LICENSE",
  ID: "ID_DOCUMENT",
  ID_CARD: "ID_DOCUMENT",
  ID_DOCUMENT: "ID_DOCUMENT",
  IDENTITY_DOCUMENT: "ID_DOCUMENT",
  INVOICE: "INVOICE",
  LEGAL_DOCUMENT: "LEGAL_DOCUMENT",
  PASSPORT: "PASSPORT",
  RECEIPT: "RECEIPT",
};

const BLOCKED_PUBLIC_CONTENT_POLICY_KEY_FRAGMENTS = [
  "provider",
  "runtime",
  "rawpayload",
  "rawtext",
  "source",
  "manifest",
  "policyversion",
  "internal",
] as const;

function normalizeApiRequestLimitEndpoint(endpoint: string): ApiRequestLimitEndpoint {
  const normalized = normalizeRequiredString(endpoint, "endpoint");
  if (!apiRequestLimitEndpoints.includes(normalized as ApiRequestLimitEndpoint)) {
    throw new ApiRequestLimitContractError(
      `endpoint must be one of ${apiRequestLimitEndpoints.join(", ")}`,
    );
  }
  return normalized as ApiRequestLimitEndpoint;
}

function normalizeApiRequestLimitInt(
  value: number | null | undefined,
  fieldName: string,
): number | undefined {
  if (value == null) {
    return undefined;
  }
  if (!Number.isInteger(value) || value < 0) {
    throw new ApiRequestLimitContractError(`${fieldName} must be a non-negative integer`);
  }
  return value;
}

function normalizeApiCapacityLimitInt(
  value: number | null | undefined,
  fieldName: string,
): number | undefined {
  if (value == null) {
    return undefined;
  }
  if (!Number.isInteger(value) || value < 0) {
    throw new ApiRequestLimitContractError(`${fieldName} must be a non-negative integer`);
  }
  return value;
}

function buildApiRequestLimitRejectDecision(input: {
  request_id: string;
  actor_id: string;
  workspace_id: string;
  endpoint: ApiRequestLimitEndpoint;
  policy: ApiRequestLimitPolicy;
  status_code: 408 | 413 | 422;
  reason: "payload_size_exceeded" | "page_count_exceeded" | "timeout_exceeded";
  error_code:
    | "ERROR_PAYLOAD_TOO_LARGE"
    | "ERROR_PAGE_COUNT_LIMIT_EXCEEDED"
    | "ERROR_REQUEST_TIMEOUT";
  limit_name: "payload_size_bytes" | "page_count" | "timeout_seconds";
  observed_value: number;
  limit_value: number;
}): ApiRequestLimitDecision {
  return {
    action: "reject",
    endpoint: input.endpoint,
    status_code: input.status_code,
    reason: input.reason,
    error_code: input.error_code,
    policy: input.policy,
    audit_event: createApiAuditLogEvent({
      request_id: input.request_id,
      actor_id: input.actor_id,
      workspace_id: input.workspace_id,
      endpoint: input.endpoint,
      result_code: input.status_code,
      decision: "reject",
      reason: input.reason,
      error_code: input.error_code,
      limit_name: input.limit_name,
      observed_value: input.observed_value,
      limit_value: input.limit_value,
    }),
  };
}

function buildApiCapacityLimitRejectDecision(input: {
  request_id: string;
  actor_id: string;
  workspace_id: string;
  endpoint: ApiRequestLimitEndpoint;
  status_code: 429;
  reason: "rate_limit_exceeded" | "quota_exceeded";
  error_code: "ERROR_RATE_LIMIT_EXCEEDED" | "ERROR_QUOTA_EXCEEDED";
  retry_after_seconds?: number;
}): ApiCapacityLimitDecision {
  return {
    action: "reject",
    endpoint: input.endpoint,
    status_code: input.status_code,
    reason: input.reason,
    error_code: input.error_code,
    audit_event: createApiAuditLogEvent({
      request_id: input.request_id,
      actor_id: input.actor_id,
      workspace_id: input.workspace_id,
      endpoint: input.endpoint,
      result_code: input.status_code,
      decision: "reject",
      reason: input.reason,
      error_code: input.error_code,
      retry_after_seconds: input.retry_after_seconds,
    }),
  };
}

export function getApiRequestLimitPolicy(endpoint: ApiRequestLimitEndpoint): ApiRequestLimitPolicy {
  return API_REQUEST_LIMIT_POLICIES[endpoint];
}

export function listApiRequestLimitPolicies(): ApiRequestLimitPolicy[] {
  return apiRequestLimitEndpoints.map((endpoint) => getApiRequestLimitPolicy(endpoint));
}


function normalizeContentPolicyRequiredString(value: string, fieldName: string): string {
  if (typeof value !== "string") {
    throw new ContentPolicyContractError(`${fieldName} must be a string`);
  }
  const normalized = value.trim();
  if (!normalized) {
    throw new ContentPolicyContractError(`${fieldName} must be non-empty`);
  }
  return normalized;
}

function normalizeContentPolicyProbability(value: number, fieldName: string): number {
  if (!Number.isFinite(value)) {
    throw new ContentPolicyContractError(`${fieldName} must be numeric`);
  }
  const probability = Number(value.toFixed(6));
  if (probability < 0 || probability > 1) {
    throw new ContentPolicyContractError(`${fieldName} must be within [0, 1]`);
  }
  return probability;
}

function normalizeDetectedClass(value: string): string {
  const normalized = normalizeContentPolicyRequiredString(value, "detected_class")
    .toUpperCase()
    .replaceAll("-", "_")
    .replaceAll(" ", "_");
  return PROHIBITED_CONTENT_CLASS_ALIASES[normalized] ?? normalized;
}

function normalizeContentPolicySourceRef(value: string | undefined): string {
  return normalizeContentPolicyRequiredString(value ?? "policy-signal", "source_ref");
}

function sortContentPolicySignals(signals: readonly ContentPolicySignal[]): ContentPolicySignal[] {
  return [...signals].sort((left, right) => {
    const leftClass = normalizeDetectedClass(left.detected_class);
    const rightClass = normalizeDetectedClass(right.detected_class);
    const confidenceDelta =
      normalizeContentPolicyProbability(right.confidence, "confidence") -
      normalizeContentPolicyProbability(left.confidence, "confidence");
    if (confidenceDelta !== 0) {
      return confidenceDelta;
    }
    const classDelta = leftClass.localeCompare(rightClass);
    if (classDelta !== 0) {
      return classDelta;
    }
    return normalizeContentPolicySourceRef(left.source_ref).localeCompare(
      normalizeContentPolicySourceRef(right.source_ref),
    );
  });
}

export function createApiAuditLogEvent(
  input: CreateApiAuditLogEventInput,
): ApiAuditLogEvent {
  const endpoint = normalizeRequiredString(input.endpoint, "endpoint");
  if (!endpoint.startsWith("/v2")) {
    throw new ApiAuditLogEventError("endpoint must stay within the /v2 API boundary");
  }

  if (!Number.isInteger(input.result_code) || input.result_code < 100 || input.result_code > 599) {
    throw new ApiAuditLogEventError("result_code must be an integer between 100 and 599");
  }

  if (input.decision !== undefined && !apiAuditDecisions.includes(input.decision)) {
    throw new ApiAuditLogEventError("decision must be either 'allow' or 'reject'");
  }

  const errorCode = normalizeOptionalString(input.error_code ?? undefined, "error_code");
  if (errorCode !== undefined && !/^ERROR_[A-Z0-9_]+$/.test(errorCode)) {
    throw new ApiAuditLogEventError("error_code must match ^ERROR_[A-Z0-9_]+$");
  }

  const timestamp = normalizeOptionalString(input.timestamp, "timestamp");
  if (timestamp !== undefined && Number.isNaN(Date.parse(timestamp))) {
    throw new ApiAuditLogEventError("timestamp must be a valid date-time string");
  }

  const event: ApiAuditLogEvent = {
    request_id: normalizeRequiredString(input.request_id, "request_id"),
    actor_id: normalizeRequiredString(input.actor_id, "actor_id"),
    workspace_id: normalizeRequiredString(input.workspace_id, "workspace_id"),
    endpoint,
    result_code: input.result_code,
  };

  if (input.decision !== undefined) {
    event.decision = input.decision;
  }

  const reason = normalizeOptionalString(input.reason, "reason");
  if (reason !== undefined) {
    event.reason = reason;
  }

  if (input.error_code === null) {
    event.error_code = null;
  } else if (errorCode !== undefined) {
    event.error_code = errorCode;
  }

  const retryAfterSeconds = validateOptionalNonNegativeInteger(
    input.retry_after_seconds,
    "retry_after_seconds",
  );
  if (retryAfterSeconds !== undefined) {
    event.retry_after_seconds = retryAfterSeconds;
  }

  const limitName = normalizeOptionalString(input.limit_name, "limit_name");
  if (limitName !== undefined) {
    event.limit_name = limitName;
  }

  const observedValue = validateOptionalNonNegativeInteger(
    input.observed_value,
    "observed_value",
  );
  if (observedValue !== undefined) {
    event.observed_value = observedValue;
  }

  const limitValue = validateOptionalNonNegativeInteger(input.limit_value, "limit_value");
  if (limitValue !== undefined) {
    event.limit_value = limitValue;
  }

  if (timestamp !== undefined) {
    event.timestamp = timestamp;
  }

  return event;
}

export function evaluateApiRequestLimits(
  input: ApiRequestLimitEvaluationInput,
): ApiRequestLimitDecision {
  const endpoint = normalizeApiRequestLimitEndpoint(input.endpoint);
  const requestId = normalizeRequiredString(input.request_id, "request_id");
  const actorId = normalizeRequiredString(input.actor_id, "actor_id");
  const workspaceId = normalizeRequiredString(input.workspace_id, "workspace_id");
  const payloadSizeBytes = normalizeApiRequestLimitInt(
    input.payload_size_bytes,
    "payload_size_bytes",
  );
  const pageCount = normalizeApiRequestLimitInt(input.page_count, "page_count");
  const elapsedSeconds = normalizeApiRequestLimitInt(input.elapsed_seconds, "elapsed_seconds");
  const policy = getApiRequestLimitPolicy(endpoint);

  if (payloadSizeBytes !== undefined && payloadSizeBytes > policy.maxPayloadSizeBytes) {
    return buildApiRequestLimitRejectDecision({
      request_id: requestId,
      actor_id: actorId,
      workspace_id: workspaceId,
      endpoint,
      policy,
      status_code: 413,
      reason: "payload_size_exceeded",
      error_code: "ERROR_PAYLOAD_TOO_LARGE",
      limit_name: "payload_size_bytes",
      observed_value: payloadSizeBytes,
      limit_value: policy.maxPayloadSizeBytes,
    });
  }

  if (pageCount !== undefined && pageCount > policy.maxPageCount) {
    return buildApiRequestLimitRejectDecision({
      request_id: requestId,
      actor_id: actorId,
      workspace_id: workspaceId,
      endpoint,
      policy,
      status_code: 422,
      reason: "page_count_exceeded",
      error_code: "ERROR_PAGE_COUNT_LIMIT_EXCEEDED",
      limit_name: "page_count",
      observed_value: pageCount,
      limit_value: policy.maxPageCount,
    });
  }

  if (elapsedSeconds !== undefined && elapsedSeconds > policy.timeoutBudgetSeconds) {
    return buildApiRequestLimitRejectDecision({
      request_id: requestId,
      actor_id: actorId,
      workspace_id: workspaceId,
      endpoint,
      policy,
      status_code: 408,
      reason: "timeout_exceeded",
      error_code: "ERROR_REQUEST_TIMEOUT",
      limit_name: "timeout_seconds",
      observed_value: elapsedSeconds,
      limit_value: policy.timeoutBudgetSeconds,
    });
  }

  return {
    action: "allow",
    endpoint,
    status_code: 202,
    policy,
    audit_event: createApiAuditLogEvent({
      request_id: requestId,
      actor_id: actorId,
      workspace_id: workspaceId,
      endpoint,
      result_code: 202,
      decision: "allow",
      reason: "within_limits",
    }),
  };
}

export function evaluateApiCapacityLimits(
  input: ApiCapacityLimitEvaluationInput,
): ApiCapacityLimitDecision {
  const endpoint = normalizeApiRequestLimitEndpoint(input.endpoint);
  const requestId = normalizeRequiredString(input.request_id, "request_id");
  const actorId = normalizeRequiredString(input.actor_id, "actor_id");
  const workspaceId = normalizeRequiredString(input.workspace_id, "workspace_id");
  const rateLimitRemaining = normalizeApiCapacityLimitInt(
    input.rate_limit_remaining,
    "rate_limit_remaining",
  );
  const quotaRemaining = normalizeApiCapacityLimitInt(input.quota_remaining, "quota_remaining");
  const retryAfterSeconds = normalizeApiCapacityLimitInt(
    input.retry_after_seconds,
    "retry_after_seconds",
  );

  if (rateLimitRemaining == 0) {
    return buildApiCapacityLimitRejectDecision({
      request_id: requestId,
      actor_id: actorId,
      workspace_id: workspaceId,
      endpoint,
      status_code: 429,
      reason: "rate_limit_exceeded",
      error_code: "ERROR_RATE_LIMIT_EXCEEDED",
      retry_after_seconds: retryAfterSeconds,
    });
  }

  if (quotaRemaining == 0) {
    return buildApiCapacityLimitRejectDecision({
      request_id: requestId,
      actor_id: actorId,
      workspace_id: workspaceId,
      endpoint,
      status_code: 429,
      reason: "quota_exceeded",
      error_code: "ERROR_QUOTA_EXCEEDED",
    });
  }

  return {
    action: "allow",
    endpoint,
    status_code: 202,
    audit_event: createApiAuditLogEvent({
      request_id: requestId,
      actor_id: actorId,
      workspace_id: workspaceId,
      endpoint,
      result_code: 202,
      decision: "allow",
      reason: "capacity_available",
    }),
  };
}

export function buildApiRequestLimitErrorResponse(
  decision: ApiRequestLimitDecision,
): ApiRequestLimitErrorResponse {
  if (decision.action !== "reject" || !decision.reason || !decision.error_code) {
    throw new ApiRequestLimitContractError("decision must be a reject result");
  }

  if (decision.reason === "payload_size_exceeded") {
    return {
      error: {
        code: "ERROR_PAYLOAD_TOO_LARGE",
        message: "Payload exceeds the configured size limit",
        details: {
          requestId: decision.audit_event.request_id,
          payloadSizeBytes: decision.audit_event.observed_value ?? 0,
          maxPayloadSizeBytes: decision.audit_event.limit_value ?? 0,
        },
      },
    };
  }

  if (decision.reason === "page_count_exceeded") {
    return {
      error: {
        code: "ERROR_PAGE_COUNT_LIMIT_EXCEEDED",
        message: "Document page count exceeds the configured page limit",
        details: {
          requestId: decision.audit_event.request_id,
          pageCount: decision.audit_event.observed_value ?? 0,
          maxPageCount: decision.audit_event.limit_value ?? 0,
        },
      },
    };
  }

  return {
    error: {
      code: "ERROR_REQUEST_TIMEOUT",
      message: "Request exceeded the configured timeout budget",
      details: {
        requestId: decision.audit_event.request_id,
        elapsedSeconds: decision.audit_event.observed_value ?? 0,
        timeoutBudgetSeconds: decision.audit_event.limit_value ?? 0,
      },
    },
  };
}

export function buildApiCapacityLimitErrorResponse(
  decision: ApiCapacityLimitDecision,
): ApiCapacityLimitErrorResponse {
  if (decision.action !== "reject" || !decision.reason || !decision.error_code) {
    throw new ApiRequestLimitContractError("decision must be a reject result");
  }

  if (decision.reason === "rate_limit_exceeded") {
    return {
      error: {
        code: "ERROR_RATE_LIMIT_EXCEEDED",
        message: "Rate limit exceeded for this endpoint",
        details: {
          requestId: decision.audit_event.request_id,
          ...(decision.audit_event.retry_after_seconds === undefined
            ? {}
            : { retryAfterSeconds: decision.audit_event.retry_after_seconds }),
        },
      },
    };
  }

  return {
    error: {
      code: "ERROR_QUOTA_EXCEEDED",
      message: "Workspace quota exceeded for this endpoint",
      details: {
        requestId: decision.audit_event.request_id,
      },
    },
  };
}

export function evaluateContentPolicy(input: {
  signals: readonly ContentPolicySignal[];
  policy_version?: string;
}): ContentPolicyDecision {
  const policyVersion = normalizeContentPolicyRequiredString(
    input.policy_version ?? CONTENT_POLICY_VERSION,
    "policy_version",
  );

  for (const signal of sortContentPolicySignals(input.signals)) {
    const detectedClass = normalizeDetectedClass(signal.detected_class);
    const confidence = normalizeContentPolicyProbability(signal.confidence, "confidence");
    normalizeContentPolicySourceRef(signal.source_ref);

    if (PROHIBITED_CONTENT_CLASSES.includes(detectedClass as (typeof PROHIBITED_CONTENT_CLASSES)[number])) {
      return {
        action: "reject",
        status_code: 403,
        reason: "content_policy_violation",
        error_code: CONTENT_POLICY_ERROR_CODE,
        violating_class: detectedClass,
        confidence,
        policy_version: policyVersion,
      };
    }
  }

  return {
    action: "allow",
    status_code: 202,
    reason: "content_policy_clear",
    policy_version: policyVersion,
  };
}

export function assertPublicContentPolicyErrorSafe(payload: Record<string, unknown>): void {
  const walk = (value: unknown, path: string) => {
    if (Array.isArray(value)) {
      value.forEach((item, index) => walk(item, `${path}[${index}]`));
      return;
    }
    if (value == null || typeof value === "string" || typeof value === "number" || typeof value === "boolean") {
      return;
    }
    if (typeof value !== "object") {
      throw new ContentPolicyContractError(
        `${path} contains unsupported value type ${typeof value}`,
      );
    }

    for (const [key, nested] of Object.entries(value)) {
      const normalizedKey = key.replaceAll("_", "").replaceAll("-", "").toLowerCase();
      if (
        BLOCKED_PUBLIC_CONTENT_POLICY_KEY_FRAGMENTS.some((fragment) =>
          normalizedKey.includes(fragment),
        )
      ) {
        throw new ContentPolicyContractError(
          `${path}.${key} is internal-only and must not be public`,
        );
      }
      walk(nested, `${path}.${key}`);
    }
  };

  if (payload == null || typeof payload !== "object" || Array.isArray(payload)) {
    throw new ContentPolicyContractError("payload must be an object");
  }
  walk(payload, "payload");
}

export function buildContentPolicyErrorResponse(input: {
  decision: ContentPolicyDecision;
  request_id: string;
}): ContentPolicyErrorResponse {
  const requestId = normalizeContentPolicyRequiredString(input.request_id, "request_id");
  if (
    input.decision.action !== "reject" ||
    input.decision.error_code !== CONTENT_POLICY_ERROR_CODE ||
    input.decision.violating_class == null ||
    input.decision.confidence == null
  ) {
    throw new ContentPolicyContractError("decision must be a reject result");
  }

  const envelope: ContentPolicyErrorResponse = {
    error: {
      code: CONTENT_POLICY_ERROR_CODE,
      message: CONTENT_POLICY_ERROR_MESSAGE,
      details: {
        requestId,
        detectedClass: input.decision.violating_class,
        confidence: input.decision.confidence,
      },
    },
  };
  assertPublicContentPolicyErrorSafe(envelope as unknown as Record<string, unknown>);
  return envelope;
}

export function evaluateWebhookRequest(options: {
  nowUtcMs: number;
  signature: string | null | undefined;
  timestamp: string | null | undefined;
  nonce: string | null | undefined;
  seenNonces: Set<string>;
}): WebhookVerificationDecision {
  if (!Number.isFinite(options.nowUtcMs)) {
    throw new WebhookSecurityContractError("nowUtcMs must be a finite epoch-millisecond number");
  }

  if (options.signature == null) {
    return {
      action: "reject",
      error_code: "ERROR_CALLBACK_UNAUTHORIZED",
      reason: "missing_signature",
    };
  }

  if (options.timestamp == null) {
    return {
      action: "reject",
      error_code: "ERROR_CALLBACK_UNAUTHORIZED",
      reason: "missing_timestamp",
    };
  }

  if (options.nonce == null) {
    return {
      action: "reject",
      error_code: "ERROR_CALLBACK_UNAUTHORIZED",
      reason: "missing_nonce",
    };
  }

  normalizeWebhookRequiredString(options.signature, "signature");
  const timestampMs = parseWebhookTimestamp(options.timestamp);
  const normalizedNonce = normalizeWebhookRequiredString(options.nonce, "nonce");

  const oldestAllowed = options.nowUtcMs - WEBHOOK_REPLAY_WINDOW_SECONDS * 1000;
  const newestAllowed = options.nowUtcMs + WEBHOOK_SKEW_TOLERANCE_SECONDS * 1000;

  if (timestampMs < oldestAllowed) {
    return {
      action: "reject",
      error_code: "ERROR_CALLBACK_REPLAY_REJECTED",
      reason: "timestamp_too_old",
    };
  }

  if (timestampMs > newestAllowed) {
    return {
      action: "reject",
      error_code: "ERROR_CALLBACK_REPLAY_REJECTED",
      reason: "timestamp_too_new",
    };
  }

  if (options.seenNonces.has(normalizedNonce)) {
    return {
      action: "reject",
      error_code: "ERROR_CALLBACK_REPLAY_REJECTED",
      reason: "nonce_replayed",
    };
  }

  options.seenNonces.add(normalizedNonce);
  return { action: "accept" };
}

export function buildWebhookDelivery(input: {
  delivery_id: string;
  event_type: string;
  job_id: string;
  render_status: string;
  max_attempts?: number;
}): WebhookDeliveryRecord {
  const eventType = normalizeWebhookEventType(input.event_type);
  const renderStatus = normalizeTerminalRenderStatus(input.render_status);
  assertWebhookEventMatchesRenderStatus(eventType, renderStatus);

  return {
    delivery_id: normalizeWebhookRequiredString(input.delivery_id, "delivery_id"),
    event_type: eventType,
    job_id: normalizeWebhookRequiredString(input.job_id, "job_id"),
    render_status: renderStatus,
    status: "PENDING",
    attempt_count: 0,
    max_attempts: normalizeWebhookPositiveInt(
      input.max_attempts ?? WEBHOOK_DEFAULT_MAX_ATTEMPTS,
      "max_attempts",
    ),
    next_retry_at: null,
    dead_lettered_at: null,
  };
}

export function computeWebhookBackoffWindowMs(attemptNo: number): {
  min: number;
  nominal: number;
  max: number;
} {
  const normalizedAttemptNo = normalizeWebhookPositiveInt(attemptNo, "attempt_no");
  const nominal = WEBHOOK_RETRY_BASE_MS * (2 ** (normalizedAttemptNo - 1));
  const jitterDelta = Math.trunc(nominal * WEBHOOK_RETRY_JITTER_RATIO);
  return {
    min: nominal - jitterDelta,
    nominal,
    max: nominal + jitterDelta,
  };
}

export function applyWebhookDeliveryAttempt(input: {
  delivery: WebhookDeliveryRecord;
  attempted_at: string;
  response_status?: number | null;
  transport_error?: string | null;
}): WebhookDeliveryAttemptDecision {
  const attemptCount = normalizeApiRequestLimitInt(input.delivery.attempt_count, "attempt_count");
  if (attemptCount == null) {
    throw new WebhookDeliveryContractError("attempt_count must be >= 0");
  }

  const delivery: WebhookDeliveryRecord = {
    delivery_id: normalizeWebhookRequiredString(input.delivery.delivery_id, "delivery_id"),
    event_type: normalizeWebhookEventType(input.delivery.event_type),
    job_id: normalizeWebhookRequiredString(input.delivery.job_id, "job_id"),
    render_status: normalizeTerminalRenderStatus(input.delivery.render_status),
    status: normalizeWebhookDeliveryStatus(input.delivery.status),
    attempt_count: attemptCount,
    max_attempts: normalizeWebhookPositiveInt(input.delivery.max_attempts, "max_attempts"),
    next_retry_at: normalizeIsoTimestamp(input.delivery.next_retry_at, "next_retry_at") ?? null,
    dead_lettered_at:
      normalizeIsoTimestamp(input.delivery.dead_lettered_at, "dead_lettered_at") ?? null,
  };
  if (delivery.status === "DELIVERED" || delivery.status === "DEAD_LETTER") {
    throw new WebhookDeliveryContractError(
      `Cannot apply more attempts to terminal delivery status ${delivery.status}`,
    );
  }
  assertWebhookEventMatchesRenderStatus(delivery.event_type, delivery.render_status);

  const attemptedAt = normalizeIsoTimestamp(input.attempted_at, "attempted_at");
  const attemptedAtDate = new Date(attemptedAt);
  const attemptNo = delivery.attempt_count + 1;
  const outcome = classifyWebhookDeliveryAttempt({
    response_status: input.response_status,
    transport_error: input.transport_error,
  });
  const responseStatus = normalizeWebhookResponseStatus(input.response_status) ?? null;

  if (outcome.outcome === "success") {
    return {
      attempt_no: attemptNo,
      response_status: responseStatus,
      decision: "DELIVERED",
      error_code: null,
      backoff_ms: null,
      backoff_window_ms: null,
      next_retry_at: null,
      delivery: {
        ...delivery,
        status: "DELIVERED",
        attempt_count: attemptNo,
        next_retry_at: null,
        dead_lettered_at: null,
      },
    };
  }

  if (outcome.outcome === "terminal" || attemptNo >= delivery.max_attempts) {
    return {
      attempt_no: attemptNo,
      response_status: responseStatus,
      decision: "DEAD_LETTER",
      error_code: outcome.error_code ?? null,
      backoff_ms: null,
      backoff_window_ms: null,
      next_retry_at: null,
      delivery: {
        ...delivery,
        status: "DEAD_LETTER",
        attempt_count: attemptNo,
        next_retry_at: null,
        dead_lettered_at: attemptedAtDate.toISOString(),
      },
    };
  }

  const backoffWindow = computeWebhookBackoffWindowMs(attemptNo);
  const nextRetryAt = new Date(attemptedAtDate.getTime() + backoffWindow.nominal).toISOString();
  return {
    attempt_no: attemptNo,
    response_status: responseStatus,
    decision: "RETRY",
    error_code: outcome.error_code ?? null,
    backoff_ms: backoffWindow.nominal,
    backoff_window_ms: backoffWindow,
    next_retry_at: nextRetryAt,
    delivery: {
      ...delivery,
      status: "PENDING",
      attempt_count: attemptNo,
      next_retry_at: nextRetryAt,
      dead_lettered_at: null,
    },
  };
}

function assertValidSnapshotStatus(status: string): asserts status is SnapshotStatus {
  if (snapshotStatuses.includes(status as SnapshotStatus)) {
    return;
  }

  throw new SnapshotLifecycleError(
    `Unknown snapshot status '${status}'. Allowed: ${snapshotStatuses.join(", ")}`,
  );
}

export function deriveIsReadOnly(status: SnapshotStatus): boolean {
  return READ_ONLY_BY_STATUS[status];
}

export function validateReadOnlySync(status: SnapshotStatus, isReadOnly: boolean): void {
  const expected = deriveIsReadOnly(status);
  if (isReadOnly !== expected) {
    throw new SnapshotLifecycleError(
      `is_read_only out of sync for status '${status}': expected ${expected}, got ${isReadOnly}`,
    );
  }
}

export function assertTransitionAllowed(
  fromStatus: SnapshotStatus,
  toStatus: SnapshotStatus,
): void {
  if (fromStatus === toStatus) {
    return;
  }

  const allowedTargets = ALLOWED_FORWARD_TRANSITIONS[fromStatus];
  if (!allowedTargets.includes(toStatus)) {
    throw new SnapshotLifecycleError(
      `Invalid snapshot lifecycle transition '${fromStatus}' -> '${toStatus}'. Allowed next: ${
        JSON.stringify(allowedTargets)
      }`,
    );
  }
}

export function assertArchivedImmutable(
  status: SnapshotStatus,
  operation = "update",
): void {
  if (status === "ARCHIVED") {
    throw new SnapshotLifecycleError(
      `ARCHIVED snapshot is immutable: operation '${operation}' is not allowed`,
    );
  }
}

export function applyStatusTransition(
  fromStatus: SnapshotStatus,
  toStatus: SnapshotStatus,
): { status: SnapshotStatus; isReadOnly: boolean } {
  assertTransitionAllowed(fromStatus, toStatus);
  return {
    status: toStatus,
    isReadOnly: deriveIsReadOnly(toStatus),
  };
}

export function assertLayoutPatchAllowed(
  currentStatus: SnapshotStatus,
  options: { baseSnapshotMatchesCurrent: boolean },
): void {
  if (currentStatus !== "DRAFT") {
    throw new SnapshotLifecycleError(
      `Layout patch rejected: snapshot is not writable (status='${currentStatus}')`,
    );
  }

  if (!options.baseSnapshotMatchesCurrent) {
    throw new SnapshotLifecycleError(
      "Layout patch rejected: base snapshot conflict (ERROR_SNAPSHOT_CONFLICT semantics)",
    );
  }
}

export function evaluateLayoutPatch(options: {
  currentStatus: SnapshotStatus;
  currentSnapshotId: string;
  providedBaseSnapshotId: string | null | undefined;
}): LayoutPatchDecision {
  const expectedSnapshotId = options.currentSnapshotId.trim();
  if (!expectedSnapshotId) {
    throw new SnapshotLifecycleError("currentSnapshotId must be non-empty");
  }

  if (options.currentStatus !== "DRAFT") {
    throw new SnapshotLifecycleError(
      `Layout patch rejected: snapshot is not writable (status='${options.currentStatus}')`,
    );
  }

  const providedBaseSnapshotId =
    typeof options.providedBaseSnapshotId === "string"
      ? options.providedBaseSnapshotId.trim()
      : null;

  if (providedBaseSnapshotId !== expectedSnapshotId) {
    return {
      action: "reject",
      baseSnapshotIdForNewDraft: null,
      conflict: {
        expectedSnapshotId,
        providedBaseSnapshotId,
        latestSnapshotId: expectedSnapshotId,
      },
    };
  }

  return {
    action: "create",
    baseSnapshotIdForNewDraft: expectedSnapshotId,
    conflict: null,
  };
}

export function integrateRenderStart(currentStatus: SnapshotStatus): {
  status: SnapshotStatus;
  isReadOnly: boolean;
} {
  return applyStatusTransition(currentStatus, "LOCKED");
}

export function integrateRenderSuccess(currentStatus: SnapshotStatus): {
  status: SnapshotStatus;
  isReadOnly: boolean;
} {
  return applyStatusTransition(currentStatus, "ARCHIVED");
}

export function parseSnapshotStatus(status: string): SnapshotStatus {
  assertValidSnapshotStatus(status);
  return status;
}

