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


class RenderSubmitRuntimeContractTests(unittest.TestCase):
    def test_gateway_enforces_create_reuse_conflict_and_active_job_guard(self):
        payload = run_node(
            """
import {
  createInMemoryRenderAuditSink,
  createInMemoryRenderJobRepository,
  createRenderSubmitGateway,
} from "./apps/api/src/render.ts";

const repository = createInMemoryRenderJobRepository();
const audit = createInMemoryRenderAuditSink();
const gateway = createRenderSubmitGateway({ repository, audit });

const created = gateway.submit({
  workspace_id: "ws-1",
  document_id: "doc-1",
  actor_id: "actor-1",
  authenticated: true,
  request_id: "req-1",
  idempotency_key_hash: "idem-1",
  request_hash: "hash-1",
});

const reused = gateway.submit({
  workspace_id: "ws-1",
  document_id: "doc-1",
  actor_id: "actor-1",
  authenticated: true,
  request_id: "req-2",
  idempotency_key_hash: "idem-1",
  request_hash: "hash-1",
});

const conflict = gateway.submit({
  workspace_id: "ws-1",
  document_id: "doc-1",
  actor_id: "actor-1",
  authenticated: true,
  request_id: "req-3",
  idempotency_key_hash: "idem-1",
  request_hash: "hash-2",
});

const activeGuard = gateway.submit({
  workspace_id: "ws-2",
  document_id: "doc-1",
  actor_id: "actor-2",
  authenticated: true,
  request_id: "req-4",
  idempotency_key_hash: "idem-2",
  request_hash: "hash-3",
});

console.log(JSON.stringify({ created, reused, conflict, activeGuard, audits: audit.events }));
""".strip()
        )

        self.assertEqual(payload["created"]["action"], "create")
        self.assertEqual(payload["created"]["status_code"], 202)
        self.assertEqual(payload["created"]["execution_profile"]["delivery_mode"], "preview")
        self.assertEqual(payload["created"]["response"]["data"]["status"], "PENDING")

        self.assertEqual(payload["reused"]["action"], "reuse")
        self.assertEqual(payload["reused"]["job"]["job_id"], payload["created"]["job"]["job_id"])
        self.assertEqual(payload["reused"]["status_code"], 200)

        self.assertEqual(payload["conflict"]["action"], "reject")
        self.assertEqual(payload["conflict"]["error_code"], "ERROR_IDEMPOTENCY_CONFLICT")
        self.assertEqual(payload["conflict"]["status_code"], 409)

        self.assertEqual(payload["activeGuard"]["action"], "reject")
        self.assertEqual(payload["activeGuard"]["error_code"], "ERROR_FORBIDDEN_SCOPE")
        self.assertEqual(payload["activeGuard"]["status_code"], 403)
        self.assertNotIn("activeJobId", payload["activeGuard"]["response"]["error"]["details"])
        self.assertEqual(payload["activeGuard"]["response"]["error"]["details"]["documentId"], "doc-1")
        self.assertEqual(len(payload["audits"]), 4)

    def test_gateway_preserves_guardrails_and_export_profile(self):
        payload = run_node(
            """
import {
  createInMemoryRenderAuditSink,
  createInMemoryRenderJobRepository,
  createRenderSubmitGateway,
} from "./apps/api/src/render.ts";

const repository = createInMemoryRenderJobRepository();
const audit = createInMemoryRenderAuditSink();
const gateway = createRenderSubmitGateway({ repository, audit });

const rateLimited = gateway.submit({
  workspace_id: "ws-rate",
  document_id: "doc-rate",
  actor_id: "actor-rate",
  authenticated: true,
  request_id: "req-rate",
  idempotency_key_hash: "idem-rate",
  request_hash: "hash-rate",
  rate_limit_remaining: 0,
  retry_after_seconds: 9,
});

const payloadLimited = gateway.submit({
  workspace_id: "ws-size",
  document_id: "doc-size",
  actor_id: "actor-size",
  authenticated: true,
  request_id: "req-size",
  idempotency_key_hash: "idem-size",
  request_hash: "hash-size",
  payload_size_bytes: 8388609,
});

const exportAccepted = gateway.submit({
  workspace_id: "ws-export",
  document_id: "doc-export",
  actor_id: "actor-export",
  authenticated: true,
  request_id: "req-export",
  idempotency_key_hash: "idem-export",
  request_hash: "hash-export",
  delivery_mode: "export",
});

console.log(JSON.stringify({ rateLimited, payloadLimited, exportAccepted, audits: audit.events }));
""".strip()
        )

        self.assertEqual(payload["rateLimited"]["status_code"], 429)
        self.assertEqual(payload["rateLimited"]["error_code"], "ERROR_RATE_LIMIT_EXCEEDED")
        self.assertEqual(payload["rateLimited"]["response"]["error"]["details"]["retryAfterSeconds"], 9)

        self.assertEqual(payload["payloadLimited"]["status_code"], 413)
        self.assertEqual(payload["payloadLimited"]["error_code"], "ERROR_PAYLOAD_TOO_LARGE")
        self.assertEqual(payload["payloadLimited"]["response"]["error"]["details"]["payloadSizeBytes"], 8388609)

        self.assertEqual(payload["exportAccepted"]["action"], "create")
        self.assertEqual(payload["exportAccepted"]["execution_profile"]["delivery_mode"], "export")
        self.assertEqual(payload["exportAccepted"]["execution_profile"]["quality_mode"], "high")
        self.assertEqual(payload["exportAccepted"]["execution_profile"]["artifact_type"], "stage4-render")
        self.assertEqual(len(payload["audits"]), 3)

    def test_repository_rejects_second_active_row_for_same_document(self):
        payload = run_node(
            """
import {
  RenderSubmitContractError,
  createInMemoryRenderJobRepository,
} from "./apps/api/src/render.ts";

const repository = createInMemoryRenderJobRepository([
  {
    job_id: "job-1",
    workspace_id: "ws-1",
    document_id: "doc-1",
    endpoint: "/v2/render",
    actor_id: "actor-1",
    idempotency_key_hash: "idem-1",
    request_hash: "hash-1",
    status: "PENDING",
    delivery_mode: "preview",
  },
]);

let error = null;
try {
  repository.save({
    job_id: "job-2",
    workspace_id: "ws-2",
    document_id: "doc-1",
    endpoint: "/v2/render",
    actor_id: "actor-2",
    idempotency_key_hash: "idem-2",
    request_hash: "hash-2",
    status: "RUNNING",
    delivery_mode: "export",
  });
} catch (caught) {
  error = {
    name: caught instanceof Error ? caught.name : typeof caught,
    message: caught instanceof Error ? caught.message : String(caught),
    isContractError: caught instanceof RenderSubmitContractError,
  };
}

console.log(JSON.stringify({ error, jobs: repository.listByDocumentId("doc-1") }));
""".strip()
        )

        self.assertEqual(payload["error"]["name"], "RenderSubmitContractError")
        self.assertTrue(payload["error"]["isContractError"])
        self.assertIn("single active render job invariant violated", payload["error"]["message"])
        self.assertEqual(len(payload["jobs"]), 1)
        self.assertEqual(payload["jobs"][0]["job_id"], "job-1")

    def test_gateway_uses_canonical_quota_contract(self):
        payload = run_node(
            """
import {
  createInMemoryRenderAuditSink,
  createInMemoryRenderJobRepository,
  createRenderSubmitGateway,
} from "./apps/api/src/render.ts";

const repository = createInMemoryRenderJobRepository();
const audit = createInMemoryRenderAuditSink();
const gateway = createRenderSubmitGateway({ repository, audit });

const quotaLimited = gateway.submit({
  workspace_id: "ws-quota",
  document_id: "doc-quota",
  actor_id: "actor-quota",
  authenticated: true,
  request_id: "req-quota",
  idempotency_key_hash: "idem-quota",
  request_hash: "hash-quota",
  quota_remaining: 0,
});

console.log(JSON.stringify({ quotaLimited, audits: audit.events }));
""".strip()
        )

        self.assertEqual(payload["quotaLimited"]["status_code"], 429)
        self.assertEqual(payload["quotaLimited"]["error_code"], "ERROR_QUOTA_EXCEEDED")
        self.assertEqual(payload["quotaLimited"]["response"]["error"], {
            "code": "ERROR_QUOTA_EXCEEDED",
            "message": "Workspace quota exceeded for this endpoint",
            "details": {"requestId": "req-quota"},
        })
        self.assertEqual(payload["audits"][0]["reason"], "quota_exceeded")

    def test_gateway_rejects_unauthenticated_render_requests(self):
        payload = run_node(
            """
import {
  createInMemoryRenderAuditSink,
  createInMemoryRenderJobRepository,
  createRenderSubmitGateway,
} from "./apps/api/src/render.ts";

const repository = createInMemoryRenderJobRepository();
const audit = createInMemoryRenderAuditSink();
const gateway = createRenderSubmitGateway({ repository, audit });

const decision = gateway.submit({
  workspace_id: "ws-auth",
  document_id: "doc-auth",
  actor_id: "actor-auth",
  authenticated: false,
  request_id: "req-auth",
  idempotency_key_hash: "idem-auth",
  request_hash: "hash-auth",
});

console.log(JSON.stringify({ decision, audits: audit.events }));
""".strip()
        )

        self.assertEqual(payload["decision"]["status_code"], 401)
        self.assertEqual(payload["decision"]["error_code"], "ERROR_AUTH_REQUIRED")
        self.assertEqual(payload["decision"]["response"]["error"]["details"], {"requestId": "req-auth"})
        self.assertEqual(payload["audits"][0]["reason"], "unauthenticated")

    def test_api_bootstrap_exports_render_submit_gateway(self):
        api_text = API_MAIN_PATH.read_text(encoding="utf-8")

        self.assertIn("createRenderSubmitGateway", api_text)
        self.assertIn("createInMemoryRenderJobRepository", api_text)
        self.assertIn('from "./render.ts"', api_text)


if __name__ == "__main__":
    unittest.main()
