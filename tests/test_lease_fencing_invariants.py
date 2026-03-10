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


class LeaseFencingInvariantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module(
            "lease_fencing_invariants",
            ROOT / "scripts" / "lease_fencing_invariants.py",
        )

    def test_migration_sql_covers_required_columns_and_indexes(self):
        sql = self.module.build_render_job_lease_migration_sql()
        self.module.validate_render_job_lease_migration(sql)
        self.assertIn("lease_expires_at", sql)
        self.assertIn("last_heartbeat_at", sql)
        self.assertIn("worker_lease_token", sql)
        self.assertIn("claim_version bigint NOT NULL DEFAULT 0", sql)
        self.assertIn("idx_render_jobs_status_lease", sql)
        self.assertIn("idx_render_jobs_fencing", sql)

    def test_claim_pending_job_sets_initial_lease_and_claim_version(self):
        job = self.module.LeaseTrackedJob(job_id="job-1")

        decision = self.module.claim_pending_job(
            job,
            worker_lease_token="lease-a",
            now=100,
            lease_ttl_sec=30,
        )

        self.assertTrue(decision.accepted)
        self.assertEqual(decision.action, "claim")
        self.assertEqual(decision.job.status, "RUNNING")
        self.assertEqual(decision.job.claim_version, 1)
        self.assertEqual(decision.job.worker_lease_token, "lease-a")
        self.assertEqual(decision.job.last_claimed_at, 100)
        self.assertEqual(decision.job.last_heartbeat_at, 100)
        self.assertEqual(decision.job.lease_expires_at, 130)

    def test_heartbeat_refreshes_lease_when_owner_matches(self):
        claimed = self.module.claim_pending_job(
            self.module.LeaseTrackedJob(job_id="job-2"),
            worker_lease_token="lease-a",
            now=50,
            lease_ttl_sec=20,
        ).job

        decision = self.module.heartbeat_job(
            claimed,
            worker_lease_token="lease-a",
            claim_version=1,
            now=60,
            lease_ttl_sec=25,
        )

        self.assertTrue(decision.accepted)
        self.assertEqual(decision.action, "heartbeat")
        self.assertEqual(decision.job.last_heartbeat_at, 60)
        self.assertEqual(decision.job.lease_expires_at, 85)
        self.assertEqual(decision.job.claim_version, 1)

    def test_heartbeat_rejects_stale_owner_after_reclaim(self):
        claimed = self.module.claim_pending_job(
            self.module.LeaseTrackedJob(job_id="job-3"),
            worker_lease_token="lease-a",
            now=10,
            lease_ttl_sec=5,
        ).job
        reclaimed = self.module.reclaim_expired_job(
            claimed,
            worker_lease_token="lease-b",
            now=20,
            lease_ttl_sec=10,
        ).job

        decision = self.module.heartbeat_job(
            reclaimed,
            worker_lease_token="lease-a",
            claim_version=1,
            now=21,
            lease_ttl_sec=10,
        )

        self.assertFalse(decision.accepted)
        self.assertEqual(decision.reason_code, "stale_owner_rejected")
        self.assertIsNotNone(decision.conflict)
        self.assertEqual(decision.conflict.expected_claim_version, 2)
        self.assertEqual(decision.conflict.provided_claim_version, 1)
        self.assertEqual(decision.conflict.expected_worker_lease_token, "lease-b")
        self.assertEqual(decision.conflict.provided_worker_lease_token, "lease-a")

    def test_reclaim_requires_expired_running_lease(self):
        claimed = self.module.claim_pending_job(
            self.module.LeaseTrackedJob(job_id="job-4"),
            worker_lease_token="lease-a",
            now=0,
            lease_ttl_sec=10,
        ).job

        decision = self.module.reclaim_expired_job(
            claimed,
            worker_lease_token="lease-b",
            now=5,
            lease_ttl_sec=10,
        )

        self.assertFalse(decision.accepted)
        self.assertEqual(decision.reason_code, "lease_not_expired")

    def test_reclaim_rotates_lease_token_and_increments_claim_version(self):
        claimed = self.module.claim_pending_job(
            self.module.LeaseTrackedJob(job_id="job-5"),
            worker_lease_token="lease-a",
            now=0,
            lease_ttl_sec=10,
        ).job

        decision = self.module.reclaim_expired_job(
            claimed,
            worker_lease_token="lease-b",
            now=12,
            lease_ttl_sec=15,
        )

        self.assertTrue(decision.accepted)
        self.assertEqual(decision.action, "reclaim")
        self.assertEqual(decision.job.claim_version, 2)
        self.assertEqual(decision.job.worker_lease_token, "lease-b")
        self.assertEqual(decision.job.last_claimed_at, 12)
        self.assertEqual(decision.job.last_heartbeat_at, 12)
        self.assertEqual(decision.job.lease_expires_at, 27)

    def test_terminal_write_rejects_stale_completion_after_reclaim(self):
        claimed = self.module.claim_pending_job(
            self.module.LeaseTrackedJob(job_id="job-6"),
            worker_lease_token="lease-a",
            now=100,
            lease_ttl_sec=5,
        ).job
        reclaimed = self.module.reclaim_expired_job(
            claimed,
            worker_lease_token="lease-b",
            now=120,
            lease_ttl_sec=30,
        ).job

        decision = self.module.write_terminal_state(
            reclaimed,
            worker_lease_token="lease-a",
            claim_version=1,
            terminal_status="COMPLETED",
            now=121,
            result_url="s3://rendered/out.png",
        )

        self.assertFalse(decision.accepted)
        self.assertEqual(decision.reason_code, "stale_owner_rejected")
        self.assertEqual(decision.job.status, "RUNNING")

    def test_terminal_write_accepts_latest_owner(self):
        claimed = self.module.claim_pending_job(
            self.module.LeaseTrackedJob(job_id="job-7"),
            worker_lease_token="lease-a",
            now=100,
            lease_ttl_sec=5,
        ).job
        reclaimed = self.module.reclaim_expired_job(
            claimed,
            worker_lease_token="lease-b",
            now=120,
            lease_ttl_sec=30,
        ).job

        decision = self.module.write_terminal_state(
            reclaimed,
            worker_lease_token="lease-b",
            claim_version=2,
            terminal_status="COMPLETED",
            now=125,
            result_url="s3://rendered/out.png",
        )

        self.assertTrue(decision.accepted)
        self.assertEqual(decision.action, "write_terminal")
        self.assertEqual(decision.job.status, "COMPLETED")
        self.assertEqual(decision.job.result_url, "s3://rendered/out.png")
        self.assertEqual(decision.job.terminal_written_at, 125)
        self.assertIsNone(decision.job.lease_expires_at)

    def test_abort_request_marks_internal_recovery_flag_without_new_public_state(self):
        claimed = self.module.claim_pending_job(
            self.module.LeaseTrackedJob(job_id="job-abort"),
            worker_lease_token="lease-a",
            now=40,
            lease_ttl_sec=15,
        ).job

        decision = self.module.request_job_abort(
            claimed,
            now=45,
            reason="operator_cancelled",
        )

        self.assertTrue(decision.accepted)
        self.assertEqual(decision.action, "request_abort")
        self.assertEqual(decision.job.status, "RUNNING")
        self.assertEqual(decision.job.abort_requested_at, 45)
        self.assertEqual(decision.job.abort_reason, "operator_cancelled")

    def test_recovery_failure_converges_abort_path_to_failed_and_reconciles_cleanup(self):
        claimed = self.module.claim_pending_job(
            self.module.LeaseTrackedJob(job_id="job-recovery"),
            worker_lease_token="lease-a",
            now=100,
            lease_ttl_sec=20,
        ).job
        aborted = self.module.request_job_abort(
            claimed,
            now=105,
            reason="operator_cancelled",
        ).job

        decision = self.module.reconcile_recovery_failure(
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

    def test_recovery_failure_rejects_stale_owner_after_reclaim(self):
        claimed = self.module.claim_pending_job(
            self.module.LeaseTrackedJob(job_id="job-reclaim-recovery"),
            worker_lease_token="lease-a",
            now=10,
            lease_ttl_sec=5,
        ).job
        aborted = self.module.request_job_abort(
            claimed,
            now=12,
            reason="operator_cancelled",
        ).job
        reclaimed = self.module.reclaim_expired_job(
            aborted,
            worker_lease_token="lease-b",
            now=20,
            lease_ttl_sec=30,
        ).job

        stale = self.module.reconcile_recovery_failure(
            reclaimed,
            worker_lease_token="lease-a",
            claim_version=1,
            now=21,
        )
        self.assertFalse(stale.accepted)
        self.assertEqual(stale.reason_code, "stale_owner_rejected")

        latest = self.module.reconcile_recovery_failure(
            reclaimed,
            worker_lease_token="lease-b",
            claim_version=2,
            now=22,
            error_code="ERROR_ADAPTER_NORMALIZATION_FAILED",
        )
        self.assertTrue(latest.accepted)
        self.assertEqual(latest.job.error_code, "ERROR_ADAPTER_NORMALIZATION_FAILED")
        self.assertEqual(latest.job.cleanup_released_at, 22)
        self.assertTrue(latest.job.snapshot_reconciled)
        self.assertTrue(latest.job.document_reconciled)

    def test_in_memory_store_preserves_new_owner_after_reclaim(self):
        store = self.module.InMemoryLeaseJobStore()
        store.create_job("job-8")
        first_claim = store.claim(
            "job-8",
            worker_lease_token="lease-a",
            now=0,
            lease_ttl_sec=5,
        )
        self.assertTrue(first_claim.accepted)

        reclaim = store.reclaim(
            "job-8",
            worker_lease_token="lease-b",
            now=10,
            lease_ttl_sec=20,
        )
        self.assertTrue(reclaim.accepted)

        stale = store.complete(
            "job-8",
            worker_lease_token="lease-a",
            claim_version=1,
            now=11,
            result_url="s3://rendered/stale.png",
        )
        self.assertFalse(stale.accepted)
        self.assertEqual(stale.reason_code, "stale_owner_rejected")

        latest = store.complete(
            "job-8",
            worker_lease_token="lease-b",
            claim_version=2,
            now=12,
            result_url="s3://rendered/fresh.png",
        )
        self.assertTrue(latest.accepted)
        self.assertEqual(store.get_job("job-8").status, "COMPLETED")

    def test_in_memory_store_recovery_failure_updates_job_atomically(self):
        store = self.module.InMemoryLeaseJobStore()
        store.create_job("job-9")
        first_claim = store.claim(
            "job-9",
            worker_lease_token="lease-a",
            now=0,
            lease_ttl_sec=10,
        )
        self.assertTrue(first_claim.accepted)
        abort = store.abort(
            "job-9",
            now=2,
            reason="partial_failure_cleanup",
        )
        self.assertTrue(abort.accepted)

        recovery = store.recover_failure(
            "job-9",
            worker_lease_token="lease-a",
            claim_version=1,
            now=3,
            error_code="ERROR_RENDER_RECOVERY_FAILED",
        )

        self.assertTrue(recovery.accepted)
        job = store.get_job("job-9")
        self.assertEqual(job.status, "FAILED")
        self.assertEqual(job.error_code, "ERROR_RENDER_RECOVERY_FAILED")
        self.assertEqual(job.cleanup_released_at, 3)
        self.assertTrue(job.snapshot_reconciled)
        self.assertTrue(job.document_reconciled)


if __name__ == "__main__":
    unittest.main()
