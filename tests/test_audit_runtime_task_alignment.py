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


class AuditRuntimeTaskAlignmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        load_module("task_runtime_alignment", ROOT / "scripts" / "task_runtime_alignment.py")
        cls.module = load_module("audit_runtime_task_alignment", ROOT / "scripts" / "audit_runtime_task_alignment.py")

    def test_classify_closed_issue_marks_runtime_missing(self):
        issue = {
            "id": "TextBridge-urf.6.8.2",
            "external_ref": "E5-S8-T2",
            "title": "E5-S8-T2: Core Implementation",
            "status": "closed",
            "comments": [],
        }

        result = self.module.classify_closed_issue(
            issue,
            "abc123",
            ["scripts/lease_fencing_invariants.py", "tests/test_lease_fencing_invariants.py"],
        )

        self.assertEqual(result["issue_kind"], "implementation")
        self.assertEqual(result["mismatch_reason"], "runtime_missing")
        self.assertEqual(result["runtime_paths"], [])
        self.assertEqual(result["paths_source"], "git_diff")

    def test_classify_closed_issue_accepts_runtime_paths(self):
        issue = {
            "id": "TextBridge-urf.4.2.2",
            "external_ref": "E3-S2-T2",
            "title": "E3-S2-T2: Runtime Implementation",
            "status": "closed",
            "comments": [],
        }

        result = self.module.classify_closed_issue(
            issue,
            "def456",
            ["apps/api/src/layout.ts", "tests/test_layout_api.py"],
        )

        self.assertEqual(result["mismatch_reason"], "")
        self.assertEqual(result["runtime_paths"], ["apps/api/src/layout.ts"])
        self.assertEqual(result["actual_class"], "runtime_valid")
        self.assertFalse(result["follow_up_runtime_task_needed"])

    def test_classify_closed_issue_uses_comment_evidence_paths_when_commit_paths_missing(self):
        issue = {
            "id": "TextBridge-urf.2.3.2",
            "external_ref": "E1-S3-T2",
            "title": "E1-S3-T2: Core Implementation",
            "status": "closed",
            "comments": [
                {
                    "text": (
                        "Added .github/workflows/ci-required-checks.yml and "
                        "tests/test_run_checks.py with supporting scripts/run_checks.py updates."
                    )
                }
            ],
        }

        result = self.module.classify_closed_issue(issue, "abc123", [])

        self.assertEqual(result["paths_source"], "issue_comments")
        self.assertEqual(result["actual_class"], "harness_only")
        self.assertEqual(
            result["non_runtime_paths"],
            [
                ".github/workflows/ci-required-checks.yml",
                "scripts/run_checks.py",
                "tests/test_run_checks.py",
            ],
        )

    def test_sanitize_evidence_path_strips_trailing_punctuation(self):
        self.assertEqual(
            self.module.sanitize_evidence_path("docs/00_Documentation_Standards/Contract_Drift_Report.json."),
            "docs/00_Documentation_Standards/Contract_Drift_Report.json",
        )
        self.assertIsNone(self.module.sanitize_evidence_path("docs/."))

    def test_classify_closed_issue_marks_docs_only_correction(self):
        issue = {
            "id": "TextBridge-urf.2.1.2",
            "external_ref": "E1-S1-T2",
            "title": "E1-S1-T2: Core Implementation",
            "status": "closed",
            "comments": [],
        }

        result = self.module.classify_closed_issue(
            issue,
            "abc123",
            ["docs/09_Execution_Governance/Scope_Baseline_Signoff_V21.md"],
        )

        self.assertEqual(result["story"], "E1-S1")
        self.assertEqual(result["actual_class"], "docs_only")
        self.assertEqual(
            result["correction_action"],
            "annotate_closed_task_as_docs_only_and_create_runtime_replacement",
        )
        self.assertTrue(result["follow_up_runtime_task_needed"])

    def test_build_markdown_summary_includes_correction_master(self):
        report = {
            "mode": "history",
            "implementation_tasks_closed": 1,
            "mismatches": 1,
            "rows": [
                {
                    "external_ref": "E5-S8-T2",
                    "story": "E5-S8",
                    "title": "E5-S8-T2: Core Implementation",
                    "issue_kind": "implementation",
                    "actual_class": "harness_only",
                    "correction_action": "annotate_closed_task_as_harness_only_and_create_runtime_replacement",
                    "follow_up_runtime_task_needed": True,
                    "mismatch_reason": "runtime_missing",
                    "priority_bucket": "priority_runtime_epic",
                    "close_commit": "abc123",
                    "paths_source": "issue_comments",
                    "runtime_paths": [],
                    "non_runtime_paths": ["scripts/lease_fencing_invariants.py"],
                    "other_paths": [],
                }
            ],
        }
        report["summary"] = self.module.build_summary(report)

        markdown = self.module.build_markdown_summary(report)

        self.assertIn("# Runtime Task Alignment Audit", markdown)
        self.assertIn("## Correction Master", markdown)
        self.assertIn("`E5-S8-T2`", markdown)
        self.assertIn("`harness_only`", markdown)


if __name__ == "__main__":
    unittest.main()
