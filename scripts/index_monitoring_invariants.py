#!/usr/bin/env python3
"""Validate the E2-S8 RC index monitoring query pack and alert config."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SQL_PATH = ROOT / "artifacts" / "rc" / "_release_tag_" / "ops" / "e2-s8-t2_index_monitoring_queries.sql"
ALERT_CONFIG_PATH = ROOT / "artifacts" / "rc" / "_release_tag_" / "ops" / "e2-s8-t2_alert_config.json"
SCHEMA_DOC_PATH = ROOT / "docs" / "03_Database_Design" / "Database_Physical_Schema_V21.md"

REQUIRED_QUERY_IDS = {
    "rc_critical_index_validity",
    "rc_critical_table_dead_tuple_pressure",
    "rc_low_scan_write_pressure",
    "rc_cache_index_cardinality_pressure",
}

REQUIRED_INDEX_NAMES = {
    "idx_documents_workspace_status",
    "idx_document_blocks_document_page",
    "idx_snapshots_document_status",
    "uq_render_jobs_active_per_document",
    "idx_render_jobs_status_lease",
    "idx_cache_lookup",
    "idx_cache_workspace_eviction",
}

ALLOWED_LABEL_KEYS = {
    "service",
    "environment",
    "db_role",
    "story_ref",
    "severity",
    "metric_family",
}

FORBIDDEN_LABEL_KEYS = {"document_id", "snapshot_id", "block_id", "job_id"}
ALLOWED_SEVERITIES = {"warning", "critical"}
ALLOWED_METRIC_FAMILIES = {
    "index_health",
    "table_churn",
    "index_efficiency",
    "cache_cardinality",
}


def extract_query_ids(sql_text: str) -> list[str]:
    return re.findall(r"^-- query_id:\s*([a-z0-9_]+)\s*$", sql_text, flags=re.MULTILINE)


def load_alert_config(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_sql_pack(sql_text: str) -> list[str]:
    errors: list[str] = []
    query_ids = extract_query_ids(sql_text)
    query_id_set = set(query_ids)

    missing_query_ids = sorted(REQUIRED_QUERY_IDS - query_id_set)
    if missing_query_ids:
        errors.append(f"Missing query ids: {', '.join(missing_query_ids)}")

    duplicate_query_ids = sorted(query_id for query_id in query_id_set if query_ids.count(query_id) > 1)
    if duplicate_query_ids:
        errors.append(f"Duplicate query ids: {', '.join(duplicate_query_ids)}")

    for index_name in sorted(REQUIRED_INDEX_NAMES):
        if index_name not in sql_text:
            errors.append(f"SQL pack missing required index reference: {index_name}")

    if "sampling_cadence: 300s" not in sql_text:
        errors.append("SQL pack must document a 300s sampling cadence.")

    return errors


def validate_alert_config(config: dict, query_ids: set[str]) -> list[str]:
    errors: list[str] = []

    if config.get("story_ref") != "E2-S8":
        errors.append("Alert config story_ref must be E2-S8.")
    if config.get("issue_id") != "TextBridge-urf.3.8.2":
        errors.append("Alert config issue_id must be TextBridge-urf.3.8.2.")
    if config.get("release_stage") != "rc":
        errors.append("Alert config release_stage must be rc.")
    if config.get("sampling_cadence_seconds") != 300:
        errors.append("Alert config sampling_cadence_seconds must be 300.")

    global_labels = config.get("labels", {})
    if set(global_labels) != {"service", "environment", "db_role", "story_ref"}:
        errors.append("Alert config global labels must be service/environment/db_role/story_ref.")

    policy = config.get("low_cardinality_policy", {})
    if set(policy.get("allowed_labels", [])) != ALLOWED_LABEL_KEYS:
        errors.append("Allowed label policy must match the canonical low-cardinality label set.")
    if set(policy.get("forbidden_labels", [])) != FORBIDDEN_LABEL_KEYS:
        errors.append("Forbidden label policy must block document_id/snapshot_id/block_id/job_id.")

    rules = config.get("rules", [])
    if len(rules) < 8:
        errors.append("Alert config must define at least 8 rules (warning + critical coverage).")

    severities = set()
    rule_names: set[str] = set()

    for rule in rules:
        alert_name = rule.get("alert", "")
        if not alert_name:
            errors.append("Rule missing alert name.")
            continue
        if alert_name in rule_names:
            errors.append(f"Duplicate alert name: {alert_name}")
        rule_names.add(alert_name)

        query_id = rule.get("query_id")
        if query_id not in query_ids:
            errors.append(f"Rule {alert_name} references unknown query_id: {query_id}")

        severity = rule.get("severity")
        if severity not in ALLOWED_SEVERITIES:
            errors.append(f"Rule {alert_name} has invalid severity: {severity}")
        else:
            severities.add(severity)

        metric_family = rule.get("metric_family")
        if metric_family not in ALLOWED_METRIC_FAMILIES:
            errors.append(f"Rule {alert_name} has invalid metric_family: {metric_family}")

        if rule.get("evaluation_window_minutes", 0) <= 0:
            errors.append(f"Rule {alert_name} must define a positive evaluation window.")
        if rule.get("consecutive_failures", 0) <= 0:
            errors.append(f"Rule {alert_name} must define consecutive_failures >= 1.")

        threshold_values = rule.get("threshold_values", {})
        if not threshold_values:
            errors.append(f"Rule {alert_name} must include threshold_values.")

        labels = rule.get("labels", {})
        label_keys = set(labels)
        if not label_keys:
            errors.append(f"Rule {alert_name} must include labels.")
        forbidden_hits = sorted(label_keys & FORBIDDEN_LABEL_KEYS)
        if forbidden_hits:
            errors.append(
                f"Rule {alert_name} uses forbidden labels: {', '.join(forbidden_hits)}"
            )
        unexpected_keys = sorted(label_keys - ALLOWED_LABEL_KEYS)
        if unexpected_keys:
            errors.append(
                f"Rule {alert_name} uses unexpected labels: {', '.join(unexpected_keys)}"
            )
        if labels.get("severity") != severity:
            errors.append(f"Rule {alert_name} label severity must match rule severity.")
        if labels.get("metric_family") != metric_family:
            errors.append(f"Rule {alert_name} label metric_family must match rule metric_family.")

        condition = rule.get("condition", "")
        if not condition:
            errors.append(f"Rule {alert_name} must include a condition.")
        for forbidden_key in FORBIDDEN_LABEL_KEYS:
            if forbidden_key in condition:
                errors.append(
                    f"Rule {alert_name} condition must not include high-cardinality label {forbidden_key}."
                )

    if severities != ALLOWED_SEVERITIES:
        errors.append("Alert config must include both warning and critical severities.")

    return errors


def validate_schema_alignment(schema_text: str, sql_text: str) -> list[str]:
    errors: list[str] = []
    for index_name in sorted(REQUIRED_INDEX_NAMES):
        if index_name not in schema_text:
            errors.append(f"Schema doc missing required index: {index_name}")
        if index_name not in sql_text:
            errors.append(f"Query pack missing schema-aligned index: {index_name}")
    return errors


def validate_pack(root: Path = ROOT) -> list[str]:
    sql_text = SQL_PATH.read_text(encoding="utf-8")
    alert_config = load_alert_config(ALERT_CONFIG_PATH)
    schema_text = SCHEMA_DOC_PATH.read_text(encoding="utf-8")

    query_ids = set(extract_query_ids(sql_text))
    errors: list[str] = []
    errors.extend(validate_sql_pack(sql_text))
    errors.extend(validate_alert_config(alert_config, query_ids))
    errors.extend(validate_schema_alignment(schema_text, sql_text))
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate the E2-S8 RC monitoring query pack and alert config."
    )
    parser.parse_args()

    errors = validate_pack()
    if errors:
        print("FAIL: E2-S8 monitoring pack validation failed")
        for error in errors:
            print(f"- {error}")
        return 1

    print("OK: E2-S8 monitoring pack validation passed")
    print(f"- sql_path: {SQL_PATH.relative_to(ROOT).as_posix()}")
    print(f"- alert_config_path: {ALERT_CONFIG_PATH.relative_to(ROOT).as_posix()}")
    print(f"- query_ids: {', '.join(sorted(REQUIRED_QUERY_IDS))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
