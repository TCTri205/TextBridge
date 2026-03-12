import json
import pathlib
import subprocess
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]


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


class ParseEndpointRuntimeContractTests(unittest.TestCase):
    def test_parse_orchestrator_accepts_and_dispatches_internal_payload(self):
        payload = run_node(
            """
import {
  createInMemoryAuditSink,
  createInMemoryDispatchSink,
  createInMemoryParseDocumentRepository,
  createParseEndpointOrchestrator,
} from "./apps/api/src/parse.ts";

const repository = createInMemoryParseDocumentRepository([
  {
    document_id: "doc-1",
    workspace_id: "ws-1",
    actor_id: "actor-1",
    file_url: "https://storage.example.com/uploads/doc-1.png",
    status: "UPLOADED",
    provider_payload_ref: "s3://provider/raw/doc-1.json",
    provider_payload_hash: "hash-1",
  },
]);
const dispatch = createInMemoryDispatchSink();
const audit = createInMemoryAuditSink();
const orchestrator = createParseEndpointOrchestrator({ repository, dispatch, audit });
const decision = orchestrator.startParse({
  workspace_id: "ws-1",
  actor_id: "actor-1",
  file_url: "https://storage.example.com/uploads/doc-1.png",
  authenticated: true,
  request_id: "req-1",
  force_ocr: true,
  provider_hint: "auto",
});

console.log(JSON.stringify({
  decision,
  persisted: repository.getByFileUrl("https://storage.example.com/uploads/doc-1.png"),
  dispatches: dispatch.payloads,
  audits: audit.events,
}));
""".strip()
        )

        self.assertEqual(payload["decision"]["action"], "accept")
        self.assertEqual(payload["decision"]["status_code"], 202)
        self.assertEqual(payload["decision"]["response"]["data"], {"documentId": "doc-1", "status": "PARSING"})
        self.assertEqual(payload["persisted"]["status"], "PARSING")
        self.assertEqual(payload["dispatches"][0]["provider_payload_ref"], "s3://provider/raw/doc-1.json")
        self.assertEqual(payload["dispatches"][0]["provider_hint"], "auto")
        self.assertEqual(payload["audits"][0]["endpoint"], "/v2/documents/parse")
        self.assertEqual(payload["audits"][0]["decision"], "allow")
        self.assertNotIn("provider_payload_ref", str(payload["decision"]["response"]))

    def test_parse_orchestrator_rejects_guardrail_before_state_change(self):
        payload = run_node(
            """
import {
  createInMemoryAuditSink,
  createInMemoryDispatchSink,
  createInMemoryParseDocumentRepository,
  createParseEndpointOrchestrator,
} from "./apps/api/src/parse.ts";

const repository = createInMemoryParseDocumentRepository([
  {
    document_id: "doc-2",
    workspace_id: "ws-2",
    actor_id: "actor-2",
    file_url: "https://storage.example.com/uploads/doc-2.png",
    status: "UPLOADED",
  },
]);
const dispatch = createInMemoryDispatchSink();
const audit = createInMemoryAuditSink();
const orchestrator = createParseEndpointOrchestrator({ repository, dispatch, audit });
const decision = orchestrator.startParse({
  workspace_id: "ws-2",
  actor_id: "actor-2",
  file_url: "https://storage.example.com/uploads/doc-2.png",
  authenticated: true,
  request_id: "req-2",
  payload_size_bytes: 10485761,
});

console.log(JSON.stringify({
  decision,
  persisted: repository.getByFileUrl("https://storage.example.com/uploads/doc-2.png"),
  dispatches: dispatch.payloads,
  audits: audit.events,
}));
""".strip()
        )

        self.assertEqual(payload["decision"]["action"], "reject")
        self.assertEqual(payload["decision"]["status_code"], 413)
        self.assertEqual(payload["decision"]["error_code"], "ERROR_PAYLOAD_TOO_LARGE")
        self.assertEqual(payload["persisted"]["status"], "UPLOADED")
        self.assertEqual(payload["dispatches"], [])
        self.assertEqual(payload["audits"][0]["limit_name"], "payload_size_bytes")
        self.assertEqual(payload["decision"]["response"]["error"]["details"]["maxPayloadSizeBytes"], 10485760)

    def test_parse_orchestrator_uses_canonical_capacity_guardrail_contract(self):
        payload = run_node(
            """
import {
  createInMemoryAuditSink,
  createInMemoryDispatchSink,
  createInMemoryParseDocumentRepository,
  createParseEndpointOrchestrator,
} from "./apps/api/src/parse.ts";

const repository = createInMemoryParseDocumentRepository([
  {
    document_id: "doc-3",
    workspace_id: "ws-3",
    actor_id: "actor-3",
    file_url: "https://storage.example.com/uploads/doc-3.png",
    status: "UPLOADED",
  },
]);
const dispatch = createInMemoryDispatchSink();
const audit = createInMemoryAuditSink();
const orchestrator = createParseEndpointOrchestrator({ repository, dispatch, audit });
const decision = orchestrator.startParse({
  workspace_id: "ws-3",
  actor_id: "actor-3",
  file_url: "https://storage.example.com/uploads/doc-3.png",
  authenticated: true,
  request_id: "req-3",
  rate_limit_remaining: 0,
  retry_after_seconds: 14,
});

console.log(JSON.stringify({ decision, persisted: repository.getByFileUrl("https://storage.example.com/uploads/doc-3.png"), dispatches: dispatch.payloads, audits: audit.events }));
""".strip()
        )

        self.assertEqual(payload["decision"]["status_code"], 429)
        self.assertEqual(payload["decision"]["error_code"], "ERROR_RATE_LIMIT_EXCEEDED")
        self.assertEqual(payload["decision"]["response"]["error"]["details"], {"requestId": "req-3", "retryAfterSeconds": 14})
        self.assertEqual(payload["persisted"]["status"], "UPLOADED")
        self.assertEqual(payload["dispatches"], [])
        self.assertEqual(payload["audits"][0]["retry_after_seconds"], 14)

    def test_public_payload_guard_blocks_internal_keys(self):
        completed = subprocess.run(
            [
                "node",
                "--experimental-strip-types",
                "--input-type=module",
                "-e",
                """
import { assertPublicParseResponseSafe } from "./apps/api/src/parse.ts";

assertPublicParseResponseSafe({
  data: {
    documentId: "doc-9",
    status: "PARSING",
    providerPayloadRef: "s3://provider/raw/doc-9.json",
  },
});
""".strip(),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )

        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("internal-only", completed.stderr)


if __name__ == "__main__":
    unittest.main()

