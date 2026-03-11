#!/usr/bin/env python3
"""Focused invariants for the E7-S6 RC drill evidence artifacts."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RUNBOOK_ARTIFACT = ROOT / "artifacts" / "rc" / "_release_tag_" / "ops" / "runbook_pack.md"
DRILL_EVIDENCE = ROOT / "artifacts" / "rc" / "_release_tag_" / "ops" / "drill_evidence.md"
VERIFICATION_NOTE = (
    ROOT / "docs" / "09_Execution_Governance" / "E7-S6-T3_Verification_Evidence.md"
)


def _load(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def validate() -> list[str]:
    errors: list[str] = []

    for path in (RUNBOOK_ARTIFACT, DRILL_EVIDENCE, VERIFICATION_NOTE):
        if not path.exists():
            errors.append(f"missing file: {path.relative_to(ROOT).as_posix()}")

    if errors:
        return errors

    runbook_artifact = _load(RUNBOOK_ARTIFACT)
    drill_evidence = _load(DRILL_EVIDENCE)
    verification_note = _load(VERIFICATION_NOTE)

    required_runbook_tokens = [
        "# E7-S6 Runbook Pack Summary",
        "docs/09_Execution_Governance/E7-S6-T2_Runbook_Pack.md",
        "docs/09_Execution_Governance/E7-S6-T2_Drill_Report_Template.md",
        "Security Lead approval is required before any key rotation action is authorized.",
        "artifacts/rc/<release_tag>/ops/drill_evidence.md",
    ]
    for token in required_runbook_tokens:
        if token not in runbook_artifact:
            errors.append(f"runbook artifact missing token: {token}")

    required_drill_tokens = [
        "# E7-S6 Drill Evidence",
        "## Backup/Restore Drill",
        "## Key Rotation Drill",
        "- Final status: `PASS`",
        "verification_status: `PASS`",
        "Pending live drill reviewer sign-off",
    ]
    for token in required_drill_tokens:
        if token not in drill_evidence:
            errors.append(f"drill evidence missing token: {token}")

    required_note_tokens = [
        "# E7-S6-T3 Verification Evidence - Drill Reports",
        "python scripts/e7_s6_drill_evidence_invariants.py",
        "python -m pytest tests/test_e7_s6_runbook_invariants.py tests/test_e7_s6_drill_evidence_invariants.py",
        "python scripts/verify_markdown_links.py docs/09_Execution_Governance",
    ]
    for token in required_note_tokens:
        if token not in verification_note:
            errors.append(f"verification note missing token: {token}")

    return errors


def main() -> int:
    errors = validate()
    if errors:
        for error in errors:
            print(f"FAIL: {error}")
        return 1
    print("PASS: E7-S6 drill evidence invariants validated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
