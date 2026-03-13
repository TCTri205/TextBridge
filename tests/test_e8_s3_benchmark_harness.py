from __future__ import annotations

import sys
import unittest

from scripts.e8_s3_benchmark_harness import (
    DEFAULT_RELEASE_TAG,
    REQUIRED_SUITE_IDS,
    ROOT,
    build_story_plan,
    run_suites,
    validate_story_plan,
)


class E8S3BenchmarkHarnessTests(unittest.TestCase):
    def test_story_plan_covers_required_suites_and_artifacts(self) -> None:
        plan = build_story_plan(DEFAULT_RELEASE_TAG)

        self.assertEqual(
            [suite["suiteId"] for suite in plan["suites"]],
            list(REQUIRED_SUITE_IDS),
        )
        self.assertEqual(
            plan["artifacts"]["benchmark_report"],
            "artifacts/rc/_release_tag_/perf/benchmark_report_8gb.md",
        )
        self.assertEqual(
            plan["artifacts"]["api_capacity_report"],
            "artifacts/rc/_release_tag_/perf/api_capacity_report.md",
        )
        self.assertEqual(
            plan["artifacts"]["e2e_capacity_report"],
            "artifacts/rc/_release_tag_/perf/e2e_capacity_report.md",
        )

    def test_validation_passes_for_repo_state(self) -> None:
        self.assertEqual(validate_story_plan(), [])

    def test_run_summary_builds_pytest_commands_without_executing(self) -> None:
        summary = run_suites(
            selected_suite_ids=["capacity_queue_g09", "stage_budget_g08"],
            execute=False,
        )

        self.assertTrue(summary["ok"])
        self.assertFalse(summary["executed"])
        self.assertEqual(
            summary["selectedSuites"],
            ["capacity_queue_g09", "stage_budget_g08"],
        )
        self.assertEqual(summary["failures"], [])
        first_command = summary["commands"][0]["command"]
        self.assertEqual(first_command[:3], [sys.executable, "-m", "pytest"])
        self.assertIn("tests/test_job_status_runtime_contracts.py", first_command)
        self.assertIn("tests/test_job_status_invariants.py", first_command)
        self.assertIn("tests/test_stage3_inpaint_invariants.py", summary["commands"][1]["command"])

    def test_every_suite_references_existing_test_files(self) -> None:
        plan = build_story_plan(DEFAULT_RELEASE_TAG)
        for suite in plan["suites"]:
            for relative_path in suite["testFiles"]:
                with self.subTest(suite=suite["suiteId"], path=relative_path):
                    self.assertTrue((ROOT / relative_path).is_file())


if __name__ == "__main__":
    unittest.main()
