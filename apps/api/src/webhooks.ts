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

export interface WebhookDeliveryGateway {
  scheduleDelivery(input: {
    delivery_id: string;
    event_type: string;
    job_id: string;
    render_status: string;
    max_attempts?: number;
  }): WebhookDeliveryRecord;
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
