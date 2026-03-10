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


class FixtureGovernanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module(
            "fixture_governance",
            ROOT / "scripts" / "fixture_governance.py",
        )

    def make_record(
        self,
        *,
        fixture_id: str = "ui-dialog-001",
        candidate_revision: str = "r2",
        baseline_revision: str = "r1",
        review_status: str = "approved",
        rationale: str = "Provider baseline refreshed after reviewed golden diff.",
        provider_model_version: str = "ocr-2026-03",
        provider_payload_version: str = "2026-03-01",
        layout_policy_version: str = "layout-v2",
    ):
        return {
            "fixtureId": fixture_id,
            "suite": "determinism-ui",
            "status": "active",
            "reviewStatus": review_status,
            "owner": "ai-lead",
            "changeRationale": rationale,
            "baselineRevision": baseline_revision,
            "candidateRevision": candidate_revision,
            "deterministicManifest": {
                "provider": "external-ocr",
                "providerModelVersion": provider_model_version,
                "providerPayloadVersion": provider_payload_version,
                "adapterVersion": "adapter-v1",
                "layoutPolicyVersion": layout_policy_version,
                "inpaintPolicyVersion": "inpaint-v1",
                "algoVersion": "algo-v1",
                "renderPolicyVersion": "render-v1",
                "domainProfile": "UI",
                "runtimeFingerprint": "linux-x86_64:cpu-8gb:libhash-123",
            },
        }

    def test_manifest_completeness_is_required(self):
        record = self.make_record()
        del record["deterministicManifest"]["providerPayloadVersion"]

        with self.assertRaises(self.module.FixtureGovernanceError) as ctx:
            self.module.normalize_fixture_record(record)

        self.assertIn("providerPayloadVersion must be a string", str(ctx.exception))

    def test_provider_version_change_without_approval_is_regression_signal(self):
        baseline = self.make_record(
            candidate_revision="r1",
            baseline_revision="r1",
            provider_model_version="ocr-2026-02",
            provider_payload_version="2026-02-01",
        )
        candidate = self.make_record(
            review_status="pending",
            rationale="Pending review",
            provider_model_version="ocr-2026-03",
            provider_payload_version="2026-03-01",
        )

        assessment = self.module.assess_fixture_update(baseline, candidate)

        self.assertTrue(assessment["reviewRequired"])
        self.assertFalse(assessment["expectedRebaseline"])
        self.assertTrue(assessment["regressionSignal"])
        self.assertEqual(
            assessment["providerVersionChanges"],
            ["providerModelVersion", "providerPayloadVersion"],
        )
        self.assertEqual(
            assessment["providerTrendAlert"]["severity"],
            "critical",
        )

    def test_reviewed_rebaseline_is_not_regression_signal(self):
        baseline = self.make_record(candidate_revision="r1", baseline_revision="r1")
        candidate = self.make_record(layout_policy_version="layout-v3")

        assessment = self.module.assess_fixture_update(baseline, candidate)

        self.assertTrue(assessment["reviewRequired"])
        self.assertTrue(assessment["expectedRebaseline"])
        self.assertFalse(assessment["regressionSignal"])
        self.assertEqual(assessment["policyVersionChanges"], ["layoutPolicyVersion"])
        self.assertIsNone(assessment["providerTrendAlert"])

    def test_report_summarizes_inventory_and_alerts(self):
        records = [
            self.make_record(
                candidate_revision="r1",
                baseline_revision="r1",
                provider_model_version="ocr-2026-02",
                provider_payload_version="2026-02-01",
            ),
            self.make_record(
                candidate_revision="r2",
                baseline_revision="r1",
                review_status="pending",
                rationale="Provider output changed; review not complete.",
                provider_model_version="ocr-2026-03",
                provider_payload_version="2026-03-01",
            ),
            self.make_record(
                fixture_id="manga-panel-009",
                candidate_revision="r1",
                baseline_revision="r1",
                provider_model_version="ocr-2026-03",
                provider_payload_version="2026-03-01",
            ),
        ]

        report = self.module.build_fixture_governance_report(records)

        self.assertEqual(report["summary"]["fixtureCount"], 2)
        self.assertEqual(report["summary"]["reviewRequiredCount"], 1)
        self.assertEqual(report["summary"]["regressionSignalCount"], 1)
        self.assertEqual(report["summary"]["providerTrendAlertCount"], 1)
        self.assertEqual(report["providerTrendAlerts"][0]["fixtureId"], "ui-dialog-001")


if __name__ == "__main__":
    unittest.main()
