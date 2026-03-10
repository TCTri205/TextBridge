import importlib.util
import json
import pathlib
import sys
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
OBSERVABILITY_PACK_PATH = ROOT / "packages" / "config" / "src" / "observability-pack.json"
ALERT_CONFIG_PATH = ROOT / "artifacts" / "rc" / "_release_tag_" / "ops" / "e7-s5-t3_alert_config.json"
VALIDATOR_PATH = ROOT / "scripts" / "observability_pack_invariants.py"
PARSE_MAIN_PATH = (
    ROOT / "services" / "worker-parse" / "src" / "textbridge_worker_parse" / "main.py"
)
RENDER_MAIN_PATH = (
    ROOT / "services" / "worker-render" / "src" / "textbridge_worker_render" / "main.py"
)
API_MAIN_PATH = ROOT / "apps" / "api" / "src" / "main.ts"


def load_module(path: pathlib.Path, module_name: str):
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


class ObservabilityPackInvariantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = json.loads(OBSERVABILITY_PACK_PATH.read_text(encoding="utf-8"))
        cls.alert_config = json.loads(ALERT_CONFIG_PATH.read_text(encoding="utf-8"))
        cls.parse_module = load_module(PARSE_MAIN_PATH, "test_observability_parse_worker")
        cls.render_module = load_module(RENDER_MAIN_PATH, "test_observability_render_worker")
        cls.validator_module = load_module(VALIDATOR_PATH, "test_observability_validator")

    def test_pack_covers_launch_readiness_signals_with_low_cardinality_labels(self):
        self.assertEqual(self.pack["storyRef"], "E7-S5")
        self.assertEqual(self.pack["issueId"], "TextBridge-urf.8.5.2")
        self.assertEqual(self.pack["releaseStage"], "launch-readiness")

        allowed_labels = set(self.pack["lowCardinalityPolicy"]["allowedLabelKeys"])
        self.assertEqual(
            allowed_labels,
            {
                "service",
                "environment",
                "runtime_profile",
                "stage",
                "outcome",
                "severity",
                "metric_family",
            },
        )
        forbidden_labels = set(self.pack["lowCardinalityPolicy"]["forbiddenLabelKeys"])
        self.assertTrue({"job_id", "document_id", "snapshot_id", "block_id"}.issubset(forbidden_labels))

        metric_families = {signal["metricFamily"] for signal in self.pack["signals"]}
        self.assertEqual(metric_families, {"latency", "error", "queue", "throughput", "memory"})
        for signal in self.pack["signals"]:
            self.assertTrue(set(signal["labels"]).issubset(allowed_labels))

    def test_pack_alerts_lock_d008_and_launch_thresholds(self):
        alert_names = {alert["alert"] for alert in self.pack["alerts"]}
        self.assertIn("StabilizationIncidentBurstWarning", alert_names)
        self.assertIn("FailedJobsRateCritical", alert_names)
        self.assertIn("QueueDrainDelayWarning", alert_names)
        self.assertIn("ThroughputRegressionCritical", alert_names)
        self.assertIn("NearOomTrendWarning", alert_names)
        self.assertIn("LatencyRegressionWarning", alert_names)

        conditions = {alert["alert"]: alert["condition"] for alert in self.pack["alerts"]}
        self.assertEqual(conditions["StabilizationIncidentBurstWarning"], "sev1_plus_sev2_incidents >= 3")
        self.assertEqual(conditions["FailedJobsRateCritical"], "failed_jobs_rate > 0.02")
        self.assertEqual(conditions["ThroughputRegressionCritical"], "pages_per_minute < 4.0")

    def test_workers_bootstrap_with_story_scoped_observability_pack(self):
        parse_job = self.parse_module.bootstrap_parse_worker()
        render_job = self.render_module.bootstrap_render_worker()

        self.assertEqual(parse_job.observability_pack["story_ref"], "E7-S5")
        self.assertEqual(render_job.observability_pack["story_ref"], "E7-S5")
        self.assertTrue(any(signal["metricFamily"] == "queue" for signal in render_job.observability_pack["signals"]))
        self.assertTrue(any(signal["metricFamily"] == "latency" for signal in parse_job.observability_pack["signals"]))
        self.assertIn("runtime_profile", parse_job.observability_pack["allowed_label_keys"])
        self.assertIn("severity", render_job.observability_pack["allowed_label_keys"])

    def test_api_bootstrap_wires_canonical_observability_snapshot(self):
        api_text = API_MAIN_PATH.read_text(encoding="utf-8")

        self.assertIn("canonicalObservabilityPack", api_text)
        self.assertIn("createServiceObservabilitySnapshot", api_text)
        self.assertIn('signal.services.includes("api")', api_text)

    def test_alert_config_stays_aligned_with_canonical_pack(self):
        self.assertEqual(self.alert_config["story_ref"], "E7-S5")
        self.assertEqual(self.alert_config["issue_id"], "TextBridge-urf.8.5.3")
        self.assertEqual(self.alert_config["source_issue_id"], "TextBridge-urf.8.5.2")

        pack_dashboard_ids = {
            dashboard["dashboardId"] for dashboard in self.pack["dashboardInventory"]
        }
        config_dashboard_ids = {
            dashboard["dashboard_id"] for dashboard in self.alert_config["dashboard_inventory"]
        }
        self.assertEqual(config_dashboard_ids, pack_dashboard_ids)

        pack_alerts = {alert["alert"]: alert["condition"] for alert in self.pack["alerts"]}
        config_alerts = {rule["alert"]: rule["condition"] for rule in self.alert_config["rules"]}
        self.assertEqual(config_alerts, pack_alerts)

    def test_validator_passes_for_repo_artifacts(self):
        self.assertEqual(self.validator_module.validate_repo(), [])


if __name__ == "__main__":
    unittest.main()
