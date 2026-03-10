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


class TaskRuntimeAlignmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module("task_runtime_alignment", ROOT / "scripts" / "task_runtime_alignment.py")

    def test_classify_paths_detects_runtime_and_non_runtime(self):
        classified = self.module.classify_paths(
            [
                "apps/api/src/main.ts",
                "services/worker-render/src/textbridge_worker_render/__init__.py",
                "docs/implement_plan.md",
                "tests/test_render_job_invariants.py",
            ]
        )

        self.assertEqual(
            classified.runtime_paths,
            [
                "apps/api/src/main.ts",
                "services/worker-render/src/textbridge_worker_render/__init__.py",
            ],
        )
        self.assertEqual(
            classified.non_runtime_paths,
            [
                "docs/implement_plan.md",
                "tests/test_render_job_invariants.py",
            ],
        )
        self.assertEqual(classified.other_paths, [])

    def test_default_runtime_targets_for_frontend_epic(self):
        self.assertEqual(
            self.module.default_runtime_targets("E6"),
            ["apps/web/", "packages/ui/", "packages/contracts/"],
        )

    def test_runtime_replacement_title_is_treated_as_implementation(self):
        self.assertEqual(
            self.module.infer_issue_kind(
                "E1-S1 runtime replacement: monorepo substrate baseline under runtime-owned paths"
            ),
            "implementation",
        )


if __name__ == "__main__":
    unittest.main()
