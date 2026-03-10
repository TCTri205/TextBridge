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


class GenerateBeadsSubtasksTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        load_module("task_runtime_alignment", ROOT / "scripts" / "task_runtime_alignment.py")
        cls.module = load_module("generate_beads_subtasks", ROOT / "scripts" / "generate_beads_subtasks.py")

    def test_runtime_story_impl_task_includes_runtime_metadata(self):
        story = self.module.Story(
            story_id="E6-S4",
            title="Render CTA states theo active job semantics + polling cadence",
            epic="E6",
            sp=5,
            sprint="S6",
            gate="UI correctness",
            evidence="Focused FE verification",
        )

        subtasks = self.module.build_subtask_specs(
            story=story,
            count=3,
            required_reads=["docs/implement_plan.md"],
            optional_reads=["docs/06_Frontend_Design/Component_Architecture.md"],
            no_touch="Files outside story scope",
            required_outputs="Implementation diff + tests",
            verification="Run focused unit/integration tests",
            done_evidence="Implementation evidence linked in issue",
            story_blocked_by=[],
        )

        impl_task = subtasks[1]
        self.assertIn("Implementation Class: runtime", impl_task["description"])
        self.assertIn("Runtime Paths Required: apps/web/, packages/ui/, packages/contracts/", impl_task["description"])
        self.assertIn("Close Gate: runtime_paths_required", impl_task["description"])
        self.assertIn("Runtime Implementation", impl_task["title"])


if __name__ == "__main__":
    unittest.main()
