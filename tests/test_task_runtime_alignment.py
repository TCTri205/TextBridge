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

    def test_alignment_metadata_parses_description_fields(self):
        issue = {
            "title": "E6-S4-T2: Runtime Implementation",
            "external_ref": "E6-S4-T2",
            "description": "\n".join(
                [
                    "Implementation Metadata:",
                    "- Implementation Class: runtime",
                    "- Runtime Paths Required: apps/web/, packages/ui/, packages/contracts/",
                    "- Allowed Paths: apps/web/, packages/ui/, packages/contracts/, tests/, artifacts/",
                    "- Close Gate: runtime_paths_required",
                ]
            ),
        }

        meta = self.module.alignment_metadata_for_issue(issue)

        self.assertEqual(meta.metadata_source, "description")
        self.assertEqual(meta.implementation_class, "runtime")
        self.assertEqual(meta.close_gate, "runtime_paths_required")
        self.assertEqual(meta.runtime_paths_required, ["apps/web/", "packages/ui/", "packages/contracts/"])

    def test_validate_close_eligibility_rejects_runtime_task_without_runtime_paths(self):
        issue = {
            "title": "E7-S6-T2: Core Implementation",
            "external_ref": "E7-S6-T2",
            "description": "\n".join(
                [
                    "Implementation Metadata:",
                    "- Implementation Class: runtime",
                    "- Runtime Paths Required: apps/api/, services/worker-render/, infra/",
                    "- Allowed Paths: apps/api/, services/worker-render/, infra/, tests/, artifacts/",
                    "- Close Gate: runtime_paths_required",
                ]
            ),
        }

        result = self.module.validate_close_eligibility(
            issue,
            ["docs/09_Execution_Governance/E7-S6-T2_Runbook_Pack.md", "tests/test_e7_s6_runbook_invariants.py"],
        )

        self.assertFalse(result.ok)
        self.assertEqual(result.reason, "runtime_owned_paths_missing")
        self.assertFalse(result.runtime_owned_paths_present)

    def test_validate_close_eligibility_accepts_runtime_task_with_runtime_paths(self):
        issue = {
            "title": "E8-S1-T2: Core Implementation",
            "external_ref": "E8-S1-T2",
            "description": "\n".join(
                [
                    "Implementation Metadata:",
                    "- Implementation Class: runtime",
                    "- Runtime Paths Required: packages/config/, infra/",
                    "- Allowed Paths: packages/config/, infra/, tests/, artifacts/",
                    "- Close Gate: runtime_paths_required",
                ]
            ),
        }

        result = self.module.validate_close_eligibility(
            issue,
            ["packages/config/src/golden-set-mvp.json", "tests/test_golden_set_mvp.py"],
        )

        self.assertTrue(result.ok)
        self.assertEqual(result.reason, "none")
        self.assertTrue(result.runtime_owned_paths_present)

    def test_validate_close_eligibility_rejects_runtime_replacement_without_metadata(self):
        issue = {
            "title": "E3-S1 runtime replacement: parse endpoint orchestration under runtime-owned paths",
            "external_ref": "E3-S1",
            "description": "Follow-up runtime replacement without structured metadata block.",
        }

        result = self.module.validate_close_eligibility(issue, ["apps/api/src/main.ts"])

        self.assertFalse(result.ok)
        self.assertEqual(result.reason, "metadata_incomplete_for_close")
        self.assertEqual(result.metadata_source, "fallback_inferred")

    def test_validate_close_eligibility_accepts_runtime_replacement_with_metadata(self):
        issue = {
            "title": "E3-S1 runtime replacement: parse endpoint orchestration under runtime-owned paths",
            "external_ref": "E3-S1",
            "description": "\n".join(
                [
                    "Implementation Metadata:",
                    "- Implementation Class: runtime",
                    "- Runtime Paths Required: apps/api/, packages/contracts/",
                    "- Allowed Paths: apps/api/, packages/contracts/, tests/, artifacts/",
                    "- Close Gate: runtime_paths_required",
                ]
            ),
        }

        result = self.module.validate_close_eligibility(issue, ["apps/api/src/main.ts"])

        self.assertTrue(result.ok)
        self.assertEqual(result.reason, "none")
        self.assertEqual(result.metadata_source, "description")

    def test_validate_close_eligibility_rejects_generic_implementation_without_metadata(self):
        issue = {
            "title": "E7-S5-T2: Core Implementation",
            "external_ref": "E7-S5-T2",
            "description": "Legacy implementation task without alignment metadata block.",
        }

        result = self.module.validate_close_eligibility(issue, ["packages/config/src/observability-pack.json"])

        self.assertFalse(result.ok)
        self.assertEqual(result.reason, "metadata_incomplete_for_close")


if __name__ == "__main__":
    unittest.main()
