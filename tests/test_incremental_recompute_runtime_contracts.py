import importlib.util
import pathlib
import sys
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
MODULE_PATH = (
    ROOT
    / "services"
    / "worker-render"
    / "src"
    / "textbridge_worker_render"
    / "incremental_recompute.py"
)


def load_module(module_name: str, file_path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module from {file_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


class IncrementalRecomputeRuntimeContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module("runtime_incremental_recompute", MODULE_PATH)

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

    def test_reason_priority_and_cache_keys_remain_deterministic(self):
        plan = self.module.plan_incremental_recompute(
            self.make_blocks(),
            edited_block_id="block_010",
            new_polygon=[
                {"x": 0, "y": 0},
                {"x": 20, "y": 0},
                {"x": 20, "y": 10},
                {"x": 0, "y": 10},
            ],
            snapshot_id="snap-4",
            render_mode="export",
            quality_mode="high",
            artifact_type="stage4-render",
            algo_version="algo-v4",
            changed_fields=("newText", "styleOverrides"),
            policy_version_mismatch_block_ids=("block_020",),
        )

        self.assertEqual(
            plan.invalidated_block_ids,
            ("block_010", "block_015", "block_020"),
        )
        self.assertEqual(plan.decisions[0].selected_reason, "SELF_EDIT")
        self.assertEqual(plan.decisions[-1].selected_reason, "POLICY_VERSION_MISMATCH")
        self.assertEqual(
            plan.decisions[0].cache_key,
            "snap-4:block_010:export:high:stage4-render:algo-v4",
        )
        self.assertEqual(
            plan.decisions[-1].cache_key,
            "snap-4:block_020:export:high:stage4-render:algo-v4",
        )

    def test_unknown_policy_version_mismatch_block_raises(self):
        with self.assertRaisesRegex(
            self.module.IncrementalRecomputeError,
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
