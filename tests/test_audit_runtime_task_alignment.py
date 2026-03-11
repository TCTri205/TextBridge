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
        self.assertFalse(result["metadata_enforcement_ready"])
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

    def test_classify_closed_issue_ignores_bulk_commit_runtime_diff_without_issue_evidence(self):
        issue = {
            "id": "TextBridge-urf.3.1.2",
            "external_ref": "E2-S1-T2",
            "title": "E2-S1-T2: Core Implementation",
            "status": "closed",
            "comments": [
                {
                    "text": (
                        "Implementation evidence: added scripts/snapshot_lifecycle_invariants.py "
                        "and tests/test_snapshot_lifecycle_invariants.py."
                    )
                }
            ],
        }

        result = self.module.classify_closed_issue(
            issue,
            "bulk123",
            ["apps/api/src/main.ts", "packages/contracts/src/index.ts"],
            close_transition_count=5,
        )

        self.assertEqual(result["paths_source"], "issue_comments")
        self.assertEqual(result["runtime_paths"], [])
        self.assertEqual(result["actual_class"], "harness_only")
        self.assertEqual(result["mismatch_reason"], "runtime_missing")

    def test_classify_closed_issue_bulk_commit_without_evidence_reports_none(self):
        issue = {
            "id": "TextBridge-urf.3.1.2",
            "external_ref": "E2-S1-T2",
            "title": "E2-S1-T2: Core Implementation",
            "status": "closed",
            "comments": [],
        }

        result = self.module.classify_closed_issue(
            issue,
            "bulk123",
            ["apps/api/src/main.ts"],
            close_transition_count=4,
        )

        self.assertEqual(result["paths_source"], "none")
        self.assertEqual(result["runtime_paths"], [])
        self.assertEqual(result["actual_class"], "backlog_misaligned")
        self.assertEqual(result["mismatch_reason"], "runtime_missing")

    def test_classify_closed_issue_treats_corrected_history_as_non_mismatch(self):
        issue = {
            "id": "TextBridge-urf.3.1.2",
            "external_ref": "E2-S1-T2",
            "title": "E2-S1-T2: Core Implementation",
            "status": "closed",
            "labels": [
                "correction:runtime-alignment",
                "implemented:harness-only",
                "needs:runtime-replacement",
            ],
            "comments": [
                {
                    "text": (
                        "Implementation evidence: added scripts/snapshot_lifecycle_invariants.py "
                        "and tests/test_snapshot_lifecycle_invariants.py."
                    )
                }
            ],
        }

        result = self.module.classify_closed_issue(issue, "bulk123", [], close_transition_count=3)

        self.assertTrue(result["historically_corrected"])
        self.assertEqual(result["actual_class"], "harness_only")
        self.assertEqual(result["mismatch_reason"], "")
        self.assertEqual(result["correction_action"], "already_corrected")
        self.assertFalse(result["follow_up_runtime_task_needed"])

    def test_load_issues_prefers_bd_export_snapshot(self):
        class Result:
            returncode = 0
            stdout = (
                '{"id":"TextBridge-urf.8.6.2","status":"closed","issue_type":"task"}\n'
                '{"id":"TextBridge-urf.9.1.2","status":"closed","issue_type":"task"}\n'
            )

        original = self.module.run_bd
        self.module.run_bd = lambda args: Result()
        try:
            rows, source = self.module.load_issues()
        finally:
            self.module.run_bd = original

        self.assertEqual(source, "bd_export")
        self.assertEqual([row["id"] for row in rows], ["TextBridge-urf.8.6.2", "TextBridge-urf.9.1.2"])

    def test_history_report_keeps_live_db_closed_issue_without_git_close_commit(self):
        issue = {
            "id": "TextBridge-urf.8.6.2",
            "external_ref": "E7-S6-T2",
            "title": "E7-S6-T2: Core Implementation",
            "status": "closed",
            "issue_type": "task",
            "comments": [
                {
                    "text": (
                        "Implementation evidence: added "
                        "docs/09_Execution_Governance/E7-S6-T2_Runbook_Pack.md and "
                        "docs/09_Execution_Governance/E7-S6-T2_Drill_Report_Template.md."
                    )
                }
            ],
        }

        original_load_issues = self.module.load_issues
        original_find_close_commit = self.module.find_close_commit
        self.module.load_issues = lambda: ([issue], "bd_export")
        self.module.find_close_commit = lambda external_ref: None
        try:
            report = self.module.history_report()
        finally:
            self.module.load_issues = original_load_issues
            self.module.find_close_commit = original_find_close_commit

        self.assertEqual(report["issue_source"], "bd_export")
        self.assertEqual(report["implementation_tasks_closed"], 1)
        self.assertEqual(report["mismatches"], 1)
        self.assertEqual(report["rows"][0]["close_commit"], "LIVE_DB")
        self.assertEqual(report["rows"][0]["actual_class"], "docs_only")

    def test_history_report_keeps_closed_issue_without_external_ref(self):
        issue = {
            "id": "TextBridge-dj6",
            "title": "E2-S1 runtime replacement: lifecycle-safe snapshot transitions under runtime-owned paths",
            "status": "closed",
            "issue_type": "task",
            "labels": ["correction:runtime-alignment", "runtime-replacement", "story:E2-S1"],
            "comments": [
                {
                    "text": (
                        "Implemented runtime snapshot lifecycle contract under "
                        "packages/contracts/src/index.ts with focused tests."
                    )
                }
            ],
        }

        original_load_issues = self.module.load_issues
        self.module.load_issues = lambda: ([issue], "issues_jsonl")
        try:
            report = self.module.history_report()
        finally:
            self.module.load_issues = original_load_issues

        self.assertEqual(report["issue_source"], "issues_jsonl")
        self.assertEqual(report["implementation_tasks_closed"], 1)
        self.assertEqual(report["mismatches"], 0)
        self.assertEqual(report["rows"][0]["issue_ref"], "TextBridge-dj6")
        self.assertEqual(report["rows"][0]["story"], "E2-S1")
        self.assertEqual(report["rows"][0]["epic"], "E2")
        self.assertEqual(report["rows"][0]["actual_class"], "runtime_valid")
        self.assertEqual(report["rows"][0]["close_commit"], "LIVE_DB")

    def test_history_report_uses_issue_id_lookup_when_external_ref_missing(self):
        issue = {
            "id": "TextBridge-urf.2.7",
            "title": "E1-S1 runtime replacement: monorepo substrate baseline under runtime-owned paths",
            "status": "closed",
            "issue_type": "task",
            "labels": ["runtime-replacement", "story:E1-S1"],
            "comments": [],
        }

        original_load_issues = self.module.load_issues
        original_find_close_commit_by_issue_id = self.module.find_close_commit_by_issue_id
        original_changed_files_for_commit = self.module.changed_files_for_commit
        original_parse_close_transition_issues = self.module.parse_close_transition_issues
        self.module.load_issues = lambda: ([issue], "issues_jsonl")
        self.module.find_close_commit_by_issue_id = lambda issue_id: "abc123"
        self.module.changed_files_for_commit = lambda commit: ["apps/api/src/main.ts", "packages/config/src/index.ts"]
        self.module.parse_close_transition_issues = lambda commit: [{"id": "TextBridge-urf.2.7", "status": "closed"}]
        try:
            report = self.module.history_report()
        finally:
            self.module.load_issues = original_load_issues
            self.module.find_close_commit_by_issue_id = original_find_close_commit_by_issue_id
            self.module.changed_files_for_commit = original_changed_files_for_commit
            self.module.parse_close_transition_issues = original_parse_close_transition_issues

        self.assertEqual(report["implementation_tasks_closed"], 1)
        self.assertEqual(report["mismatches"], 0)
        self.assertEqual(report["rows"][0]["close_commit"], "abc123")
        self.assertEqual(report["rows"][0]["paths_source"], "git_diff")
        self.assertEqual(report["rows"][0]["actual_class"], "runtime_valid")

    def test_history_report_reconciles_close_before_commit_runtime_exception(self):
        issue = {
            "id": "TextBridge-urf.2.7",
            "title": "E1-S1 runtime replacement: monorepo substrate baseline under runtime-owned paths",
            "status": "closed",
            "issue_type": "task",
            "closed_at": "2026-03-10T15:36:09+07:00",
            "labels": ["runtime-replacement", "story:E1-S1"],
            "comments": [
                {
                    "text": (
                        "Runtime-alignment timing correction on 2026-03-11: the issue was closed at "
                        "2026-03-10 15:36:09 +07:00, but the matching runtime substrate commit landed later "
                        "in 5c1c09de24f623bb9a034b33f2f8b69b5e864c46 at 2026-03-10 15:36:51 +07:00. "
                        "Treat this closed issue as a close-before-commit record that needs reconciliation "
                        "rather than a clean historical close."
                    )
                }
            ],
        }

        original_load_issues = self.module.load_issues
        original_find_close_commit_by_issue_id = self.module.find_close_commit_by_issue_id
        original_changed_files_for_commit = self.module.changed_files_for_commit
        original_parse_close_transition_issues = self.module.parse_close_transition_issues
        original_commit_author_time = self.module.commit_author_time
        self.module.load_issues = lambda: ([issue], "issues_jsonl")
        self.module.find_close_commit_by_issue_id = lambda issue_id: "abc123"
        self.module.changed_files_for_commit = lambda commit: (
            ["scripts/run_checks.py", "tests/test_runtime_substrate_baseline.py"]
            if commit == "abc123"
            else ["apps/api/src/main.ts", "packages/config/src/index.ts"]
        )
        self.module.parse_close_transition_issues = lambda commit: [{"id": "TextBridge-urf.2.7", "status": "closed"}]
        self.module.commit_author_time = lambda commit: (
            "2026-03-10T15:36:51+07:00" if commit == "5c1c09de24f623bb9a034b33f2f8b69b5e864c46" else "2026-03-10T15:36:00+07:00"
        )
        try:
            report = self.module.history_report()
        finally:
            self.module.load_issues = original_load_issues
            self.module.find_close_commit_by_issue_id = original_find_close_commit_by_issue_id
            self.module.changed_files_for_commit = original_changed_files_for_commit
            self.module.parse_close_transition_issues = original_parse_close_transition_issues
            self.module.commit_author_time = original_commit_author_time

        row = report["rows"][0]
        self.assertEqual(report["implementation_tasks_closed"], 1)
        self.assertEqual(report["mismatches"], 0)
        self.assertEqual(row["close_commit"], "abc123")
        self.assertEqual(row["paths_source"], "canonical_runtime_commit")
        self.assertEqual(row["actual_class"], "runtime_valid")
        self.assertEqual(row["correction_action"], "historical_exception_reconciled")
        self.assertEqual(row["historical_exception_reason"], "close_before_commit_reconciled")
        self.assertEqual(row["historical_exception_commit"], "5c1c09de24f623bb9a034b33f2f8b69b5e864c46")

    def test_sanitize_evidence_path_strips_trailing_punctuation(self):
        self.assertEqual(
            self.module.sanitize_evidence_path("docs/00_Documentation_Standards/Contract_Drift_Report.json."),
            "docs/00_Documentation_Standards/Contract_Drift_Report.json",
        )
        self.assertIsNone(self.module.sanitize_evidence_path("docs/."))
        self.assertIsNone(self.module.sanitize_evidence_path("infra/"))
        self.assertIsNone(self.module.sanitize_evidence_path("apps/"))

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
                    "issue_ref": "E5-S8-T2",
                    "story": "E5-S8",
                    "title": "E5-S8-T2: Core Implementation",
                    "issue_kind": "implementation",
                    "metadata_enforcement_ready": False,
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
                    "historical_exception_reason": "",
                    "historical_exception_commit": None,
                }
            ],
        }
        report["summary"] = self.module.build_summary(report)

        markdown = self.module.build_markdown_summary(report)

        self.assertIn("# Runtime Task Alignment Audit", markdown)
        self.assertIn("## Correction Master", markdown)
        self.assertIn("## Historical Exceptions", markdown)
        self.assertIn("Metadata enforcement ready", markdown)
        self.assertIn("`E5-S8-T2`", markdown)
        self.assertIn("`harness_only`", markdown)


if __name__ == "__main__":
    unittest.main()
