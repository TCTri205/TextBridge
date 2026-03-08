#!/usr/bin/env python3
"""Validate RC evidence pack completeness against governance template."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


EXPECTED_FILES = [
    "contracts/contract_drift_report.md",
    "docs/docs_consistency_report.md",
    "qa/tier1_summary.md",
    "qa/db_invariants_report.md",
    "qa/idempotency_report.md",
    "qa/fe_conflict_report.md",
    "qa/memory_pressure_report.md",
    "ai/determinism_report.md",
    "ai/manifest_audit.md",
    "perf/benchmark_report_8gb.md",
    "perf/api_capacity_report.md",
    "perf/e2e_capacity_report.md",
    "perf/variance_soak_report.md",
    "risk/risk_closure_sheet.md",
    "security/security_checks.md",
    "security/webhook_security_report.md",
    "security/log_redaction_report.md",
    "ops/runbook_pack.md",
    "ops/drill_evidence.md",
    "governance/launch_rehearsal_minutes.md",
]

REQUIRED_METADATA = [
    "Release tag:",
    "commit_sha:",
    "build_id:",
    "runtime_profile:",
]


def validate_release_dir(release_dir: Path, root: Path) -> list[str]:
    errors: list[str] = []

    if not release_dir.is_dir():
        return [f"Release directory not found: {release_dir}"]

    for relative_file in EXPECTED_FILES:
        file_path = release_dir / relative_file
        if not file_path.is_file():
            errors.append(f"Missing file: {file_path.relative_to(root).as_posix()}")
            continue

        content = file_path.read_text(encoding="utf-8", errors="replace")
        for token in REQUIRED_METADATA:
            if token not in content:
                errors.append(
                    f"Missing metadata '{token}' in {file_path.relative_to(root).as_posix()}"
                )

        if re.search(r"\bTBD\b", content):
            errors.append(f"Found TBD in {file_path.relative_to(root).as_posix()}")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate RC evidence pack completeness.")
    parser.add_argument(
        "release_tag",
        help="Release tag folder under artifacts/rc/ (example: v2.1.0-rc1 or _release_tag_)",
    )
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    release_dir = root / "artifacts" / "rc" / args.release_tag

    errors = validate_release_dir(release_dir, root)
    if not errors:
        print(f"OK: RC evidence pack is complete for {args.release_tag}")
        return 0

    print(f"FAIL: RC evidence pack validation failed for {args.release_tag}")
    for error in errors:
        print(f"- {error}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
