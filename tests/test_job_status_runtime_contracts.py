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


class JobStatusRuntimeContractTests(unittest.TestCase):
    def test_runtime_gateway_returns_safe_public_payloads(self):
        payload = run_node(
            """
import {
  createInMemoryJobStatusRepository,
  createJobStatusGateway,
} from "./apps/api/src/jobs.ts";

const repository = createInMemoryJobStatusRepository([
  {
    job_id: "job-running",
    workspace_id: "ws-1",
    actor_id: "actor-1",
    status: "RUNNING",
    claim_version: 2,
    progress: 35,
    document_id: "doc-1",
    snapshot_id: "snap-1",
    retry_after_seconds: 9,
    worker_lease_token: "lease-secret",
    retry_trace: [{ attemptCount: 1, nextRetryAt: "2026-03-09T10:05:00Z" }],
    budget_pressure: "high",
    memory_pressure: "soft",
    operator_metadata: { queueDepth: 4, policyVersion: "v2" },
  },
]);
const gateway = createJobStatusGateway({ repository });
const decision = gateway.getStatus({
  job_id: "job-running",
  workspace_id: "ws-1",
  actor_id: "actor-1",
  authenticated: true,
  request_id: "req-job-running",
  timestamp: "2026-03-09T10:00:00+00:00",
});

console.log(JSON.stringify({ decision }));
""".strip()
        )

        decision = payload["decision"]
        self.assertEqual(decision["action"], "accept")
        self.assertEqual(decision["status_code"], 200)
        self.assertEqual(decision["response"]["body"]["data"]["jobId"], "job-running")
        self.assertEqual(decision["response"]["body"]["data"]["status"], "RUNNING")
        self.assertEqual(decision["response"]["headers"]["Retry-After"], "9")
        self.assertNotIn("operatorMetadata", decision["response"]["body"]["data"])
        body_text = json.dumps(decision["response"]["body"])
        self.assertNotIn("worker_lease_token", body_text)
        self.assertNotIn("retry_trace", body_text)
        self.assertNotIn("budget_pressure", body_text)
        self.assertNotIn("memory_pressure", body_text)

    def test_operator_response_can_include_operator_metadata(self):
        payload = run_node(
            """
import {
  createInMemoryJobStatusRepository,
  createJobStatusGateway,
} from "./apps/api/src/jobs.ts";

const repository = createInMemoryJobStatusRepository([
  {
    job_id: "job-operator-visible",
    workspace_id: "ws-1",
    actor_id: "actor-1",
    status: "RUNNING",
    claim_version: 4,
    progress: 80,
    operator_metadata: { queueDepth: 2, policyVersion: "v2" },
  },
]);
const gateway = createJobStatusGateway({ repository });
const decision = gateway.getStatus({
  job_id: "job-operator-visible",
  workspace_id: "ws-1",
  actor_id: "actor-1",
  authenticated: true,
  request_id: "req-operator-visible",
  include_operator_metadata: true,
});

console.log(JSON.stringify({ decision }));
""".strip()
        )

        self.assertEqual(
            payload["decision"]["response"]["body"]["data"]["operatorMetadata"],
            {"queueDepth": 2, "policyVersion": "v2"},
        )

    def test_public_payload_guard_blocks_internal_keys(self):
        completed = subprocess.run(
            [
                "node",
                "--experimental-strip-types",
                "--input-type=module",
                "-e",
                """
import { assertPublicJobStatusResponseSafe } from "./apps/api/src/jobs.ts";

assertPublicJobStatusResponseSafe({
  data: {
    jobId: "job-bad",
    status: "RUNNING",
    claimVersion: 1,
    progress: 50,
    workerLeaseToken: "lease-secret",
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

    def test_lookup_rejects_unauthenticated_or_wrong_scope(self):
        payload = run_node(
            """
import {
  createInMemoryJobStatusRepository,
  createJobStatusGateway,
} from "./apps/api/src/jobs.ts";

const repository = createInMemoryJobStatusRepository([
  {
    job_id: "job-scope",
    workspace_id: "ws-1",
    actor_id: "actor-1",
    status: "PENDING",
    claim_version: 1,
    progress: 0,
  },
]);
const gateway = createJobStatusGateway({ repository });
const unauthenticated = gateway.getStatus({
  job_id: "job-scope",
  workspace_id: "ws-1",
  actor_id: "actor-1",
  authenticated: false,
  request_id: "req-auth",
});
const forbidden = gateway.getStatus({
  job_id: "job-scope",
  workspace_id: "ws-2",
  actor_id: "actor-1",
  authenticated: true,
  request_id: "req-forbidden",
});
const missing = gateway.getStatus({
  job_id: "job-missing",
  workspace_id: "ws-1",
  actor_id: "actor-1",
  authenticated: true,
  request_id: "req-missing",
});

console.log(JSON.stringify({ unauthenticated, forbidden, missing }));
""".strip()
        )

        self.assertEqual(payload["unauthenticated"]["status_code"], 401)
        self.assertEqual(payload["forbidden"]["status_code"], 403)
        self.assertEqual(payload["missing"]["status_code"], 404)


if __name__ == "__main__":
    unittest.main()
