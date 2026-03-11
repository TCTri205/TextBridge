from __future__ import annotations

import sys
import unittest

from scripts.e8_s2_tier1_harness import (
    DEFAULT_RELEASE_TAG,
    REQUIRED_SUITE_IDS,
    ROOT,
    build_story_plan,
    run_suites,
    select_suites,
    validate_story_plan,
)


class E8S2Tier1HarnessTests(unittest.TestCase):
    def test_story_plan_covers_required_suites_and_artifacts(self) -> None:
        plan = build_story_plan(DEFAULT_RELEASE_TAG)

        self.assertEqual(
            [suite["suiteId"] for suite in plan["suites"]],
            list(REQUIRED_SUITE_IDS),
        )
        self.assertEqual(
            plan["artifacts"]["tier1_summary"],
            "artifacts/rc/_release_tag_/qa/tier1_summary.md",
        )
        self.assertEqual(
            plan["artifacts"]["determinism_report"],
            "artifacts/rc/_release_tag_/ai/determinism_report.md",
        )
        self.assertEqual(
            plan["artifacts"]["manifest_audit"],
            "artifacts/rc/_release_tag_/ai/manifest_audit.md",
        )
        self.assertEqual(
            plan["artifacts"]["memory_pressure_report"],
            "artifacts/rc/_release_tag_/qa/memory_pressure_report.md",
        )
        self.assertEqual(plan["boundary"]["capacityDeferredTo"], "E8-S3")

    def test_validation_passes_for_repo_state(self) -> None:
        self.assertEqual(validate_story_plan(), [])

    def test_select_suites_rejects_unknown_suite_id(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unknown suite id"):
            select_suites(["not-a-suite"])

    def test_run_summary_builds_pytest_commands_without_executing(self) -> None:
        summary = run_suites(
            selected_suite_ids=["memory_pressure", "snapshot_conflict"],
            execute=False,
        )

        self.assertTrue(summary["ok"])
        self.assertFalse(summary["executed"])
        self.assertEqual(
            summary["selectedSuites"],
            ["memory_pressure", "snapshot_conflict"],
        )
        self.assertEqual(summary["failures"], [])
        first_command = summary["commands"][0]["command"]
        self.assertEqual(first_command[:3], [sys.executable, "-m", "pytest"])
        self.assertIn("tests/test_render_worker_memory_pressure.py", first_command)
        self.assertIn(
            "tests/test_snapshot_lifecycle_invariants.py",
            summary["commands"][1]["command"],
        )

    def test_every_suite_references_existing_test_files(self) -> None:
        plan = build_story_plan(DEFAULT_RELEASE_TAG)

        for suite in plan["suites"]:
            for relative_path in suite["testFiles"]:
                with self.subTest(suite=suite["suiteId"], path=relative_path):
                    self.assertTrue((ROOT / relative_path).is_file())


if __name__ == "__main__":
    unittest.main()
