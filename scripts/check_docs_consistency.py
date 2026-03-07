#!/usr/bin/env python3
"""Automated documentation consistency checklist for TextBridge.

This script validates cross-file governance rules in docs/ and writes a report to:
docs/00_Documentation_Standards/Consistency_Checklist_Report.md

Exit code:
- 0: all checks passed
- 1: one or more checks failed
"""

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path


@dataclass
class CheckResult:
    name: str
    passed: bool
    details: str


def rel(root: Path, p: Path) -> str:
    return p.relative_to(root).as_posix()


def collect_markdown(docs_dir: Path) -> dict[Path, str]:
    files = sorted(docs_dir.rglob("*.md"))
    return {p: p.read_text(encoding="utf-8", errors="replace") for p in files}


def run_checks(root: Path, docs_dir: Path, text_by_file: dict[Path, str]) -> list[CheckResult]:
    all_text = "\n".join(text_by_file.values())
    checks: list[CheckResult] = []

    # 1) Legacy SLO names removed
    legacy = re.findall(r"\b(extraction_time_p95|layout_time_p95|render_time_p95|e2e_time_p95)\b", all_text)
    checks.append(
        CheckResult(
            "Legacy SLO names removed",
            len(legacy) == 0,
            "found=" + (", ".join(sorted(set(legacy))) if legacy else "none"),
        )
    )

    # 2) Canonical stage/E2E budgets aligned
    expectations = {
        docs_dir / "05_AI_Engines" / "Four_Stage_Pipeline_V2.md": [
            "Stage 1 - Extraction",
            "Stage 2 - Layout/Mapping",
            "Stage 3 - Erase/Inpaint",
            "Stage 4 - Render/Composition",
            "<= 15000 ms",
        ],
        docs_dir / "08_Testing_QA" / "Quality_Assurance.md": [
            "<= 3000 ms",
            "<= 2000 ms",
            "<= 5000 ms",
            "<= 4000 ms",
            "<= 1000 ms",
            "<= 15000 ms",
        ],
        docs_dir / "07_Infrastructure_DevOps" / "Deployment.md": [
            "<= 3000 ms",
            "<= 2000 ms",
            "<= 5000 ms",
            "<= 4000 ms",
            "<= 1000 ms",
            "<= 15000 ms",
        ],
    }
    missing_budget: list[str] = []
    for file_path, tokens in expectations.items():
        content = text_by_file.get(file_path, "")
        for token in tokens:
            if token not in content:
                missing_budget.append(f"{rel(root, file_path)} missing {token}")
    checks.append(
        CheckResult(
            "Canonical stage/E2E budgets aligned",
            len(missing_budget) == 0,
            "ok" if not missing_budget else "; ".join(missing_budget),
        )
    )

    # 3) Release scorecard thresholds propagated
    threshold_hits = [
        rel(root, p)
        for p, text in text_by_file.items()
        if "3.5/5" in text and "4.2/5" in text
    ]
    checks.append(
        CheckResult(
            "Release scorecard thresholds propagated",
            len(threshold_hits) >= 8,
            f"files={len(threshold_hits)}",
        )
    )

    # 4) Deterministic manifest coverage
    manifest_hits = {
        rel(root, p)
        for p, text in text_by_file.items()
        if "deterministic_manifest" in text or "deterministicManifest" in text
    }
    required_manifest = {
        "docs/05_AI_Engines/Four_Stage_Pipeline_V2.md",
        "docs/04_API_Contracts/Schemas.md",
        "docs/04_API_Contracts/openapi.md",
        "docs/03_Database_Design/Database_Schema.md",
        "docs/08_Testing_QA/Quality_Assurance.md",
        "docs/07_Infrastructure_DevOps/Deployment.md",
    }
    missing_manifest = sorted(required_manifest - manifest_hits)
    checks.append(
        CheckResult(
            "Deterministic manifest coverage",
            not missing_manifest,
            "ok" if not missing_manifest else ", ".join(missing_manifest),
        )
    )

    # 5) Webhook signing and anti-replay specified
    openapi = text_by_file.get(docs_dir / "04_API_Contracts" / "openapi.md", "")
    webhook_ok = all(
        token in openapi
        for token in ["X-Signature-Timestamp", "X-Signature", "HMAC-SHA256", "chống replay"]
    )
    checks.append(
        CheckResult(
            "Webhook signing and anti-replay specified",
            webhook_ok,
            "openapi headers + rules",
        )
    )

    # 6) No pseudo-secret token placeholders
    bad_token_patterns = [r"REDACTED_TOKEN_[A-Z0-9]+", r"Bearer \[REDACTED"]
    offenders: list[str] = []
    for p, text in text_by_file.items():
        if any(re.search(pattern, text) for pattern in bad_token_patterns):
            offenders.append(rel(root, p))
    checks.append(
        CheckResult(
            "No pseudo-secret token placeholders",
            len(offenders) == 0,
            "offenders=" + (", ".join(offenders) if offenders else "none"),
        )
    )

    # 7) Canonical anchor contract consistency
    anchor_files = [
        docs_dir / "04_API_Contracts" / "Schemas.md",
        docs_dir / "04_API_Contracts" / "Enums_and_Error_Registry.md",
        docs_dir / "04_API_Contracts" / "openapi.md",
        docs_dir / "02_Architecture" / "Data_Flow_and_States.md",
    ]
    anchor_missing = [rel(root, p) for p in anchor_files if "[Text]{#block_id}" not in text_by_file.get(p, "")]
    checks.append(
        CheckResult(
            "Canonical anchor contract consistency",
            len(anchor_missing) == 0,
            "ok" if not anchor_missing else ", ".join(anchor_missing),
        )
    )

    # 8) No non-canonical lifecycle enum values in enum tables
    status_suspect = [
        rel(root, p)
        for p, text in text_by_file.items()
        if re.search(r"\|\s*`(PROCESSING|NORMALIZING)`\s*\|", text)
    ]
    checks.append(
        CheckResult(
            "No non-canonical lifecycle enum values",
            len(status_suspect) == 0,
            "ok" if not status_suspect else ", ".join(status_suspect),
        )
    )

    return checks


def build_report(checks: list[CheckResult]) -> str:
    passed = sum(1 for c in checks if c.passed)
    total = len(checks)
    failed = total - passed

    lines = [
        "# Consistency Checklist Report (Automated)",
        "",
        f"- Date: {date.today().isoformat()}",
        "- Scope: `docs/**/*.md`",
        f"- Result: {passed}/{total} checks passed, {failed} failed",
        "",
        "| Check | Status | Details |",
        "| :--- | :---: | :--- |",
    ]
    for check in checks:
        lines.append(
            f"| {check.name} | {'PASS' if check.passed else 'FAIL'} | {check.details} |"
        )
    lines.append("")
    lines.append("## Action Required")
    if failed:
        for check in checks:
            if not check.passed:
                lines.append(f"- {check.name}: {check.details}")
    else:
        lines.append("- None. Consistency gate passed for current rule set.")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run docs consistency checklist.")
    parser.add_argument(
        "--no-write-report",
        action="store_true",
        help="Do not write markdown report file.",
    )
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    docs_dir = root / "docs"
    report_file = docs_dir / "00_Documentation_Standards" / "Consistency_Checklist_Report.md"

    text_by_file = collect_markdown(docs_dir)
    checks = run_checks(root, docs_dir, text_by_file)
    report = build_report(checks)

    if not args.no_write_report:
        report_file.write_text(report, encoding="utf-8")

    print(report)

    return 0 if all(c.passed for c in checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
