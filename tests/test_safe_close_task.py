import importlib.util
import pathlib
import sys
import unittest
from unittest import mock


ROOT = pathlib.Path(__file__).resolve().parents[1]


def load_module(module_name: str, file_path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module from {file_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


class SafeCloseTaskTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        load_module("task_runtime_alignment", ROOT / "scripts" / "task_runtime_alignment.py")
        load_module(
            "validate_task_closure",
            ROOT / ".agents" / "skills" / "textbridge-beads-executor" / "scripts" / "validate_task_closure.py",
        )
        cls.module = load_module(
            "safe_close_task",
            ROOT / ".agents" / "skills" / "textbridge-beads-executor" / "scripts" / "safe_close_task.py",
        )

    def test_safe_close_stops_before_bd_close_when_validation_fails(self):
        validation = mock.Mock(
            ok=False,
            reason="runtime_owned_paths_missing",
            close_gate="runtime_paths_required",
            metadata_source="description",
            metadata_complete=True,
            runtime_owned_paths_present=False,
            detected_paths=["tests/test_only.py"],
            suggested_action="implement_runtime_owned_diff_or_reclassify_task",
        )
        calls = []

        with mock.patch.object(self.module, "load_issue", return_value={"id": "TextBridge-test.1.1.1"}), \
            mock.patch.object(self.module, "changed_files_from_git", return_value=["tests/test_only.py"]), \
            mock.patch.object(self.module, "validate_close_eligibility", return_value=validation), \
            mock.patch.object(self.module, "run_cmd", side_effect=lambda *args, **kwargs: calls.append(args) or mock.Mock(returncode=0, stdout="", stderr="")), \
            mock.patch.object(self.module, "_run_python_script", side_effect=lambda *args, **kwargs: calls.append(("python", args)) or mock.Mock(returncode=0, stdout="", stderr="")), \
            mock.patch.object(sys, "argv", ["safe_close_task.py", "--issue-id", "TextBridge-test.1.1.1", "--json"]):
            rc = self.module.main()

        self.assertEqual(rc, 1)
        self.assertEqual(calls, [])

    def test_safe_close_runs_close_then_memory_pipeline_when_validation_passes(self):
        validation = mock.Mock(
            ok=True,
            reason="none",
            close_gate="runtime_paths_required",
            metadata_source="description",
            metadata_complete=True,
            runtime_owned_paths_present=True,
            detected_paths=["apps/api/src/main.ts"],
            suggested_action="close_allowed",
        )
        run_cmd_calls = []
        run_py_calls = []

        def fake_run_cmd(args, cwd):
            run_cmd_calls.append(args)
            return mock.Mock(returncode=0, stdout="ok", stderr="")

        def fake_run_py(name, script_args):
            run_py_calls.append((name, script_args))
            return mock.Mock(returncode=0, stdout="ok", stderr="")

        with mock.patch.object(self.module, "load_issue", return_value={"id": "TextBridge-test.1.1.1", "title": "Task title"}), \
            mock.patch.object(self.module, "changed_files_from_git", return_value=["apps/api/src/main.ts"]), \
            mock.patch.object(self.module, "validate_close_eligibility", return_value=validation), \
            mock.patch.object(self.module, "run_cmd", side_effect=fake_run_cmd), \
            mock.patch.object(self.module, "_run_python_script", side_effect=fake_run_py), \
            mock.patch.object(sys, "argv", ["safe_close_task.py", "--issue-id", "TextBridge-test.1.1.1", "--json"]):
            rc = self.module.main()

        self.assertEqual(rc, 0)
        self.assertEqual(run_cmd_calls[0][:4], ["bd", "--no-daemon", "close", "TextBridge-test.1.1.1"])
        self.assertEqual([name for name, _ in run_py_calls], ["append_task.py", "refresh_head.py", "validate_memory.py"])


if __name__ == "__main__":
    unittest.main()
