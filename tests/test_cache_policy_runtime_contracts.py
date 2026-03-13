import importlib.util
import pathlib
import sys
import unittest
from datetime import datetime, timedelta, timezone


ROOT = pathlib.Path(__file__).resolve().parents[1]
MODULE_PATH = (
    ROOT
    / "services"
    / "worker-render"
    / "src"
    / "textbridge_worker_render"
    / "cache_policy.py"
)


def load_module(module_name: str, file_path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module from {file_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


class CachePolicyRuntimeContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module("runtime_cache_policy", MODULE_PATH)

    def setUp(self):
        self.now = datetime(2026, 3, 10, 9, 0, tzinfo=timezone.utc)

    def make_entry(
        self,
        *,
        workspace_id="ws-alpha",
        snapshot_id="snap-001",
        block_id="block-001",
        render_mode="preview",
        quality_mode="balanced",
        artifact_type="preview",
        algo_version="algo-v1",
        layout_policy_version="layout-v1",
        inpaint_policy_version="inpaint-v1",
        artifact_bytes=120,
        created_at=None,
        expires_at=None,
        last_accessed_at=None,
    ):
        return {
            "workspace_id": workspace_id,
            "snapshot_id": snapshot_id,
            "block_id": block_id,
            "render_mode": render_mode,
            "quality_mode": quality_mode,
            "artifact_type": artifact_type,
            "algo_version": algo_version,
            "layout_policy_version": layout_policy_version,
            "inpaint_policy_version": inpaint_policy_version,
            "artifact_bytes": artifact_bytes,
            "created_at": created_at or self.now - timedelta(hours=4),
            "expires_at": expires_at or self.now + timedelta(hours=24),
            "last_accessed_at": last_accessed_at or self.now - timedelta(hours=1),
        }

    def test_lookup_keeps_workspace_isolation_and_ttl_floor(self):
        decision = self.module.evaluate_cache_lookup(
            self.make_entry(workspace_id="ws-bravo"),
            workspace_id="ws-alpha",
            snapshot_id="snap-001",
            block_id="block-001",
            render_mode="preview",
            quality_mode="balanced",
            artifact_type="preview",
            algo_version="algo-v1",
            layout_policy_version="layout-v1",
            inpaint_policy_version="inpaint-v1",
            now=self.now,
        )
        preview_expiry = self.module.compute_expiry(
            artifact_type="preview",
            now=self.now,
            requested_ttl_hours=1,
        )
        export_expiry = self.module.compute_expiry(
            artifact_type="export",
            now=self.now,
            requested_ttl_hours=12,
        )

        self.assertEqual(decision.status, "bypass")
        self.assertEqual(decision.bypass_reason, "WORKSPACE_ISOLATION_MISMATCH")
        self.assertEqual(
            decision.qualified_cache_key,
            "ws-alpha:snap-001:block-001:preview:balanced:preview:algo-v1",
        )
        self.assertEqual(preview_expiry, self.now + timedelta(hours=24))
        self.assertEqual(export_expiry, self.now + timedelta(hours=72))

    def test_lookup_bypasses_stale_policy_versions(self):
        decision = self.module.evaluate_cache_lookup(
            self.make_entry(layout_policy_version="layout-v1"),
            workspace_id="ws-alpha",
            snapshot_id="snap-001",
            block_id="block-001",
            render_mode="preview",
            quality_mode="balanced",
            artifact_type="preview",
            algo_version="algo-v1",
            layout_policy_version="layout-v2",
            inpaint_policy_version="inpaint-v1",
            now=self.now,
        )

        self.assertEqual(decision.status, "bypass")
        self.assertEqual(decision.bypass_reason, "LAYOUT_POLICY_VERSION_MISMATCH")

    def test_workspace_quota_evicts_only_local_entries_deterministically(self):
        existing = [
            self.make_entry(
                block_id="block-010",
                artifact_bytes=120,
                expires_at=self.now + timedelta(hours=1),
                last_accessed_at=self.now - timedelta(hours=3),
            ),
            self.make_entry(
                block_id="block-020",
                artifact_bytes=120,
                expires_at=self.now + timedelta(hours=2),
                last_accessed_at=self.now - timedelta(hours=2),
            ),
            self.make_entry(
                workspace_id="ws-bravo",
                block_id="block-900",
                artifact_bytes=300,
                expires_at=self.now + timedelta(hours=1),
                last_accessed_at=self.now - timedelta(hours=6),
            ),
        ]

        decision = self.module.plan_cache_write(
            existing,
            workspace_id="ws-alpha",
            snapshot_id="snap-002",
            block_id="block-030",
            render_mode="preview",
            quality_mode="balanced",
            artifact_type="preview",
            algo_version="algo-v1",
            layout_policy_version="layout-v1",
            inpaint_policy_version="inpaint-v1",
            artifact_bytes=160,
            workspace_quota_bytes=300,
            now=self.now,
        )

        self.assertEqual(decision.status, "admit_after_eviction")
        self.assertEqual(
            decision.evicted_cache_keys,
            ("ws-alpha:snap-001:block-010:preview:balanced:preview:algo-v1",),
        )
        self.assertEqual(decision.eviction_count, 1)
        self.assertEqual(decision.workspace_usage_bytes, 280)


if __name__ == "__main__":
    unittest.main()
