import json
import pathlib
import subprocess
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
API_MAIN_PATH = ROOT / "apps" / "api" / "src" / "main.ts"


def run_node(script: str) -> dict[str, object]:
    completed = subprocess.run(
        [
            "node",
            "--experimental-strip-types",
            "--input-type=module",
            "-e",
            script,
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(completed.stdout)


class WebhookCallbackRuntimeContractTests(unittest.TestCase):
    def test_gateway_builds_completed_callback_and_increments_attempt_number(self):
        payload = run_node(
            """
import { createWebhookDeliveryGateway, createInMemoryWebhookDeliveryRepository } from "./apps/api/src/webhooks.ts";

const gateway = createWebhookDeliveryGateway({
  repository: createInMemoryWebhookDeliveryRepository(),
});

gateway.scheduleDelivery({
  delivery_id: "delivery-completed",
  event_type: "RENDER.COMPLETED",
  job_id: " job-1 ",
  render_status: "COMPLETED",
});

const firstRequest = gateway.buildCallbackRequest({
  delivery_id: "delivery-completed",
  snapshot_id: " snapshot-1 ",
  result_url: " https://cdn.example.com/render-1.png ",
  warnings: [{ code: "WARN_PARTIAL_FONT", message: "fallback" }],
});

const retryDecision = gateway.recordAttempt({
  delivery_id: "delivery-completed",
  attempted_at: "2026-03-12T09:00:00.000Z",
  response_status: 503,
});

const secondRequest = gateway.buildCallbackRequest({
  delivery_id: "delivery-completed",
  snapshot_id: "snapshot-1",
  result_url: "https://cdn.example.com/render-1.png",
});

console.log(JSON.stringify({ firstRequest, retryDecision, secondRequest }));
""".strip()
        )

        first_request = payload["firstRequest"]
        retry_decision = payload["retryDecision"]
        second_request = payload["secondRequest"]

        self.assertEqual(first_request["eventType"], "RENDER.COMPLETED")
        self.assertEqual(first_request["deliveryId"], "delivery-completed")
        self.assertEqual(first_request["attemptNo"], 1)
        self.assertEqual(first_request["payload"]["jobId"], "job-1")
        self.assertEqual(first_request["payload"]["snapshotId"], "snapshot-1")
        self.assertEqual(first_request["payload"]["status"], "COMPLETED")
        self.assertEqual(first_request["payload"]["resultUrl"], "https://cdn.example.com/render-1.png")
        self.assertEqual(first_request["payload"]["warnings"][0]["code"], "WARN_PARTIAL_FONT")

        self.assertEqual(retry_decision["decision"], "RETRY")
        self.assertEqual(retry_decision["delivery"]["attempt_count"], 1)
        self.assertEqual(second_request["attemptNo"], 2)

    def test_gateway_builds_failed_callback_and_rejects_missing_error_payload(self):
        payload = run_node(
            """
import { createWebhookDeliveryGateway, createInMemoryWebhookDeliveryRepository } from "./apps/api/src/webhooks.ts";

const gateway = createWebhookDeliveryGateway({
  repository: createInMemoryWebhookDeliveryRepository(),
});

gateway.scheduleDelivery({
  delivery_id: "delivery-failed",
  event_type: "RENDER.FAILED",
  job_id: "job-2",
  render_status: "FAILED",
});

const failedRequest = gateway.buildCallbackRequest({
  delivery_id: "delivery-failed",
  snapshot_id: "snapshot-2",
  error: {
    code: "ERROR_RENDER_FAILED",
    message: "render pipeline exhausted",
  },
});

let missingErrorMessage = null;
try {
  gateway.buildCallbackRequest({
    delivery_id: "delivery-failed",
    snapshot_id: "snapshot-2",
  });
} catch (error) {
  missingErrorMessage = error instanceof Error ? error.message : String(error);
}

console.log(JSON.stringify({ failedRequest, missingErrorMessage }));
""".strip()
        )

        failed_request = payload["failedRequest"]

        self.assertEqual(failed_request["eventType"], "RENDER.FAILED")
        self.assertEqual(failed_request["attemptNo"], 1)
        self.assertEqual(failed_request["payload"]["status"], "FAILED")
        self.assertEqual(failed_request["payload"]["error"]["code"], "ERROR_RENDER_FAILED")
        self.assertIn("error must be an object", payload["missingErrorMessage"])

    def test_api_bootstrap_exposes_runtime_callback_builder(self):
        api_text = API_MAIN_PATH.read_text(encoding="utf-8")

        self.assertIn("type WebhookCallbackRequest", api_text)
        self.assertIn("webhookDeliveries: createWebhookDeliveryGateway", api_text)


if __name__ == "__main__":
    unittest.main()

