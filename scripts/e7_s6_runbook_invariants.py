#!/usr/bin/env python3
"""Focused invariants for the E7-S6 operational drill runbook pack."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RUNBOOK = ROOT / "docs" / "09_Execution_Governance" / "E7-S6-T2_Runbook_Pack.md"
TEMPLATE = ROOT / "docs" / "09_Execution_Governance" / "E7-S6-T2_Drill_Report_Template.md"


def _load(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def validate() -> list[str]:
    errors: list[str] = []

    if not RUNBOOK.exists():
        return [f"missing file: {RUNBOOK.relative_to(ROOT).as_posix()}"]
    if not TEMPLATE.exists():
        return [f"missing file: {TEMPLATE.relative_to(ROOT).as_posix()}"]

    runbook = _load(RUNBOOK)
    template = _load(TEMPLATE)

    required_runbook_tokens = [
        "## Shared Drill Controls",
        "## Runbook A - Backup/Restore Drill",
        "## Runbook B - Emergency Key Rotation Drill",
        "Security Lead approval is present before any key rotation step is authorized.",
        "artifacts/rc/<release_tag>/ops/runbook_pack.md",
        "artifacts/rc/<release_tag>/ops/drill_evidence.md",
        "docs/09_Execution_Governance/E7-S6-T2_Drill_Report_Template.md",
    ]
    for token in required_runbook_tokens:
        if token not in runbook:
            errors.append(f"runbook missing token: {token}")

    required_template_tokens = [
        "- `drill_type`: `backup_restore` or `key_rotation`",
        "- [ ] Required authority confirmed",
        "| execute-drill |",
        "## Rollback-Safe Observations",
        "- Final status: `PASS`, `FAIL`, or `ABORTED`",
    ]
    for token in required_template_tokens:
        if token not in template:
            errors.append(f"template missing token: {token}")

    return errors


def main() -> int:
    errors = validate()
    if errors:
        for error in errors:
            print(f"FAIL: {error}")
        return 1
    print("PASS: E7-S6 runbook invariants validated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
