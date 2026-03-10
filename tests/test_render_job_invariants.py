import importlib.util
import pathlib
import sys
import threading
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


class RenderJobInvariantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module(
            "render_job_invariants", ROOT / "scripts" / "render_job_invariants.py"
        )

    def test_create_job_when_no_active_job_exists(self):
        store = self.module.InMemoryRenderJobStore()
        decision = store.submit(
            workspace_id="w1",
            document_id="d1",
            endpoint="/v2/render",
            actor_id="a1",
            idempotency_key_hash="k1",
            request_hash="r1",
            request_id="req-1",
        )
        self.assertEqual(decision.action, "create")
        self.assertIsNotNone(decision.job)
        self.assertIsNotNone(decision.audit_event)
        self.assertEqual(decision.audit_event["result_code"], 202)
        self.assertEqual(decision.audit_event["request_id"], "req-1")
        self.assertEqual(decision.execution_profile.delivery_mode, "preview")
        self.assertEqual(decision.execution_profile.quality_mode, "balanced")
        self.assertEqual(decision.execution_profile.artifact_type, "stage4-preview")

    def test_same_scope_and_hash_reuses_active_job(self):
        store = self.module.InMemoryRenderJobStore()
        first = store.submit(
            workspace_id="w1",
            document_id="d1",
            endpoint="/v2/render",
            actor_id="a1",
            idempotency_key_hash="k1",
            request_hash="r1",
            request_id="req-2",
        )
        second = store.submit(
            workspace_id="w1",
            document_id="d1",
            endpoint="/v2/render",
            actor_id="a1",
            idempotency_key_hash="k1",
            request_hash="r1",
            request_id="req-3",
        )

        self.assertEqual(first.action, "create")
        self.assertEqual(second.action, "reuse")
        self.assertEqual(first.job.job_id, second.job.job_id)

    def test_same_scope_different_hash_rejects_with_conflict(self):
        store = self.module.InMemoryRenderJobStore()
        store.submit(
            workspace_id="w1",
            document_id="d1",
            endpoint="/v2/render",
            actor_id="a1",
            idempotency_key_hash="k1",
            request_hash="r1",
            request_id="req-4",
        )

        conflict = store.submit(
            workspace_id="w1",
            document_id="d1",
            endpoint="/v2/render",
            actor_id="a1",
            idempotency_key_hash="k1",
            request_hash="r2",
            request_id="req-5",
        )
        self.assertEqual(conflict.action, "reject")
        self.assertEqual(conflict.error_code, "ERROR_IDEMPOTENCY_CONFLICT")

    def test_active_job_same_document_different_scope_rejects_in_progress(self):
        store = self.module.InMemoryRenderJobStore()
        store.submit(
            workspace_id="w1",
            document_id="d1",
            endpoint="/v2/render",
            actor_id="a1",
            idempotency_key_hash="k1",
            request_hash="r1",
            request_id="req-6",
        )

        blocked = store.submit(
            workspace_id="w2",
            document_id="d1",
            endpoint="/v2/render",
            actor_id="a2",
            idempotency_key_hash="k2",
            request_hash="r2",
            request_id="req-7",
        )
        self.assertEqual(blocked.action, "reject")
        self.assertEqual(blocked.error_code, "ERROR_RENDER_ALREADY_IN_PROGRESS")

    def test_terminal_status_allows_new_create(self):
        store = self.module.InMemoryRenderJobStore()
        first = store.submit(
            workspace_id="w1",
            document_id="d1",
            endpoint="/v2/render",
            actor_id="a1",
            idempotency_key_hash="k1",
            request_hash="r1",
            request_id="req-8",
        )
        store.set_status(first.job.job_id, "COMPLETED")

        second = store.submit(
            workspace_id="w1",
            document_id="d1",
            endpoint="/v2/render",
            actor_id="a1",
            idempotency_key_hash="k2",
            request_hash="r2",
            request_id="req-9",
        )
        self.assertEqual(second.action, "create")

    def test_terminal_job_reuses_same_scope_and_hash(self):
        store = self.module.InMemoryRenderJobStore()
        first = store.submit(
            workspace_id="w1",
            document_id="d1",
            endpoint="/v2/render",
            actor_id="a1",
            idempotency_key_hash="k1",
            request_hash="r1",
            request_id="req-10",
        )
        store.set_status(first.job.job_id, "COMPLETED")

        replay = store.submit(
            workspace_id="w1",
            document_id="d1",
            endpoint="/v2/render",
            actor_id="a1",
            idempotency_key_hash="k1",
            request_hash="r1",
            request_id="req-11",
        )
        self.assertEqual(replay.action, "reuse")
        self.assertEqual(replay.job.job_id, first.job.job_id)

    def test_terminal_job_same_key_different_hash_rejects_conflict(self):
        store = self.module.InMemoryRenderJobStore()
        first = store.submit(
            workspace_id="w1",
            document_id="d1",
            endpoint="/v2/render",
            actor_id="a1",
            idempotency_key_hash="k1",
            request_hash="r1",
            request_id="req-12",
        )
        store.set_status(first.job.job_id, "FAILED")

        conflict = store.submit(
            workspace_id="w1",
            document_id="d1",
            endpoint="/v2/render",
            actor_id="a1",
            idempotency_key_hash="k1",
            request_hash="r2",
            request_id="req-13",
        )
        self.assertEqual(conflict.action, "reject")
        self.assertEqual(conflict.error_code, "ERROR_IDEMPOTENCY_CONFLICT")

    def test_export_mode_uses_quality_first_profile(self):
        store = self.module.InMemoryRenderJobStore()

        decision = store.submit(
            workspace_id="w-export",
            document_id="d-export",
            endpoint="/v2/render",
            actor_id="a-export",
            idempotency_key_hash="k-export",
            request_hash="r-export",
            request_id="req-export",
            delivery_mode="export",
        )

        self.assertEqual(decision.action, "create")
        self.assertEqual(decision.execution_profile.delivery_mode, "export")
        self.assertEqual(decision.execution_profile.quality_mode, "high")
        self.assertEqual(decision.execution_profile.artifact_type, "stage4-render")
        self.assertEqual(decision.execution_profile.optimization_goal, "quality_first")
        self.assertFalse(decision.execution_profile.allow_budget_pressure_degrade)

    def test_completed_preview_job_does_not_reuse_export_job_scope(self):
        store = self.module.InMemoryRenderJobStore()
        preview = store.submit(
            workspace_id="w1",
            document_id="d-split",
            endpoint="/v2/render",
            actor_id="a1",
            idempotency_key_hash="k-shared",
            request_hash="r-shared",
            request_id="req-preview",
            delivery_mode="preview",
        )
        store.set_status(preview.job.job_id, "COMPLETED")

        export = store.submit(
            workspace_id="w1",
            document_id="d-split",
            endpoint="/v2/render",
            actor_id="a1",
            idempotency_key_hash="k-shared",
            request_hash="r-shared",
            request_id="req-export-same-key",
            delivery_mode="export",
        )

        self.assertEqual(export.action, "create")
        self.assertNotEqual(preview.job.job_id, export.job.job_id)
        self.assertEqual(export.job.delivery_mode, "export")

    def test_preview_export_semantic_parity_normalizes_warning_order(self):
        preview = self.module.build_semantic_contract(
            mapping_digest="map-v1",
            fallback_decision="solid_patch",
            warning_codes=("WARN_COMPLEX_BG", "WARN_OVERFLOW_UNRESOLVED"),
            error_code=None,
            manifest_fingerprint="manifest-v3",
        )
        export = self.module.build_semantic_contract(
            mapping_digest="map-v1",
            fallback_decision="solid_patch",
            warning_codes=("WARN_OVERFLOW_UNRESOLVED", "WARN_COMPLEX_BG"),
            error_code=None,
            manifest_fingerprint="manifest-v3",
        )

        parity = self.module.compare_semantic_contracts(preview, export)

        self.assertEqual(parity.status, "match")
        self.assertEqual(parity.mismatch_fields, ())
        self.module.assert_semantic_parity(preview, export)

    def test_preview_export_semantic_parity_rejects_fallback_drift(self):
        preview = self.module.build_semantic_contract(
            mapping_digest="map-v1",
            fallback_decision="solid_patch",
            warning_codes=("WARN_COMPLEX_BG",),
            error_code=None,
            manifest_fingerprint="manifest-v3",
        )
        export = self.module.build_semantic_contract(
            mapping_digest="map-v1",
            fallback_decision="inpaint_ns",
            warning_codes=("WARN_COMPLEX_BG",),
            error_code=None,
            manifest_fingerprint="manifest-v3",
        )

        parity = self.module.compare_semantic_contracts(preview, export)

        self.assertEqual(parity.status, "mismatch")
        self.assertEqual(parity.mismatch_fields, ("fallback_decision",))
        with self.assertRaisesRegex(
            self.module.RenderJobInvariantError,
            "fallback_decision",
        ):
            self.module.assert_semantic_parity(preview, export)

    def test_submit_rejects_missing_actor_identity(self):
        store = self.module.InMemoryRenderJobStore()
        with self.assertRaises(self.module.RenderJobInvariantError):
            store.submit(
                workspace_id="w1",
                document_id="d1",
                endpoint="/v2/render",
                actor_id="   ",
                idempotency_key_hash="k1",
                request_hash="r1",
                request_id="req-14",
            )

    def test_duplicate_active_rows_are_detected(self):
        RenderJob = self.module.RenderJob
        jobs = [
            RenderJob("job-1", "w", "d", "/v2/render", "a", "k1", "r1", "PENDING"),
            RenderJob("job-2", "w", "d", "/v2/render", "a", "k2", "r2", "RUNNING"),
        ]
        with self.assertRaises(self.module.RenderJobInvariantError):
            self.module.assert_single_active_job_per_document(jobs)

    def test_contention_parallel_submits_keep_single_active_job(self):
        store = self.module.InMemoryRenderJobStore()
        barrier = threading.Barrier(12)
        decisions: list = []

        def worker() -> None:
            barrier.wait()
            decision = store.submit(
                workspace_id="w1",
                document_id="d1",
                endpoint="/v2/render",
                actor_id="a1",
                idempotency_key_hash="k1",
                request_hash="r1",
                request_id="req-thread",
            )
            decisions.append(decision)

        threads = [threading.Thread(target=worker) for _ in range(12)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        jobs = store.list_jobs()
        active_count = self.module.count_active_jobs_by_document(jobs).get("d1", 0)
        self.assertEqual(active_count, 1)
        self.assertEqual(len(jobs), 1)

        actions = sorted(decision.action for decision in decisions)
        self.assertEqual(actions.count("create"), 1)
        self.assertEqual(actions.count("reuse"), 11)

    def test_contention_mixed_requests_never_create_duplicate_active_rows(self):
        store = self.module.InMemoryRenderJobStore()
        barrier = threading.Barrier(16)
        decisions: list = []

        def worker(i: int) -> None:
            barrier.wait()
            decision = store.submit(
                workspace_id="w1",
                document_id="d1",
                endpoint="/v2/render",
                actor_id="a1",
                idempotency_key_hash="k1" if i % 2 == 0 else "k2",
                request_hash="r1" if i < 8 else "r2",
                request_id=f"req-{i}",
            )
            decisions.append(decision)

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(16)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        jobs = store.list_jobs()
        self.module.assert_single_active_job_per_document(jobs)
        self.assertEqual(len(jobs), 1)

        creates = [d for d in decisions if d.action == "create"]
        rejects = [d for d in decisions if d.action == "reject"]
        self.assertEqual(len(creates), 1)
        self.assertGreaterEqual(len(rejects), 1)

    def test_rate_limit_guard_rejects_before_job_creation_with_canonical_error(self):
        store = self.module.InMemoryRenderJobStore()

        decision = store.submit(
            workspace_id="w-rate",
            document_id="d-rate",
            endpoint="/v2/render",
            actor_id="a-rate",
            idempotency_key_hash="k-rate",
            request_hash="r-rate",
            request_id="req-15",
            rate_limit_remaining=0,
            retry_after_seconds=15,
        )

        self.assertEqual(decision.action, "reject")
        self.assertEqual(decision.status_code, 429)
        self.assertEqual(decision.error_code, "ERROR_RATE_LIMIT_EXCEEDED")
        self.assertEqual(decision.reason, "rate_limit_exceeded")
        self.assertEqual(store.list_jobs(), [])
        audit_event = store.last_guardrail_audit_event()
        self.assertEqual(audit_event["endpoint"], "/v2/render")
        self.assertEqual(audit_event["decision"], "reject")
        self.assertEqual(audit_event["result_code"], 429)

        guardrail = self.module.evaluate_render_guardrail(
            request_id="req-15",
            workspace_id="w-rate",
            actor_id="a-rate",
            rate_limit_remaining=0,
            retry_after_seconds=15,
        )
        envelope = self.module.build_guardrail_error_envelope(
            guardrail,
            request_id="req-15",
        )
        self.assertEqual(envelope["error"]["code"], "ERROR_RATE_LIMIT_EXCEEDED")
        self.assertEqual(envelope["error"]["details"]["retryAfterSeconds"], 15)

    def test_payload_size_limit_rejects_before_job_creation(self):
        store = self.module.InMemoryRenderJobStore()

        decision = store.submit(
            workspace_id="w-limit",
            document_id="d-limit",
            endpoint="/v2/render",
            actor_id="a-limit",
            idempotency_key_hash="k-limit",
            request_hash="r-limit",
            request_id="req-17",
            payload_size_bytes=8388609,
            payload_size_limit_bytes=8388608,
        )

        self.assertEqual(decision.action, "reject")
        self.assertEqual(decision.status_code, 413)
        self.assertEqual(decision.error_code, "ERROR_PAYLOAD_TOO_LARGE")
        self.assertEqual(decision.reason, "payload_size_exceeded")
        self.assertEqual(store.list_jobs(), [])
        audit_event = store.last_guardrail_audit_event()
        self.assertEqual(audit_event["limit_name"], "payload_size_bytes")
        self.assertEqual(audit_event["observed_value"], 8388609)
        self.assertEqual(audit_event["limit_value"], 8388608)

        guardrail = self.module.evaluate_render_guardrail(
            request_id="req-17",
            workspace_id="w-limit",
            actor_id="a-limit",
            payload_size_bytes=8388609,
            payload_size_limit_bytes=8388608,
        )
        envelope = self.module.build_guardrail_error_envelope(
            guardrail,
            request_id="req-17",
        )
        self.assertEqual(envelope["error"]["code"], "ERROR_PAYLOAD_TOO_LARGE")
        self.assertEqual(envelope["error"]["details"]["payloadSizeBytes"], 8388609)
        self.assertEqual(envelope["error"]["details"]["maxPayloadSizeBytes"], 8388608)

    def test_page_count_limit_rejects_before_job_creation(self):
        store = self.module.InMemoryRenderJobStore()

        decision = store.submit(
            workspace_id="w-pages",
            document_id="d-pages",
            endpoint="/v2/render",
            actor_id="a-pages",
            idempotency_key_hash="k-pages",
            request_hash="r-pages",
            request_id="req-18",
            page_count=21,
            max_page_count=20,
        )

        self.assertEqual(decision.action, "reject")
        self.assertEqual(decision.status_code, 422)
        self.assertEqual(decision.error_code, "ERROR_PAGE_COUNT_LIMIT_EXCEEDED")
        self.assertEqual(decision.reason, "page_count_exceeded")
        self.assertEqual(store.list_jobs(), [])
        audit_event = store.last_guardrail_audit_event()
        self.assertEqual(audit_event["limit_name"], "page_count")
        self.assertEqual(audit_event["observed_value"], 21)
        self.assertEqual(audit_event["limit_value"], 20)

    def test_timeout_budget_rejects_before_job_creation(self):
        store = self.module.InMemoryRenderJobStore()

        decision = store.submit(
            workspace_id="w-timeout",
            document_id="d-timeout",
            endpoint="/v2/render",
            actor_id="a-timeout",
            idempotency_key_hash="k-timeout",
            request_hash="r-timeout",
            request_id="req-19",
            elapsed_seconds=31,
            timeout_budget_seconds=30,
        )

        self.assertEqual(decision.action, "reject")
        self.assertEqual(decision.status_code, 408)
        self.assertEqual(decision.error_code, "ERROR_REQUEST_TIMEOUT")
        self.assertEqual(decision.reason, "timeout_exceeded")
        self.assertEqual(store.list_jobs(), [])
        audit_event = store.last_guardrail_audit_event()
        self.assertEqual(audit_event["limit_name"], "timeout_seconds")
        self.assertEqual(audit_event["observed_value"], 31)
        self.assertEqual(audit_event["limit_value"], 30)

    def test_quota_guard_rejects_before_job_creation_and_records_audit_context(self):
        store = self.module.InMemoryRenderJobStore()

        decision = store.submit(
            workspace_id="w-quota",
            document_id="d-quota",
            endpoint="/v2/render",
            actor_id="a-quota",
            idempotency_key_hash="k-quota",
            request_hash="r-quota",
            request_id="req-16",
            quota_remaining=0,
        )

        self.assertEqual(decision.action, "reject")
        self.assertEqual(decision.status_code, 429)
        self.assertEqual(decision.error_code, "ERROR_QUOTA_EXCEEDED")
        self.assertEqual(store.list_jobs(), [])
        audit_event = store.last_guardrail_audit_event()
        self.assertEqual(audit_event["workspace_id"], "w-quota")
        self.assertEqual(audit_event["request_id"], "req-16")
        self.assertEqual(audit_event["reason"], "quota_exceeded")
        self.assertEqual(audit_event["result_code"], 429)


if __name__ == "__main__":
    unittest.main()
