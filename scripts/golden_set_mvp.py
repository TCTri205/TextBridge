#!/usr/bin/env python3
"""Golden-set MVP manifest validation helpers for E8-S1."""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST_PATH = ROOT / "packages" / "config" / "src" / "golden-set-mvp.json"
EXPECTED_DOMAIN_PREFIX = {
    "UI": "ui-",
    "MANGA": "manga-",
}


class GoldenSetManifestError(ValueError):
    """Raised when the manifest shape is invalid."""


def _require_mapping(value: Any, field_name: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise GoldenSetManifestError(f"{field_name} must be a mapping")
    return value


def _require_string(value: Any, field_name: str) -> str:
    if not isinstance(value, str):
        raise GoldenSetManifestError(f"{field_name} must be a string")
    normalized = value.strip()
    if not normalized:
        raise GoldenSetManifestError(f"{field_name} must be non-empty")
    return normalized


def _require_number(value: Any, field_name: str) -> float:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise GoldenSetManifestError(f"{field_name} must be numeric")
    return float(value)


def _require_string_list(value: Any, field_name: str) -> list[str]:
    if not isinstance(value, list):
        raise GoldenSetManifestError(f"{field_name} must be a list")
    return [_require_string(item, field_name) for item in value]


def load_manifest(path: Path = DEFAULT_MANIFEST_PATH) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return normalize_manifest(payload)


def normalize_manifest(payload: Any) -> dict[str, Any]:
    manifest = _require_mapping(payload, "manifest")
    generated_at = _require_string(manifest.get("generatedAt"), "generatedAt")
    schema_version = _require_string(manifest.get("schemaVersion"), "schemaVersion")
    manifest_version = _require_string(manifest.get("manifestVersion"), "manifestVersion")
    freshness_policy = _require_mapping(manifest.get("freshnessPolicy"), "freshnessPolicy")
    required_domains = _require_mapping(manifest.get("requiredDomains"), "requiredDomains")
    raw_domains = manifest.get("domains")
    raw_boundary_fixtures = manifest.get("boundaryFixtures")

    if not isinstance(raw_domains, list) or not raw_domains:
        raise GoldenSetManifestError("domains must be a non-empty list")
    if not isinstance(raw_boundary_fixtures, list) or not raw_boundary_fixtures:
        raise GoldenSetManifestError("boundaryFixtures must be a non-empty list")

    normalized_domains: list[dict[str, Any]] = []
    for index, raw_domain in enumerate(raw_domains):
        domain = _require_mapping(raw_domain, f"domains[{index}]")
        domain_name = _require_string(domain.get("domain"), f"domains[{index}].domain")
        normalized_domains.append(
            {
                "domain": domain_name,
                "label": _require_string(domain.get("label"), f"domains[{index}].label"),
                "collectedAt": _require_string(
                    domain.get("collectedAt"),
                    f"domains[{index}].collectedAt",
                ),
                "pageIds": _require_string_list(domain.get("pageIds"), f"domains[{index}].pageIds"),
            }
        )

    normalized_fixtures: list[dict[str, Any]] = []
    for index, raw_fixture in enumerate(raw_boundary_fixtures):
        fixture = _require_mapping(raw_fixture, f"boundaryFixtures[{index}]")
        normalized_fixtures.append(
            {
                "fixtureId": _require_string(
                    fixture.get("fixtureId"),
                    f"boundaryFixtures[{index}].fixtureId",
                ),
                "domain": _require_string(fixture.get("domain"), f"boundaryFixtures[{index}].domain"),
                "policyFamily": _require_string(
                    fixture.get("policyFamily"),
                    f"boundaryFixtures[{index}].policyFamily",
                ),
                "threshold": _require_number(
                    fixture.get("threshold"),
                    f"boundaryFixtures[{index}].threshold",
                ),
                "tolerance": _require_number(
                    fixture.get("tolerance"),
                    f"boundaryFixtures[{index}].tolerance",
                ),
            }
        )

    normalized_required_domains = {
        _require_string(domain_name, "requiredDomains.key"): int(
            _require_number(domain_count, f"requiredDomains.{domain_name}")
        )
        for domain_name, domain_count in required_domains.items()
    }

    return {
        "schemaVersion": schema_version,
        "manifestVersion": manifest_version,
        "generatedAt": generated_at,
        "freshnessPolicy": {
            "maxAgeDays": int(_require_number(freshness_policy.get("maxAgeDays"), "freshnessPolicy.maxAgeDays"))
        },
        "requiredDomains": normalized_required_domains,
        "domains": normalized_domains,
        "boundaryFixtures": normalized_fixtures,
    }


def evaluate_manifest_integrity(manifest: dict[str, Any]) -> dict[str, Any]:
    normalized = normalize_manifest(manifest)
    required_domains = normalized["requiredDomains"]
    generated_at = date.fromisoformat(normalized["generatedAt"])
    max_age_days = normalized["freshnessPolicy"]["maxAgeDays"]

    label_drift_violations: list[str] = []
    domain_balance_violations: list[str] = []
    freshness_violations: list[str] = []

    inventory_summary: list[dict[str, Any]] = []
    seen_domains: set[str] = set()
    for domain in normalized["domains"]:
        domain_name = domain["domain"]
        seen_domains.add(domain_name)
        expected_count = required_domains.get(domain_name)
        actual_count = len(domain["pageIds"])
        prefix = EXPECTED_DOMAIN_PREFIX.get(domain_name)

        if domain["label"] != domain_name:
            label_drift_violations.append(
                f"{domain_name}: label '{domain['label']}' does not match domain"
            )

        if prefix is None:
            label_drift_violations.append(f"{domain_name}: unsupported domain in manifest")
        else:
            wrong_prefix = [page_id for page_id in domain["pageIds"] if not page_id.startswith(prefix)]
            if wrong_prefix:
                label_drift_violations.append(
                    f"{domain_name}: pageIds use wrong prefix ({', '.join(wrong_prefix[:3])})"
                )

        if expected_count is None:
            domain_balance_violations.append(f"{domain_name}: domain is not part of the MVP baseline")
        elif actual_count != expected_count:
            domain_balance_violations.append(
                f"{domain_name}: expected {expected_count} pages, found {actual_count}"
            )

        collected_at = date.fromisoformat(domain["collectedAt"])
        age_days = (generated_at - collected_at).days
        if age_days < 0 or age_days > max_age_days:
            freshness_violations.append(
                f"{domain_name}: collectedAt age {age_days} exceeds maxAgeDays {max_age_days}"
            )

        inventory_summary.append(
            {
                "domain": domain_name,
                "requiredPages": expected_count,
                "actualPages": actual_count,
                "collectedAt": domain["collectedAt"],
                "ageDays": age_days,
            }
        )

    for required_domain in sorted(required_domains):
        if required_domain not in seen_domains:
            domain_balance_violations.append(f"{required_domain}: missing domain inventory")

    lower_band = []
    upper_band = []
    overflow_fit = []
    for fixture in normalized["boundaryFixtures"]:
        fixture_domain = fixture["domain"]
        if fixture_domain not in required_domains:
            label_drift_violations.append(
                f"{fixture['fixtureId']}: fixture domain '{fixture_domain}' is outside MVP scope"
            )
        if fixture["policyFamily"] == "stage3-threshold":
            if abs(fixture["threshold"] - 0.35) <= fixture["tolerance"]:
                lower_band.append(fixture["fixtureId"])
            if abs(fixture["threshold"] - 0.65) <= fixture["tolerance"]:
                upper_band.append(fixture["fixtureId"])
        if fixture["policyFamily"] == "overflow-fit":
            overflow_fit.append(fixture["fixtureId"])

    boundary_fixture_violations: list[str] = []
    if len(normalized["boundaryFixtures"]) < 10:
        boundary_fixture_violations.append(
            f"boundaryFixtures: expected at least 10 entries, found {len(normalized['boundaryFixtures'])}"
        )
    if not lower_band:
        boundary_fixture_violations.append("boundaryFixtures: missing lower threshold coverage near 0.35")
    if not upper_band:
        boundary_fixture_violations.append("boundaryFixtures: missing upper threshold coverage near 0.65")
    if len(overflow_fit) < 2:
        boundary_fixture_violations.append("boundaryFixtures: expected at least 2 overflow-fit fixtures")

    all_violations = (
        label_drift_violations
        + domain_balance_violations
        + freshness_violations
        + boundary_fixture_violations
    )
    return {
        "manifestVersion": normalized["manifestVersion"],
        "generatedAt": normalized["generatedAt"],
        "summary": {
            "ready": not all_violations,
            "requiredDomainCount": len(required_domains),
            "minimumPageCount": sum(required_domains.values()),
            "boundaryFixtureCount": len(normalized["boundaryFixtures"]),
        },
        "inventory": inventory_summary,
        "checks": {
            "labelDrift": {
                "ok": not label_drift_violations,
                "violations": label_drift_violations,
            },
            "domainBalance": {
                "ok": not domain_balance_violations,
                "violations": domain_balance_violations,
            },
            "freshness": {
                "ok": not freshness_violations,
                "violations": freshness_violations,
                "maxAgeDays": max_age_days,
            },
            "boundaryFixtures": {
                "ok": not boundary_fixture_violations,
                "violations": boundary_fixture_violations,
                "lowerThresholdFixtures": lower_band,
                "upperThresholdFixtures": upper_band,
                "overflowFitFixtures": overflow_fit,
            },
        },
    }


def _main() -> int:
    parser = argparse.ArgumentParser(description="Validate the golden-set MVP manifest.")
    parser.add_argument(
        "manifest_path",
        nargs="?",
        default=str(DEFAULT_MANIFEST_PATH),
        help="Path to the golden-set MVP manifest JSON",
    )
    args = parser.parse_args()

    manifest_path = Path(args.manifest_path)
    report = evaluate_manifest_integrity(load_manifest(manifest_path))
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
