#!/usr/bin/env python3
"""Fixture governance helpers for E4-S8.

This module keeps deterministic fixture governance lightweight and repo-local:
- fixture inventory entries must carry the deterministic manifest envelope,
- baseline changes must be explicit and reviewable,
- repeated provider-version movement is surfaced as a trend alert before RC
  evidence becomes stale.
"""

from __future__ import annotations

from dataclasses import dataclass
import json


REQUIRED_MANIFEST_FIELDS = (
    "provider",
    "providerModelVersion",
    "providerPayloadVersion",
    "adapterVersion",
    "layoutPolicyVersion",
    "inpaintPolicyVersion",
    "algoVersion",
    "renderPolicyVersion",
    "domainProfile",
    "runtimeFingerprint",
)


@dataclass(frozen=True)
class FixtureGovernanceError(ValueError):
    fixture_id: str
    message: str

    def __str__(self) -> str:
        return f"{self.fixture_id}: {self.message}"


def _require_string(value: object, field_name: str, fixture_id: str) -> str:
    if not isinstance(value, str):
        raise FixtureGovernanceError(fixture_id, f"{field_name} must be a string")
    normalized = value.strip()
    if not normalized:
        raise FixtureGovernanceError(fixture_id, f"{field_name} must be non-empty")
    return normalized


def _require_manifest(payload: object, fixture_id: str) -> dict[str, str]:
    if not isinstance(payload, dict):
        raise FixtureGovernanceError(fixture_id, "deterministicManifest must be a mapping")
    manifest: dict[str, str] = {}
    for field_name in REQUIRED_MANIFEST_FIELDS:
        manifest[field_name] = _require_string(payload.get(field_name), field_name, fixture_id)
    return manifest


def normalize_fixture_record(payload: object) -> dict[str, object]:
    if not isinstance(payload, dict):
        raise ValueError("fixture record must be a mapping")

    fixture_id = _require_string(payload.get("fixtureId"), "fixtureId", "<fixture>")
    status = _require_string(payload.get("status"), "status", fixture_id)
    review_status = _require_string(payload.get("reviewStatus"), "reviewStatus", fixture_id)
    owner = _require_string(payload.get("owner"), "owner", fixture_id)
    rationale = _require_string(payload.get("changeRationale"), "changeRationale", fixture_id)
    suite = _require_string(payload.get("suite"), "suite", fixture_id)
    baseline_revision = _require_string(
        payload.get("baselineRevision"), "baselineRevision", fixture_id
    )
    candidate_revision = _require_string(
        payload.get("candidateRevision"), "candidateRevision", fixture_id
    )
    manifest = _require_manifest(payload.get("deterministicManifest"), fixture_id)
    return {
        "fixtureId": fixture_id,
        "suite": suite,
        "status": status,
        "reviewStatus": review_status,
        "owner": owner,
        "changeRationale": rationale,
        "baselineRevision": baseline_revision,
        "candidateRevision": candidate_revision,
        "deterministicManifest": manifest,
    }


def assess_fixture_update(
    baseline: object,
    candidate: object,
    *,
    trend_threshold: int = 2,
) -> dict[str, object]:
    baseline_record = normalize_fixture_record(baseline)
    candidate_record = normalize_fixture_record(candidate)
    if baseline_record["fixtureId"] != candidate_record["fixtureId"]:
        raise ValueError("baseline and candidate must refer to the same fixtureId")

    baseline_manifest = baseline_record["deterministicManifest"]
    candidate_manifest = candidate_record["deterministicManifest"]
    provider_fields = ("providerModelVersion", "providerPayloadVersion")
    policy_fields = (
        "adapterVersion",
        "layoutPolicyVersion",
        "inpaintPolicyVersion",
        "algoVersion",
        "renderPolicyVersion",
        "runtimeFingerprint",
    )

    provider_changes = [
        field_name
        for field_name in provider_fields
        if baseline_manifest[field_name] != candidate_manifest[field_name]
    ]
    policy_changes = [
        field_name
        for field_name in policy_fields
        if baseline_manifest[field_name] != candidate_manifest[field_name]
    ]

    review_required = (
        baseline_record["baselineRevision"] != candidate_record["candidateRevision"]
        or bool(provider_changes)
        or bool(policy_changes)
    )

    expected_rebaseline = (
        review_required
        and candidate_record["reviewStatus"] in {"approved", "approved-with-note"}
        and bool(candidate_record["changeRationale"])
    )
    regression_signal = review_required and not expected_rebaseline

    provider_trend_alert = None
    if len(provider_changes) >= trend_threshold or (
        provider_changes and candidate_record["reviewStatus"] != "approved"
    ):
        provider_trend_alert = {
            "severity": "warning" if expected_rebaseline else "critical",
            "changedFields": provider_changes,
            "message": (
                "Provider-version drift requires baseline review before release evidence"
            ),
        }

    return {
        "fixtureId": baseline_record["fixtureId"],
        "reviewRequired": review_required,
        "expectedRebaseline": expected_rebaseline,
        "regressionSignal": regression_signal,
        "providerVersionChanges": provider_changes,
        "policyVersionChanges": policy_changes,
        "providerTrendAlert": provider_trend_alert,
    }


def build_fixture_governance_report(records: list[object]) -> dict[str, object]:
    normalized = [normalize_fixture_record(record) for record in records]
    review_required = 0
    regression_signals = 0
    provider_alerts: list[dict[str, object]] = []
    inventory: list[dict[str, object]] = []
    by_fixture: dict[str, list[dict[str, object]]] = {}
    for record in normalized:
        by_fixture.setdefault(record["fixtureId"], []).append(record)

    for fixture_id, revisions in sorted(by_fixture.items()):
        ordered = sorted(revisions, key=lambda item: item["candidateRevision"])
        latest = ordered[-1]
        inventory.append(
            {
                "fixtureId": fixture_id,
                "suite": latest["suite"],
                "owner": latest["owner"],
                "reviewStatus": latest["reviewStatus"],
                "candidateRevision": latest["candidateRevision"],
                "providerModelVersion": latest["deterministicManifest"]["providerModelVersion"],
                "providerPayloadVersion": latest["deterministicManifest"][
                    "providerPayloadVersion"
                ],
            }
        )

        if len(ordered) < 2:
            continue

        assessment = assess_fixture_update(ordered[-2], ordered[-1])
        if assessment["reviewRequired"]:
            review_required += 1
        if assessment["regressionSignal"]:
            regression_signals += 1
        if assessment["providerTrendAlert"] is not None:
            provider_alerts.append(assessment["providerTrendAlert"] | {"fixtureId": fixture_id})

    return {
        "fixtureInventory": inventory,
        "summary": {
            "fixtureCount": len(inventory),
            "reviewRequiredCount": review_required,
            "regressionSignalCount": regression_signals,
            "providerTrendAlertCount": len(provider_alerts),
        },
        "providerTrendAlerts": provider_alerts,
    }


def _main() -> int:
    import argparse
    import pathlib

    parser = argparse.ArgumentParser(description="Build fixture governance drift summary.")
    parser.add_argument("input_json", help="JSON file containing a fixture-record list")
    args = parser.parse_args()

    input_path = pathlib.Path(args.input_json)
    records = json.loads(input_path.read_text(encoding="utf-8"))
    report = build_fixture_governance_report(records)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
