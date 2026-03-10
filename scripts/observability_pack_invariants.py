#!/usr/bin/env python3
"""Validate E7-S5 observability pack and launch-readiness alert artifacts."""

from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACK_PATH = ROOT / "packages" / "config" / "src" / "observability-pack.json"
ALERT_CONFIG_PATH = ROOT / "artifacts" / "rc" / "_release_tag_" / "ops" / "e7-s5-t3_alert_config.json"

EXPECTED_DASHBOARD_IDS = {
    "api-latency-error",
    "worker-queue-memory",
    "worker-parse-throughput",
}
EXPECTED_METRIC_FAMILIES = {"latency", "error", "queue", "throughput", "memory"}
EXPECTED_SERVICES = {"api", "worker-parse", "worker-render"}
EXPECTED_ALERTS = {
    "StabilizationIncidentBurstWarning": "sev1_plus_sev2_incidents >= 3",
    "FailedJobsRateCritical": "failed_jobs_rate > 0.02",
    "QueueDrainDelayWarning": "queue_depth_growth > 0 and queue_drain_minutes > 15",
    "ThroughputRegressionCritical": "pages_per_minute < 4.0",
    "NearOomTrendWarning": "oom_near_miss_count >= 1",
    "LatencyRegressionWarning": "e2e_latency_p95_ms > 15000",
}


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_pack(pack: dict) -> list[str]:
    errors: list[str] = []

    if pack.get("storyRef") != "E7-S5":
        errors.append("observability pack storyRef must be E7-S5")
    if pack.get("issueId") != "TextBridge-urf.8.5.2":
        errors.append("observability pack issueId must be TextBridge-urf.8.5.2")
    if pack.get("releaseStage") != "launch-readiness":
        errors.append("observability pack releaseStage must be launch-readiness")

    dashboards = pack.get("dashboardInventory", [])
    dashboard_ids = {dashboard.get("dashboardId") for dashboard in dashboards}
    if dashboard_ids != EXPECTED_DASHBOARD_IDS:
        errors.append("dashboard inventory must match the canonical E7-S5 launch-readiness set")

    services = {dashboard.get("service") for dashboard in dashboards}
    if services != EXPECTED_SERVICES:
        errors.append("dashboard inventory must cover api, worker-parse, and worker-render")

    policy = pack.get("lowCardinalityPolicy", {})
    allowed_labels = set(policy.get("allowedLabelKeys", []))
    forbidden_labels = set(policy.get("forbiddenLabelKeys", []))
    if not EXPECTED_METRIC_FAMILIES:
        errors.append("internal validator misconfigured: expected metric families missing")
    if "service" not in allowed_labels or "metric_family" not in allowed_labels:
        errors.append("allowed label policy must include service and metric_family")
    if not {"job_id", "document_id", "snapshot_id", "block_id"}.issubset(forbidden_labels):
        errors.append("forbidden labels must block job_id/document_id/snapshot_id/block_id")

    signal_families = {signal.get("metricFamily") for signal in pack.get("signals", [])}
    if signal_families != EXPECTED_METRIC_FAMILIES:
        errors.append("signals must cover latency, error, queue, throughput, and memory")

    for signal in pack.get("signals", []):
        labels = set(signal.get("labels", []))
        if not labels.issubset(allowed_labels):
            errors.append(f"signal {signal.get('name')} uses labels outside the allowed policy")

    alert_conditions = {alert.get("alert"): alert.get("condition") for alert in pack.get("alerts", [])}
    if alert_conditions != EXPECTED_ALERTS:
        errors.append("alert list must match the canonical E7-S5 launch thresholds")

    return errors


