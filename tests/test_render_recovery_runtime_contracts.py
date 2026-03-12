import importlib.util
import pathlib
import sys
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
RENDER_MAIN_PATH = (
    ROOT
    / "services"
    / "worker-render"
    / "src"
    / "textbridge_worker_render"
    / "main.py"
)


def load_module(path: pathlib.Path, module_name: str):
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


class RenderRecoveryRuntimeContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module(RENDER_MAIN_PATH, "test_render_recovery_runtime_contracts")

    def test_abort_marker_stays_internal_until_recovery_reconciliation(self):
        claimed = self.module.claim_render_job(
            self.module.RenderLeaseTrackedJob(job_id="job-abort"),
            worker_lease_token="lease-a",
            now=100,
            lease_ttl_sec=15,
        ).job

        aborted = self.module.request_render_job_abort(
            claimed,
            now=105,
            reason="operator_cancelled",
        )

        self.assertTrue(aborted.accepted)
        self.assertEqual(aborted.action, "request_abort")
        self.assertEqual(aborted.job.status, "RUNNING")
        self.assertEqual(aborted.job.abort_requested_at, 105)
        self.assertEqual(aborted.job.abort_reason, "operator_cancelled")
        self.assertIsNone(aborted.job.terminal_written_at)

    def test_recovery_reconciliation_converges_abort_path_to_failed(self):
        claimed = self.module.claim_render_job(
            self.module.RenderLeaseTrackedJob(job_id="job-recovery"),
            worker_lease_token="lease-a",
            now=100,
            lease_ttl_sec=20,
        ).job
        aborted = self.module.request_render_job_abort(
            claimed,
            now=105,
            reason="operator_cancelled",
        ).job

        decision = self.module.reconcile_render_recovery_failure(
            aborted,
            worker_lease_token="lease-a",
            claim_version=1,
            now=106,
        )

        self.assertTrue(decision.accepted)
        self.assertEqual(decision.action, "recover_failure")
        self.assertEqual(decision.job.status, "FAILED")
        self.assertEqual(decision.job.error_code, "ERROR_RENDER_ABORTED")
        self.assertEqual(decision.job.cleanup_released_at, 106)
        self.assertTrue(decision.job.snapshot_reconciled)
        self.assertTrue(decision.job.document_reconciled)
        self.assertIsNone(decision.job.lease_expires_at)

    def test_recovery_reconciliation_rejects_stale_owner_after_reclaim(self):
        claimed = self.module.claim_render_job(
            self.module.RenderLeaseTrackedJob(job_id="job-reclaim"),
            worker_lease_token="lease-a",
            now=10,
            lease_ttl_sec=5,
        ).job
        aborted = self.module.request_render_job_abort(
            claimed,
            now=12,
            reason="operator_cancelled",
        ).job
        reclaimed = self.module.reclaim_render_job(
            aborted,
            worker_lease_token="lease-b",
            now=20,
            lease_ttl_sec=30,
        ).job

        stale = self.module.reconcile_render_recovery_failure(
            reclaimed,
            worker_lease_token="lease-a",
            claim_version=1,
            now=21,
        )
        latest = self.module.reconcile_render_recovery_failure(
            reclaimed,
            worker_lease_token="lease-b",
            claim_version=2,
            now=22,
            error_code="ERROR_ADAPTER_NORMALIZATION_FAILED",
        )

        self.assertFalse(stale.accepted)
        self.assertEqual(stale.reason_code, "stale_owner_rejected")
        self.assertIsNotNone(stale.conflict)
        self.assertEqual(stale.conflict.expected_claim_version, 2)
        self.assertEqual(stale.conflict.expected_worker_lease_token, "lease-b")
        self.assertTrue(latest.accepted)
        self.assertEqual(latest.job.status, "FAILED")
        self.assertEqual(latest.job.error_code, "ERROR_ADAPTER_NORMALIZATION_FAILED")
        self.assertEqual(latest.job.cleanup_released_at, 22)
        self.assertTrue(latest.job.snapshot_reconciled)
        self.assertTrue(latest.job.document_reconciled)


    def test_terminal_write_rejects_stale_completion_after_reclaim(self):
        claimed = self.module.claim_render_job(
            self.module.RenderLeaseTrackedJob(job_id="job-terminal-stale"),
            worker_lease_token="lease-a",
            now=100,
            lease_ttl_sec=5,
        ).job
        reclaimed = self.module.reclaim_render_job(
            claimed,
            worker_lease_token="lease-b",
            now=120,
            lease_ttl_sec=30,
        ).job

        decision = self.module.write_render_terminal_state(
            reclaimed,
            worker_lease_token="lease-a",
            claim_version=1,
            terminal_status="COMPLETED",
            now=121,
            result_url="s3://rendered/out-stale.png",
        )

        self.assertFalse(decision.accepted)
        self.assertEqual(decision.reason_code, "stale_owner_rejected")
        self.assertEqual(decision.job.status, "RUNNING")

    def test_terminal_write_accepts_latest_owner_and_clears_lease(self):
        claimed = self.module.claim_render_job(
            self.module.RenderLeaseTrackedJob(job_id="job-terminal-fresh"),
            worker_lease_token="lease-a",
            now=100,
            lease_ttl_sec=5,
        ).job
        reclaimed = self.module.reclaim_render_job(
            claimed,
            worker_lease_token="lease-b",
            now=120,
            lease_ttl_sec=30,
        ).job

        decision = self.module.write_render_terminal_state(
            reclaimed,
            worker_lease_token="lease-b",
            claim_version=2,
            terminal_status="COMPLETED",
            now=125,
            result_url="s3://rendered/out-fresh.png",
        )

        self.assertTrue(decision.accepted)
        self.assertEqual(decision.action, "write_terminal")
        self.assertEqual(decision.job.status, "COMPLETED")
        self.assertEqual(decision.job.result_url, "s3://rendered/out-fresh.png")
        self.assertEqual(decision.job.terminal_written_at, 125)
        self.assertIsNone(decision.job.lease_expires_at)

if __name__ == "__main__":
    unittest.main()
