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


class SnapshotLifecycleInvariantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module(
            "snapshot_lifecycle_invariants",
            ROOT / "scripts" / "snapshot_lifecycle_invariants.py",
        )

    def test_read_only_mapping_matches_contract(self):
        self.assertFalse(self.module.derive_is_read_only("DRAFT"))
        self.assertTrue(self.module.derive_is_read_only("LOCKED"))
        self.assertTrue(self.module.derive_is_read_only("ARCHIVED"))

    def test_forward_only_transitions_accept_valid_path(self):
        self.module.assert_transition_allowed("DRAFT", "LOCKED")
        self.module.assert_transition_allowed("LOCKED", "ARCHIVED")

    def test_same_state_transition_is_allowed(self):
        self.module.assert_transition_allowed("DRAFT", "DRAFT")
        self.module.assert_transition_allowed("ARCHIVED", "ARCHIVED")

    def test_invalid_transition_is_rejected(self):
        with self.assertRaises(self.module.SnapshotLifecycleError):
            self.module.assert_transition_allowed("DRAFT", "ARCHIVED")
        with self.assertRaises(self.module.SnapshotLifecycleError):
            self.module.assert_transition_allowed("LOCKED", "DRAFT")
        with self.assertRaises(self.module.SnapshotLifecycleError):
            self.module.assert_transition_allowed("ARCHIVED", "LOCKED")

    def test_archived_mutations_are_rejected(self):
        with self.assertRaises(self.module.SnapshotLifecycleError):
            self.module.assert_archived_immutable("ARCHIVED", operation="delete")

    def test_non_archived_mutations_are_allowed(self):
        self.module.assert_archived_immutable("DRAFT", operation="update")
        self.module.assert_archived_immutable("LOCKED", operation="update")

    def test_read_only_sync_check_rejects_mismatch(self):
        with self.assertRaises(self.module.SnapshotLifecycleError):
            self.module.validate_read_only_sync("DRAFT", True)
        with self.assertRaises(self.module.SnapshotLifecycleError):
            self.module.validate_read_only_sync("ARCHIVED", False)

    def test_apply_transition_returns_synced_pair(self):
        status, is_read_only = self.module.apply_status_transition("DRAFT", "LOCKED")
        self.assertEqual(status, "LOCKED")
        self.assertTrue(is_read_only)

    def test_layout_patch_requires_draft_and_base_match(self):
        self.module.assert_layout_patch_allowed(
            "DRAFT", base_snapshot_matches_current=True
        )

        with self.assertRaises(self.module.SnapshotLifecycleError):
            self.module.assert_layout_patch_allowed(
                "LOCKED", base_snapshot_matches_current=True
            )

        with self.assertRaises(self.module.SnapshotLifecycleError):
            self.module.assert_layout_patch_allowed(
                "DRAFT", base_snapshot_matches_current=False
            )

    def test_evaluate_layout_patch_allows_create_when_base_matches(self):
        decision = self.module.evaluate_layout_patch(
            current_status="DRAFT",
            current_snapshot_id="snap_001",
            provided_base_snapshot_id="snap_001",
        )
        self.assertEqual(decision.action, "create")
        self.assertEqual(decision.base_snapshot_id_for_new_draft, "snap_001")
        self.assertIsNone(decision.conflict)

    def test_evaluate_layout_patch_rejects_stale_with_conflict_payload(self):
        decision = self.module.evaluate_layout_patch(
            current_status="DRAFT",
            current_snapshot_id="snap_latest",
            provided_base_snapshot_id="snap_old",
        )
        self.assertEqual(decision.action, "reject")
        self.assertIsNotNone(decision.conflict)
        self.assertEqual(decision.conflict.expected_snapshot_id, "snap_latest")
        self.assertEqual(decision.conflict.provided_base_snapshot_id, "snap_old")
        self.assertEqual(decision.conflict.latest_snapshot_id, "snap_latest")

    def test_evaluate_layout_patch_treats_missing_base_as_conflict(self):
        decision = self.module.evaluate_layout_patch(
            current_status="DRAFT",
            current_snapshot_id="snap_002",
            provided_base_snapshot_id=None,
        )
        self.assertEqual(decision.action, "reject")
        self.assertIsNotNone(decision.conflict)
        self.assertIsNone(decision.conflict.provided_base_snapshot_id)

    def test_evaluate_layout_patch_requires_writable_status(self):
        with self.assertRaises(self.module.SnapshotLifecycleError):
            self.module.evaluate_layout_patch(
                current_status="LOCKED",
                current_snapshot_id="snap_003",
                provided_base_snapshot_id="snap_003",
            )

    def test_evaluate_layout_patch_requires_non_empty_current_snapshot(self):
        with self.assertRaises(self.module.SnapshotLifecycleError):
            self.module.evaluate_layout_patch(
                current_status="DRAFT",
                current_snapshot_id="   ",
                provided_base_snapshot_id="snap_004",
            )

    def test_render_integration_helpers_follow_forward_path(self):
        status, is_read_only = self.module.integrate_render_start("DRAFT")
        self.assertEqual(status, "LOCKED")
        self.assertTrue(is_read_only)

        status, is_read_only = self.module.integrate_render_success("LOCKED")
        self.assertEqual(status, "ARCHIVED")
        self.assertTrue(is_read_only)

        with self.assertRaises(self.module.SnapshotLifecycleError):
            self.module.integrate_render_success("DRAFT")

    def test_unknown_status_is_rejected(self):
        with self.assertRaises(self.module.SnapshotLifecycleError):
            self.module.derive_is_read_only("UNKNOWN")


if __name__ == "__main__":
    unittest.main()
