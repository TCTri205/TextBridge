import copy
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


class IncrementalRecomputeInvariantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module(
            "incremental_recompute_invariants",
            ROOT / "scripts" / "incremental_recompute_invariants.py",
        )

    def make_blocks(self):
        return [
            {
                "id": "block_020",
                "page": 0,
                "blockType": "TEXT",
                "polygon": [
                    {"x": 24, "y": 0},
                    {"x": 34, "y": 0},
                    {"x": 34, "y": 10},
                    {"x": 24, "y": 10},
                ],
            },
            {
                "id": "block_010",
                "page": 0,
                "blockType": "TEXT",
                "polygon": [
                    {"x": 0, "y": 0},
                    {"x": 10, "y": 0},
                    {"x": 10, "y": 10},
                    {"x": 0, "y": 10},
                ],
            },
            {
                "id": "block_030",
                "page": 1,
                "blockType": "TEXT",
                "polygon": [
                    {"x": 0, "y": 0},
                    {"x": 10, "y": 0},
                    {"x": 10, "y": 10},
                    {"x": 0, "y": 10},
                ],
            },
            {
                "id": "block_015",
                "page": 0,
                "blockType": "TEXT",
                "polygon": [
                    {"x": 12, "y": 0},
                    {"x": 22, "y": 0},
                    {"x": 22, "y": 10},
                    {"x": 12, "y": 10},
                ],
            },
        ]

    def test_small_edit_reruns_only_edited_block_and_same_page_neighbors(self):
        plan = self.module.plan_incremental_recompute(
            self.make_blocks(),
            edited_block_id="block_010",
            new_polygon=[
                {"x": 0, "y": 0},
                {"x": 15, "y": 0},
                {"x": 15, "y": 10},
                {"x": 0, "y": 10},
            ],
            snapshot_id="snap-1",
            render_mode="preview",
            quality_mode="balanced",
            artifact_type="stage3-mask",
            algo_version="algo-v1",
        )

        self.assertEqual(plan.rerun_scope, "block-level")
        self.assertEqual(plan.invalidated_block_ids, ("block_010", "block_015"))
        self.assertEqual(plan.decisions[0].selected_reason, "SELF_EDIT")
        self.assertEqual(plan.decisions[1].selected_reason, "NEIGHBOR_OVERLAP")
        self.assertNotIn("block_020", plan.invalidated_block_ids)
        self.assertNotIn("block_030", plan.invalidated_block_ids)

    def test_neighbor_boundary_keeps_threshold_strictly_greater_than_point_fifteen(self):
        blocks = [
            {
                "id": "block_001",
                "page": 0,
                "blockType": "TEXT",
                "polygon": [
                    {"x": 0, "y": 0},
                    {"x": 10, "y": 0},
                    {"x": 10, "y": 10},
                    {"x": 0, "y": 10},
                ],
            },
            {
                "id": "block_002",
                "page": 0,
                "blockType": "TEXT",
                "polygon": [
                    {"x": 10, "y": 0},
                    {"x": 20, "y": 0},
                    {"x": 20, "y": 10},
                    {"x": 10, "y": 10},
                ],
            },
        ]

        threshold_plan = self.module.plan_incremental_recompute(
            blocks,
            edited_block_id="block_001",
            new_polygon=[
                {"x": 0, "y": 0},
                {"x": 11.5, "y": 0},
                {"x": 11.5, "y": 10},
                {"x": 0, "y": 10},
            ],
            snapshot_id="snap-2",
            render_mode="preview",
            quality_mode="balanced",
            artifact_type="stage3-mask",
            algo_version="algo-v1",
        )
        self.assertEqual(threshold_plan.invalidated_block_ids, ("block_001",))

        above_threshold_plan = self.module.plan_incremental_recompute(
            blocks,
            edited_block_id="block_001",
            new_polygon=[
                {"x": 0, "y": 0},
                {"x": 11.6, "y": 0},
                {"x": 11.6, "y": 10},
                {"x": 0, "y": 10},
            ],
            snapshot_id="snap-2",
            render_mode="preview",
            quality_mode="balanced",
            artifact_type="stage3-mask",
            algo_version="algo-v1",
        )
        self.assertEqual(
            above_threshold_plan.invalidated_block_ids,
            ("block_001", "block_002"),
        )

    def test_reason_priority_prefers_self_edit_before_policy_mismatch(self):
        plan = self.module.plan_incremental_recompute(
            self.make_blocks(),
            edited_block_id="block_010",
            new_polygon=[
                {"x": 0, "y": 0},
                {"x": 16, "y": 0},
                {"x": 16, "y": 10},
                {"x": 0, "y": 10},
            ],
            snapshot_id="snap-3",
            render_mode="export",
            quality_mode="high",
            artifact_type="stage4-render",
            algo_version="algo-v2",
            changed_fields=("newText", "styleOverrides"),
            policy_version_mismatch_block_ids=("block_010", "block_015"),
        )

        decision_by_block = {decision.block_id: decision for decision in plan.decisions}
        self.assertEqual(
            decision_by_block["block_010"].reasons,
            ("SELF_EDIT", "POLICY_VERSION_MISMATCH"),
        )
        self.assertEqual(decision_by_block["block_010"].selected_reason, "SELF_EDIT")
        self.assertEqual(
            decision_by_block["block_015"].reasons,
            ("NEIGHBOR_OVERLAP", "POLICY_VERSION_MISMATCH"),
        )
        self.assertEqual(
            decision_by_block["block_015"].selected_reason, "NEIGHBOR_OVERLAP"
        )

    def test_invalidated_blocks_are_sorted_by_block_id_and_cache_keys_are_canonical(self):
        plan = self.module.plan_incremental_recompute(
            self.make_blocks(),
            edited_block_id="block_010",
            new_polygon=[
                {"x": 0, "y": 0},
                {"x": 30, "y": 0},
                {"x": 30, "y": 10},
                {"x": 0, "y": 10},
            ],
            snapshot_id="snap-4",
            render_mode="preview",
            quality_mode="balanced",
            artifact_type="stage3-mask",
            algo_version="algo-v4",
            policy_version_mismatch_block_ids=("block_020",),
        )

        self.assertEqual(
            plan.invalidated_block_ids,
            ("block_010", "block_015", "block_020"),
        )
        self.assertEqual(
            plan.decisions[0].cache_key,
            "snap-4:block_010:preview:balanced:stage3-mask:algo-v4",
        )
        self.assertEqual(
            plan.decisions[-1].cache_key,
            "snap-4:block_020:preview:balanced:stage3-mask:algo-v4",
        )

    def test_same_input_replays_identically(self):
        blocks = self.make_blocks()

        first = self.module.plan_incremental_recompute(
            copy.deepcopy(blocks),
            edited_block_id="block_010",
            new_polygon=[
                {"x": 0, "y": 0},
                {"x": 15, "y": 0},
                {"x": 15, "y": 10},
                {"x": 0, "y": 10},
            ],
            snapshot_id="snap-5",
            render_mode="preview",
            quality_mode="balanced",
            artifact_type="stage3-mask",
            algo_version="algo-v1",
        )
        second = self.module.plan_incremental_recompute(
            copy.deepcopy(blocks),
            edited_block_id="block_010",
            new_polygon=[
                {"x": 0, "y": 0},
                {"x": 15, "y": 0},
                {"x": 15, "y": 10},
                {"x": 0, "y": 10},
            ],
            snapshot_id="snap-5",
            render_mode="preview",
            quality_mode="balanced",
            artifact_type="stage3-mask",
            algo_version="algo-v1",
        )

        self.assertEqual(first.to_payload(), second.to_payload())

    def test_policy_version_mismatch_ids_must_reference_known_blocks(self):
        with self.assertRaisesRegex(
            self.module.IncrementalRecomputeInvariantError,
            "known blocks",
        ):
            self.module.plan_incremental_recompute(
                self.make_blocks(),
                edited_block_id="block_010",
                new_polygon=[
                    {"x": 0, "y": 0},
                    {"x": 15, "y": 0},
                    {"x": 15, "y": 10},
                    {"x": 0, "y": 10},
                ],
                snapshot_id="snap-6",
                render_mode="preview",
                quality_mode="balanced",
                artifact_type="stage3-mask",
                algo_version="algo-v1",
                policy_version_mismatch_block_ids=("block_999",),
            )


if __name__ == "__main__":
    unittest.main()
