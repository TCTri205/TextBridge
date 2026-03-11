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


class ValidateTaskClosureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        load_module("task_runtime_alignment", ROOT / "scripts" / "task_runtime_alignment.py")
        cls.module = load_module(
            "validate_task_closure",
            ROOT / ".agents" / "skills" / "textbridge-beads-executor" / "scripts" / "validate_task_closure.py",
        )

    def test_parse_issue_from_show_extracts_description_and_comments(self):
        issue = self.module.parse_issue_from_show(
            "\n".join(
                [
                    "✓ TextBridge-urf.9.1.2 · E8-S1-T2: Core Implementation   [● P2 · CLOSED]",
                    "External: E8-S1-T2",
                    "",
                    "DESCRIPTION",
                    "Implementation Metadata:",
                    "- Implementation Class: runtime",
                    "- Runtime Paths Required: packages/config/",
                    "- Allowed Paths: packages/config/, tests/",
                    "- Close Gate: runtime_paths_required",
                    "",
                    "COMMENTS",
                    "  2026-03-10 TCTri",
                    "    Implementation evidence: added packages/config/src/golden-set-mvp.json.",
                ]
            )
        )

        self.assertEqual(issue["external_ref"], "E8-S1-T2")
        self.assertIn("Implementation Metadata:", issue["description"])
        self.assertEqual(len(issue["comments"]), 1)
        self.assertIn("packages/config/src/golden-set-mvp.json", issue["comments"][0]["text"])


if __name__ == "__main__":
    unittest.main()
