import importlib.util
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]


def load_module(module_name: str, file_path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module from {file_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class RunChecksTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module("run_checks", ROOT / "scripts" / "run_checks.py")

    def test_build_checkers_preflight_excludes_formatter(self):
        args = type("Args", (), {"profile": "preflight", "fix": False, "rc_tag": None, "directory": "docs"})
        checkers = self.module.build_checkers(args, ROOT / "scripts")
        by_name = {path.name: script_args for path, script_args in checkers}
        script_names = list(by_name)

        self.assertNotIn("format_markdown.py", script_names)
        self.assertIn("check_docs_consistency.py", script_names)
        self.assertIn("check_contract_drift.py", script_names)
        self.assertIn("audit_runtime_task_alignment.py", script_names)
        self.assertEqual(
            by_name["audit_runtime_task_alignment.py"],
            [
                "--strict",
                "--output-json",
                "artifacts/ci/runtime_task_alignment_report.json",
                "--output-md",
                "artifacts/ci/runtime_task_alignment_report.md",
            ],
        )
        self.assertEqual(by_name["audit_sprint_mix.py"], ["--profile", "solo-current"])

    def test_build_checkers_full_includes_formatter_check_mode(self):
        args = type("Args", (), {"profile": "full", "fix": False, "rc_tag": None, "directory": "docs"})
        checkers = self.module.build_checkers(args, ROOT / "scripts")
        by_name = {path.name: script_args for path, script_args in checkers}

        self.assertIn("format_markdown.py", by_name)
        self.assertEqual(by_name["format_markdown.py"], ["--check", "docs"])


if __name__ == "__main__":
    unittest.main()
