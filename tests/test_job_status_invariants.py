import importlib.util
import pathlib
import sys
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]


def load_module(module_name: str, file_path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module from {file_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


class JobStatusInvariantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module(
            "job_status_invariants",
            ROOT / "scripts" / "job_status_invariants.py",
        )

    def test_status_lifecycle_returns_safe_public_payloads(self):
        store = self.module.InMemoryJobStatusStore()
        cases = [
            ("job-pending", "PENDING", 0, 12),
            ("job-running", "RUNNING", 35, 9),
            ("job-completed", "COMPLETED", 100, None),
            ("job-failed", "FAILED", 100, None),
        ]

        for job_id, status, progress, retry_after in cases:
            store.register_job(
                job_id=job_id,
                workspace_id="ws-1",
                actor_id="actor-1",
                status=status,
                claim_version=2,
                progress=progress,
                document_id="doc-1",
                snapshot_id="snap-1",
                result_url=(
                    "https://cdn.example.com/render/job-completed.png"
                    if status == "COMPLETED"
                    else None
                ),
                error=(
                    {
                        "code": "ERROR_RENDER_ALREADY_IN_PROGRESS",
                        "message": "Render failed",
                    }
                    if status == "FAILED"
                    else None
                ),
                retry_after_seconds=retry_after,
                worker_lease_token="lease-secret",
                retry_trace=[
                    {"attemptCount": 1, "nextRetryAt": "2026-03-09T10:05:00Z"}
                ],
                budget_pressure="high",
                memory_pressure="soft",
            )

            decision = store.fetch_status(
                job_id=job_id,
                workspace_id="ws-1",
                actor_id="actor-1",
                authenticated=True,
                request_id=f"req-{job_id}",
                timestamp="2026-03-09T10:00:00+00:00",
            )

            self.assertEqual(decision.action, "accept")
            self.assertEqual(decision.status_code, 200)
            response = decision.response
            self.assertIsNotNone(response)
            self.assertEqual(response["body"]["data"]["jobId"], job_id)
            self.assertEqual(response["body"]["data"]["status"], status)
            self.assertEqual(response["body"]["data"]["claimVersion"], 2)
            self.assertEqual(response["body"]["data"]["progress"], progress)
            self.assertEqual(
                response["body"]["meta"]["requestId"],
                f"req-{job_id}",
            )
            body_text = str(response["body"])
            self.assertNotIn("worker_lease_token", body_text)
            self.assertNotIn("retry_trace", body_text)
            self.assertNotIn("budget_pressure", body_text)
            self.assertNotIn("memory_pressure", body_text)

            if status in {"PENDING", "RUNNING"}:
                self.assertEqual(response["headers"]["Retry-After"], str(retry_after))
            else:
                self.assertNotIn("Retry-After", response["headers"])

    def test_non_operator_response_omits_operator_metadata(self):
        store = self.module.InMemoryJobStatusStore()
        store.register_job(
            job_id="job-operator-hidden",
            workspace_id="ws-1",
            actor_id="actor-1",
            status="RUNNING",
            claim_version=3,
            progress=60,
            operator_metadata={"queueDepth": 4, "policyVersion": "v2"},
        )

        decision = store.fetch_status(
            job_id="job-operator-hidden",
            workspace_id="ws-1",
            actor_id="actor-1",
            authenticated=True,
            request_id="req-operator-hidden",
        )

        self.assertEqual(decision.action, "accept")
        self.assertNotIn(
            "operatorMetadata",
            decision.response["body"]["data"],
        )

    def test_operator_response_can_include_operator_metadata(self):
        store = self.module.InMemoryJobStatusStore()
        store.register_job(
            job_id="job-operator-visible",
            workspace_id="ws-1",
            actor_id="actor-1",
            status="RUNNING",
            claim_version=4,
            progress=80,
            operator_metadata={"queueDepth": 2, "policyVersion": "v2"},
        )

        decision = store.fetch_status(
            job_id="job-operator-visible",
            workspace_id="ws-1",
            actor_id="actor-1",
            authenticated=True,
            request_id="req-operator-visible",
            include_operator_metadata=True,
        )

        self.assertEqual(decision.action, "accept")
        self.assertEqual(
            decision.response["body"]["data"]["operatorMetadata"],
            {"queueDepth": 2, "policyVersion": "v2"},
        )

    def test_unauthenticated_request_rejects_as_401(self):
        store = self.module.InMemoryJobStatusStore()
        store.register_job(
            job_id="job-auth",
            workspace_id="ws-1",
            actor_id="actor-1",
            status="PENDING",
            claim_version=1,
            progress=0,
        )

        decision = store.fetch_status(
            job_id="job-auth",
            workspace_id="ws-1",
            actor_id="actor-1",
            authenticated=False,
            request_id="req-auth",
        )

        self.assertEqual(decision.action, "reject")
        self.assertEqual(decision.status_code, 401)
        self.assertEqual(decision.reason, "unauthenticated")
        self.assertIsNone(decision.response)

    def test_cross_workspace_or_actor_request_rejects_as_403(self):
        store = self.module.InMemoryJobStatusStore()
        store.register_job(
            job_id="job-scope",
            workspace_id="ws-1",
            actor_id="actor-1",
            status="RUNNING",
            claim_version=2,
            progress=45,
        )

        decision = store.fetch_status(
            job_id="job-scope",
            workspace_id="ws-2",
            actor_id="actor-1",
            authenticated=True,
            request_id="req-scope-1",
        )
        self.assertEqual(decision.action, "reject")
        self.assertEqual(decision.status_code, 403)
        self.assertEqual(decision.reason, "forbidden_scope")

        second = store.fetch_status(
            job_id="job-scope",
            workspace_id="ws-1",
            actor_id="actor-2",
            authenticated=True,
            request_id="req-scope-2",
        )
        self.assertEqual(second.action, "reject")
        self.assertEqual(second.status_code, 403)
        self.assertEqual(second.reason, "forbidden_scope")

    def test_unknown_job_rejects_as_404(self):
        store = self.module.InMemoryJobStatusStore()

        decision = store.fetch_status(
            job_id="job-missing",
            workspace_id="ws-1",
            actor_id="actor-1",
            authenticated=True,
            request_id="req-missing",
        )

        self.assertEqual(decision.action, "reject")
        self.assertEqual(decision.status_code, 404)
        self.assertEqual(decision.reason, "job_not_found")
        self.assertIsNone(decision.response)

    def test_public_payload_guard_rejects_retry_or_lease_fields(self):
        with self.assertRaises(self.module.JobStatusInvariantError):
            self.module.assert_public_job_status_response_safe(
                {
                    "data": {
                        "jobId": "job-bad",
                        "status": "RUNNING",
                        "claimVersion": 1,
                        "progress": 50,
                        "workerLeaseToken": "lease-secret",
                    },
                    "meta": {
                        "requestId": "req-bad",
                        "timestamp": "2026-03-09T10:00:00+00:00",
                    },
                }
            )

        with self.assertRaises(self.module.JobStatusInvariantError):
            self.module.assert_public_job_status_response_safe(
                {
                    "data": {
                        "jobId": "job-bad-2",
                        "status": "RUNNING",
                        "claimVersion": 1,
                        "progress": 50,
                        "retryTrace": [{"attemptCount": 2}],
                    },
                    "meta": {
                        "requestId": "req-bad-2",
                        "timestamp": "2026-03-09T10:00:00+00:00",
                    },
                }
            )


if __name__ == "__main__":
    unittest.main()
