#!/usr/bin/env python3
"""Focused invariants for the E9-S4 post-launch pack and RC handoff artifact."""

from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACK_PATH = ROOT / "docs" / "09_Execution_Governance" / "E9-S4_Post_Launch_Pack.md"
RC_PATH = ROOT / "artifacts" / "rc" / "_release_tag_" / "governance" / "e9-s4_post_launch_pack.md"

PACK_REQUIRED_SNIPPETS = [
    "# E9-S4 Post-Launch Pack - Dashboard, Ownership Rota, and Postmortem Trigger",
    "## Post-Launch Dashboard Definition",
    "## Ownership Rota",
    "## Postmortem Trigger Matrix",
    "## Postmortem Template",
    "packages/config/src/observability-pack.json",
    "artifacts/rc/_release_tag_/ops/e7-s5-t3_observability_verification.md",
    "docs/09_Execution_Governance/Launch_Rollback_and_Abort_Criteria.md",
    "docs/09_Execution_Governance/MVP_Readiness_Assessment.md",
    "docs/04_API_Contracts/V2_Migration_Notes.md",
    "pages_per_minute < 4.0",
    "failed_jobs_rate > 0.02",
    "sev1_plus_sev2_incidents >= 3",
    "queue max depth > 40",
    "T+60",
    "T+90",
]

RC_REQUIRED_SNIPPETS = [
    "# E9-S4 Post-Launch Pack Handoff",
    "docs/09_Execution_Governance/E9-S4_Post_Launch_Pack.md",
    "artifacts/rc/_release_tag_/ops/e7-s5-t3_observability_verification.md",
    "packages/config/src/observability-pack.json",
    "commit_sha",
    "build_id",
    "runtime_profile",
    "handoff_status: `READY`",
]


def load_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def validate() -> list[str]:
    errors: list[str] = []

    if not PACK_PATH.exists():
        return [f"missing canonical pack: {PACK_PATH.relative_to(ROOT).as_posix()}"]
    if not RC_PATH.exists():
        return [f"missing RC handoff artifact: {RC_PATH.relative_to(ROOT).as_posix()}"]

    pack_text = load_text(PACK_PATH)
    rc_text = load_text(RC_PATH)

    for snippet in PACK_REQUIRED_SNIPPETS:
        if snippet not in pack_text:
            errors.append(f"canonical pack missing required snippet: {snippet}")

    for snippet in RC_REQUIRED_SNIPPETS:
        if snippet not in rc_text:
            errors.append(f"RC handoff artifact missing required snippet: {snippet}")

    if "manual_red_flags" not in rc_text:
        errors.append("RC handoff artifact must expose manual_red_flags")
    if "automated_watchlist" not in rc_text:
        errors.append("RC handoff artifact must expose automated_watchlist")
    if "launch continuity coordinator" not in rc_text:
        errors.append("RC handoff artifact must include the ownership rota snapshot")
    if "trigger_class: `rollback`, `hold`, `stabilization_warning`, or `hard_safety`" not in pack_text:
        errors.append("canonical pack must define the postmortem trigger_class field")

    return errors


def main() -> int:
    errors = validate()
    if errors:
        print("FAIL: E9-S4 post-launch pack validation failed")
        for error in errors:
            print(f"- {error}")
        return 1

    print("OK: E9-S4 post-launch pack validation passed")
    print(f"- pack_path: {PACK_PATH.relative_to(ROOT).as_posix()}")
    print(f"- rc_path: {RC_PATH.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
