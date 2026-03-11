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


class ApiAuditRuntimeContractTests(unittest.TestCase):
    def test_contract_builder_normalizes_release_critical_events(self):
        payload = run_node(
            """
import { createApiAuditLogEvent } from "./packages/contracts/src/index.ts";

const allow = createApiAuditLogEvent({
  request_id: " req-allow ",
  actor_id: " actor-1 ",
  workspace_id: " ws-1 ",
  endpoint: " /v2/documents/parse ",
  result_code: 202,
  decision: "allow",
  reason: " guard_pass ",
  timestamp: "2026-03-11T10:00:00.000Z",
});

const reject = createApiAuditLogEvent({
  request_id: "req-reject",
  actor_id: "actor-2",
  workspace_id: "ws-2",
  endpoint: "/v2/render",
  result_code: 429,
  decision: "reject",
  reason: "quota_exceeded",
  error_code: "ERROR_QUOTA_EXCEEDED",
  retry_after_seconds: 30,
  limit_name: "requests_per_minute",
  observed_value: 61,
  limit_value: 60,
});

console.log(JSON.stringify({ allow, reject }));
""".strip()
        )

        allow = payload["allow"]
        reject = payload["reject"]

        self.assertEqual(allow["request_id"], "req-allow")
        self.assertEqual(allow["actor_id"], "actor-1")
        self.assertEqual(allow["workspace_id"], "ws-1")
        self.assertEqual(allow["endpoint"], "/v2/documents/parse")
        self.assertEqual(allow["result_code"], 202)
        self.assertEqual(allow["decision"], "allow")
        self.assertEqual(allow["reason"], "guard_pass")

        self.assertEqual(reject["endpoint"], "/v2/render")
        self.assertEqual(reject["result_code"], 429)
        self.assertEqual(reject["error_code"], "ERROR_QUOTA_EXCEEDED")
        self.assertEqual(reject["retry_after_seconds"], 30)
        self.assertEqual(reject["limit_name"], "requests_per_minute")
        self.assertEqual(reject["observed_value"], 61)
        self.assertEqual(reject["limit_value"], 60)

    def test_contract_builder_rejects_non_v2_endpoint(self):
        payload = run_node(
            """
import { createApiAuditLogEvent } from "./packages/contracts/src/index.ts";

try {
  createApiAuditLogEvent({
    request_id: "req-invalid",
    actor_id: "actor-invalid",
    workspace_id: "ws-invalid",
    endpoint: "/internal/health",
    result_code: 200,
  });
  console.log(JSON.stringify({ ok: true }));
} catch (error) {
  console.log(JSON.stringify({ ok: false, message: error instanceof Error ? error.message : String(error) }));
}
""".strip()
        )

        self.assertFalse(payload["ok"])
        self.assertIn("/v2 API boundary", payload["message"])

    def test_api_bootstrap_exposes_audit_emitter_seam(self):
        api_text = API_MAIN_PATH.read_text(encoding="utf-8")

        self.assertIn("createApiAuditLogEvent", api_text)
        self.assertIn("export function createApiAuditEmitter()", api_text)
        self.assertIn("emit(input)", api_text)
        self.assertIn("audit: createApiAuditEmitter()", api_text)


if __name__ == "__main__":
    unittest.main()
