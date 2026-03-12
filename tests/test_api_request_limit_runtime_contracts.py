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


class ApiRequestLimitRuntimeContractTests(unittest.TestCase):
    def test_request_limit_policies_cover_parse_and_render(self):
        payload = run_node(
            """
import { listApiRequestLimitPolicies } from "./packages/contracts/src/index.ts";

console.log(JSON.stringify({ policies: listApiRequestLimitPolicies() }));
""".strip()
        )

        policies = {item["endpoint"]: item for item in payload["policies"]}
        self.assertEqual(
            policies["/v2/documents/parse"],
            {
                "endpoint": "/v2/documents/parse",
                "maxPayloadSizeBytes": 10485760,
                "maxPageCount": 10,
                "timeoutBudgetSeconds": 15,
            },
        )
        self.assertEqual(
            policies["/v2/render"],
            {
                "endpoint": "/v2/render",
                "maxPayloadSizeBytes": 8388608,
                "maxPageCount": 20,
                "timeoutBudgetSeconds": 30,
            },
        )

    def test_capacity_limit_evaluator_rejects_with_canonical_contract_details(self):
        payload = run_node(
            """
import {
  buildApiCapacityLimitErrorResponse,
  evaluateApiCapacityLimits,
} from "./packages/contracts/src/index.ts";

const rateLimit = evaluateApiCapacityLimits({
  request_id: "req-rate",
  actor_id: "actor-rate",
  workspace_id: "ws-rate",
  endpoint: "/v2/documents/parse",
  rate_limit_remaining: 0,
  retry_after_seconds: 12,
});

const quotaLimit = evaluateApiCapacityLimits({
  request_id: "req-quota",
  actor_id: "actor-quota",
  workspace_id: "ws-quota",
  endpoint: "/v2/render",
  quota_remaining: 0,
});

console.log(JSON.stringify({
  rateLimit,
  rateEnvelope: buildApiCapacityLimitErrorResponse(rateLimit),
  quotaLimit,
  quotaEnvelope: buildApiCapacityLimitErrorResponse(quotaLimit),
}));
""".strip()
        )

        self.assertEqual(payload["rateLimit"]["status_code"], 429)
        self.assertEqual(payload["rateLimit"]["error_code"], "ERROR_RATE_LIMIT_EXCEEDED")
        self.assertEqual(payload["rateLimit"]["audit_event"]["retry_after_seconds"], 12)
        self.assertEqual(
            payload["rateEnvelope"]["error"]["details"],
            {
                "requestId": "req-rate",
                "retryAfterSeconds": 12,
            },
        )

        self.assertEqual(payload["quotaLimit"]["status_code"], 429)
        self.assertEqual(payload["quotaLimit"]["error_code"], "ERROR_QUOTA_EXCEEDED")
        self.assertEqual(
            payload["quotaEnvelope"]["error"],
            {
                "code": "ERROR_QUOTA_EXCEEDED",
                "message": "Workspace quota exceeded for this endpoint",
                "details": {"requestId": "req-quota"},
            },
        )

    def test_request_limit_evaluator_rejects_with_canonical_contract_details(self):
        payload = run_node(
            """
import {
  buildApiRequestLimitErrorResponse,
  evaluateApiRequestLimits,
} from "./packages/contracts/src/index.ts";

const payloadLimit = evaluateApiRequestLimits({
  request_id: "req-payload",
  actor_id: "actor-1",
  workspace_id: "ws-1",
  endpoint: "/v2/documents/parse",
  payload_size_bytes: 10485761,
});

const pageLimit = evaluateApiRequestLimits({
  request_id: "req-pages",
  actor_id: "actor-2",
  workspace_id: "ws-2",
  endpoint: "/v2/render",
  page_count: 21,
});

const timeoutLimit = evaluateApiRequestLimits({
  request_id: "req-timeout",
  actor_id: "actor-3",
  workspace_id: "ws-3",
  endpoint: "/v2/render",
  elapsed_seconds: 31,
});

console.log(JSON.stringify({
  payloadLimit,
  payloadEnvelope: buildApiRequestLimitErrorResponse(payloadLimit),
  pageLimit,
  pageEnvelope: buildApiRequestLimitErrorResponse(pageLimit),
  timeoutLimit,
  timeoutEnvelope: buildApiRequestLimitErrorResponse(timeoutLimit),
}));
""".strip()
        )

        self.assertEqual(payload["payloadLimit"]["status_code"], 413)
        self.assertEqual(payload["payloadLimit"]["error_code"], "ERROR_PAYLOAD_TOO_LARGE")
        self.assertEqual(payload["payloadLimit"]["audit_event"]["limit_name"], "payload_size_bytes")
        self.assertEqual(
            payload["payloadEnvelope"]["error"]["details"],
            {
                "requestId": "req-payload",
                "payloadSizeBytes": 10485761,
                "maxPayloadSizeBytes": 10485760,
            },
        )

        self.assertEqual(payload["pageLimit"]["status_code"], 422)
        self.assertEqual(
            payload["pageEnvelope"]["error"]["details"],
            {
                "requestId": "req-pages",
                "pageCount": 21,
                "maxPageCount": 20,
            },
        )

        self.assertEqual(payload["timeoutLimit"]["status_code"], 408)
        self.assertEqual(payload["timeoutLimit"]["error_code"], "ERROR_REQUEST_TIMEOUT")
        self.assertEqual(
            payload["timeoutEnvelope"]["error"]["details"],
            {
                "requestId": "req-timeout",
                "elapsedSeconds": 31,
                "timeoutBudgetSeconds": 30,
            },
        )

    def test_api_bootstrap_exposes_request_limit_verifier(self):
        api_text = API_MAIN_PATH.read_text(encoding="utf-8")

        self.assertIn("export interface ApiRequestLimitVerifier", api_text)
        self.assertIn("export function createApiRequestLimitVerifier()", api_text)
        self.assertIn("return evaluateApiRequestLimits(input);", api_text)
        self.assertIn("requestLimits: createApiRequestLimitVerifier()", api_text)


if __name__ == "__main__":
    unittest.main()
