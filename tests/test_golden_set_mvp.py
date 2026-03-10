import copy
import importlib.util
import json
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


class GoldenSetMvpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module(
            "golden_set_mvp",
            ROOT / "scripts" / "golden_set_mvp.py",
        )
        cls.manifest_path = ROOT / "packages" / "config" / "src" / "golden-set-mvp.json"

    def load_manifest(self):
        return json.loads(self.manifest_path.read_text(encoding="utf-8"))

    def test_repo_manifest_matches_mvp_minimum(self):
        manifest = self.load_manifest()

        self.assertEqual(manifest["requiredDomains"], {"UI": 20, "MANGA": 20})
        self.assertEqual(len(manifest["boundaryFixtures"]), 10)

    def test_repo_manifest_passes_integrity_validation(self):
        report = self.module.evaluate_manifest_integrity(self.load_manifest())

        self.assertTrue(report["summary"]["ready"])
        self.assertTrue(report["checks"]["labelDrift"]["ok"])
        self.assertTrue(report["checks"]["domainBalance"]["ok"])
        self.assertTrue(report["checks"]["freshness"]["ok"])
        self.assertTrue(report["checks"]["boundaryFixtures"]["ok"])

    def test_domain_balance_violation_is_reported(self):
        manifest = self.load_manifest()
        manifest["domains"][0]["pageIds"].pop()

        report = self.module.evaluate_manifest_integrity(manifest)

        self.assertFalse(report["checks"]["domainBalance"]["ok"])
        self.assertIn("UI: expected 20 pages, found 19", report["checks"]["domainBalance"]["violations"])

    def test_label_drift_violation_is_reported(self):
        manifest = self.load_manifest()
        manifest["domains"][1]["label"] = "UI"
        manifest["domains"][1]["pageIds"][0] = "ui-rogue-001"

        report = self.module.evaluate_manifest_integrity(manifest)

        self.assertFalse(report["checks"]["labelDrift"]["ok"])
        self.assertTrue(
            any("MANGA: label 'UI' does not match domain" == item for item in report["checks"]["labelDrift"]["violations"])
        )
        self.assertTrue(
            any("MANGA: pageIds use wrong prefix" in item for item in report["checks"]["labelDrift"]["violations"])
        )

    def test_freshness_violation_is_reported(self):
        manifest = self.load_manifest()
        stale_manifest = copy.deepcopy(manifest)
        stale_manifest["domains"][0]["collectedAt"] = "2025-10-01"

        report = self.module.evaluate_manifest_integrity(stale_manifest)

        self.assertFalse(report["checks"]["freshness"]["ok"])
        self.assertIn("UI: collectedAt age 160 exceeds maxAgeDays 90", report["checks"]["freshness"]["violations"])

    def test_boundary_fixture_coverage_violation_is_reported(self):
        manifest = copy.deepcopy(self.load_manifest())
        manifest["boundaryFixtures"] = manifest["boundaryFixtures"][:8]

        report = self.module.evaluate_manifest_integrity(manifest)

        self.assertFalse(report["checks"]["boundaryFixtures"]["ok"])
        self.assertIn(
            "boundaryFixtures: expected at least 10 entries, found 8",
            report["checks"]["boundaryFixtures"]["violations"],
        )


if __name__ == "__main__":
    unittest.main()