def validate_alert_config(config: dict, pack: dict) -> list[str]:
    errors: list[str] = []

    if config.get("story_ref") != "E7-S5":
        errors.append("alert config story_ref must be E7-S5")
    if config.get("issue_id") != "TextBridge-urf.8.5.3":
        errors.append("alert config issue_id must be TextBridge-urf.8.5.3")
    if config.get("source_issue_id") != "TextBridge-urf.8.5.2":
        errors.append("alert config source_issue_id must be TextBridge-urf.8.5.2")
    if config.get("release_stage") != "launch-readiness":
        errors.append("alert config release_stage must be launch-readiness")

    services = set(config.get("services", []))
    if services != EXPECTED_SERVICES:
        errors.append("alert config must cover api, worker-parse, and worker-render services")

    dashboards = config.get("dashboard_inventory", [])
    expected_dashboards = {
        (
            dashboard.get("dashboardId"),
            dashboard.get("service"),
            tuple(dashboard.get("signals", [])),
        )
        for dashboard in pack.get("dashboardInventory", [])
    }
    observed_dashboards = {
        (
            dashboard.get("dashboard_id"),
            dashboard.get("service"),
            tuple(dashboard.get("signals", [])),
        )
        for dashboard in dashboards
    }
    if observed_dashboards != expected_dashboards:
        errors.append("alert config dashboard inventory must stay aligned with the canonical pack")

    policy = config.get("low_cardinality_policy", {})
    pack_policy = pack.get("lowCardinalityPolicy", {})
    if set(policy.get("allowed_labels", [])) != set(pack_policy.get("allowedLabelKeys", [])):
        errors.append("alert config allowed_labels must match the canonical pack")
    if set(policy.get("forbidden_labels", [])) != set(pack_policy.get("forbiddenLabelKeys", [])):
        errors.append("alert config forbidden_labels must match the canonical pack")

    allowed_labels = set(policy.get("allowed_labels", []))
    forbidden_labels = set(policy.get("forbidden_labels", []))
    rules = config.get("rules", [])
    if len(rules) != len(pack.get("alerts", [])):
        errors.append("alert config rule count must match the canonical alert count")

    expected_alerts = {alert["alert"]: alert for alert in pack.get("alerts", [])}
    for rule in rules:
        alert_name = rule.get("alert")
        if alert_name not in expected_alerts:
            errors.append(f"unknown alert rule: {alert_name}")
            continue

        expected = expected_alerts[alert_name]
        if rule.get("metric_family") != expected.get("metricFamily"):
            errors.append(f"rule {alert_name} metric_family must match canonical alert definition")
        if rule.get("severity") != expected.get("severity"):
            errors.append(f"rule {alert_name} severity must match canonical alert definition")
        if rule.get("evaluation_window_minutes") != expected.get("evaluationWindowMinutes"):
            errors.append(f"rule {alert_name} evaluation window must match canonical alert definition")
        if rule.get("condition") != expected.get("condition"):
            errors.append(f"rule {alert_name} condition must match canonical alert definition")

        labels = rule.get("labels", {})
        label_keys = set(labels)
        if not label_keys.issubset(allowed_labels):
            errors.append(f"rule {alert_name} uses labels outside the allowed policy")
        forbidden_hits = label_keys & forbidden_labels
        if forbidden_hits:
            errors.append(f"rule {alert_name} uses forbidden labels: {', '.join(sorted(forbidden_hits))}")
        if labels.get("severity") != rule.get("severity"):
            errors.append(f"rule {alert_name} label severity must match rule severity")
        if labels.get("metric_family") != rule.get("metric_family"):
            errors.append(f"rule {alert_name} label metric_family must match rule metric_family")

        service_scope = set(rule.get("service_scope", []))
        if not service_scope:
            errors.append(f"rule {alert_name} must declare a non-empty service_scope")
        if not service_scope.issubset(services):
            errors.append(f"rule {alert_name} service_scope must stay within declared services")

        if not rule.get("threshold_values"):
            errors.append(f"rule {alert_name} must include threshold_values")

        condition = str(rule.get("condition", ""))
        for forbidden_key in forbidden_labels:
            if forbidden_key in condition:
                errors.append(
                    f"rule {alert_name} condition must not reference high-cardinality label {forbidden_key}"
                )

    return errors


def validate_repo() -> list[str]:
    pack = load_json(PACK_PATH)
    config = load_json(ALERT_CONFIG_PATH)
    errors: list[str] = []
    errors.extend(validate_pack(pack))
    errors.extend(validate_alert_config(config, pack))
    return errors


def main() -> int:
    errors = validate_repo()
    if errors:
        print("FAIL: E7-S5 observability pack validation failed")
        for error in errors:
            print(f"- {error}")
        return 1

    print("OK: E7-S5 observability pack validation passed")
    print(f"- pack_path: {PACK_PATH.relative_to(ROOT).as_posix()}")
    print(f"- alert_config_path: {ALERT_CONFIG_PATH.relative_to(ROOT).as_posix()}")
    print(f"- alerts: {', '.join(sorted(EXPECTED_ALERTS))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
