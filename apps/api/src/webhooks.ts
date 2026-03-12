import {
  applyWebhookDeliveryAttempt,
  buildWebhookDelivery,
  type WebhookDeliveryAttemptDecision,
  type WebhookDeliveryRecord,
} from "../../../packages/contracts/src/index.ts";

export interface WebhookDeliveryRepository {
  getByDeliveryId(deliveryId: string): WebhookDeliveryRecord | undefined;
  save(delivery: WebhookDeliveryRecord): WebhookDeliveryRecord;
}

export interface WebhookCompletedPayload {
  jobId: string;
  snapshotId: string;
  status: "COMPLETED";
  resultUrl: string;
  warnings?: Array<Record<string, unknown>>;
}

export interface WebhookFailedPayload {
  jobId: string;
  snapshotId: string;
  status: "FAILED";
  warnings?: Array<Record<string, unknown>>;
  error: Record<string, unknown>;
}

export interface WebhookCompletedCallbackRequest {
  eventType: "RENDER.COMPLETED";
  deliveryId: string;
  attemptNo: number;
  payload: WebhookCompletedPayload;
}

export interface WebhookFailedCallbackRequest {
  eventType: "RENDER.FAILED";
  deliveryId: string;
  attemptNo: number;
  payload: WebhookFailedPayload;
}

export type WebhookCallbackRequest =
  | WebhookCompletedCallbackRequest
  | WebhookFailedCallbackRequest;

export interface WebhookDeliveryGateway {
  scheduleDelivery(input: {
    delivery_id: string;
    event_type: string;
    job_id: string;
    render_status: string;
    max_attempts?: number;
  }): WebhookDeliveryRecord;
  buildCallbackRequest(input: {
    delivery_id: string;
    snapshot_id: string;
    result_url?: string | null;
    warnings?: Array<Record<string, unknown>> | null;
    error?: Record<string, unknown> | null;
  }): WebhookCallbackRequest;
  recordAttempt(input: {
    delivery_id: string;
    attempted_at: string;
    response_status?: number | null;
    transport_error?: string | null;
  }): WebhookDeliveryAttemptDecision;
}

export class WebhookDeliveryGatewayError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "WebhookDeliveryGatewayError";
  }
}

function requireNonEmpty(value: string, fieldName: string): string {
  if (typeof value !== "string") {
    throw new WebhookDeliveryGatewayError(`${fieldName} must be a string`);
  }
  const normalized = value.trim();
  if (!normalized) {
    throw new WebhookDeliveryGatewayError(`${fieldName} must be non-empty`);
  }
  return normalized;
}

function requirePositiveInt(value: number, fieldName: string): number {
  if (!Number.isInteger(value) || value <= 0) {
    throw new WebhookDeliveryGatewayError(`${fieldName} must be a positive integer`);
  }
  return value;
}

function normalizeOptionalWarnings(
  value: Array<Record<string, unknown>> | null | undefined,
): Array<Record<string, unknown>> | undefined {
  if (value == null) {
    return undefined;
  }
  if (!Array.isArray(value)) {
    throw new WebhookDeliveryGatewayError("warnings must be a list");
  }
  return value.map((item, index) => {
    if (typeof item !== "object" || item == null || Array.isArray(item)) {
      throw new WebhookDeliveryGatewayError(`warnings[${index}] must be an object`);
    }
    return { ...item };
  });
}

function normalizeRequiredRecord(
  value: Record<string, unknown> | null | undefined,
  fieldName: string,
): Record<string, unknown> {
  if (typeof value !== "object" || value == null || Array.isArray(value)) {
    throw new WebhookDeliveryGatewayError(`${fieldName} must be an object`);
  }
  return { ...value };
}

export function createInMemoryWebhookDeliveryRepository(
  seed: WebhookDeliveryRecord[] = [],
): WebhookDeliveryRepository {
  const deliveries = new Map<string, WebhookDeliveryRecord>();

  for (const item of seed) {
    deliveries.set(requireNonEmpty(item.delivery_id, "delivery_id"), { ...item });
  }

  return {
    getByDeliveryId(deliveryId) {
      return deliveries.get(requireNonEmpty(deliveryId, "delivery_id"));
    },
    save(delivery) {
      const normalized = { ...delivery };
      deliveries.set(requireNonEmpty(normalized.delivery_id, "delivery_id"), normalized);
      return normalized;
    },
  };
}

export function createWebhookDeliveryGateway(deps: {
  repository: WebhookDeliveryRepository;
}): WebhookDeliveryGateway {
  return {
    scheduleDelivery(input) {
      const delivery = buildWebhookDelivery(input);
      return deps.repository.save(delivery);
    },
    buildCallbackRequest(input) {
      const deliveryId = requireNonEmpty(input.delivery_id, "delivery_id");
      const delivery = deps.repository.getByDeliveryId(deliveryId);
      if (!delivery) {
        throw new WebhookDeliveryGatewayError(`Unknown delivery_id '${deliveryId}'`);
      }
      if (delivery.status === "DELIVERED" || delivery.status === "DEAD_LETTER") {
        throw new WebhookDeliveryGatewayError(
          `Cannot build callback for terminal delivery status ${delivery.status}`,
        );
      }

      const warnings = normalizeOptionalWarnings(input.warnings);
      const basePayload = {
        jobId: requireNonEmpty(delivery.job_id, "job_id"),
        snapshotId: requireNonEmpty(input.snapshot_id, "snapshot_id"),
        ...(warnings === undefined ? {} : { warnings }),
      };
      const attemptNo = requirePositiveInt(delivery.attempt_count + 1, "attempt_no");

      if (delivery.event_type === "RENDER.COMPLETED") {
        return {
          eventType: "RENDER.COMPLETED",
          deliveryId,
          attemptNo,
          payload: {
            ...basePayload,
            status: "COMPLETED",
            resultUrl: requireNonEmpty(input.result_url ?? "", "result_url"),
          },
        };
      }

      return {
        eventType: "RENDER.FAILED",
        deliveryId,
        attemptNo,
        payload: {
          ...basePayload,
          status: "FAILED",
          error: normalizeRequiredRecord(input.error, "error"),
        },
      };
    },
    recordAttempt(input) {
      const deliveryId = requireNonEmpty(input.delivery_id, "delivery_id");
      const existing = deps.repository.getByDeliveryId(deliveryId);
      if (!existing) {
        throw new WebhookDeliveryGatewayError(`Unknown delivery_id '${deliveryId}'`);
      }

      const decision = applyWebhookDeliveryAttempt({
        delivery: existing,
        attempted_at: requireNonEmpty(input.attempted_at, "attempted_at"),
        response_status: input.response_status,
        transport_error: input.transport_error ?? null,
      });
      deps.repository.save(decision.delivery);
      return decision;
    },
  };
}
