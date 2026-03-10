#!/usr/bin/env python3
"""Security baseline checks for secrets, SCA readiness, and license posture.

This command is intentionally deterministic and offline-friendly for the current
TextBridge repository state (docs/scripts-first workspace). It fails closed on
critical findings from secret scanning and records SCA/license capability status
as evidence for RC packs.
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_DIR = ROOT / "artifacts" / "rc" / "_release_tag_" / "security"

TEXT_EXTENSIONS = {
    ".md",
    ".txt",
    ".yaml",
    ".yml",
    ".json",
    ".py",
    ".toml",
    ".ini",
    ".cfg",
    ".sh",
    ".ps1",
}

SKIP_DIRS = {
    "artifacts",
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    ".mypy_cache",
    ".pytest_cache",
}


@dataclass
class Finding:
    check: str
    severity: str
    rule: str
    file: str
    line: int
    snippet: str


@dataclass
class CheckOutcome:
    name: str
    status: str
    summary: str
    critical_count: int


SECRET_RULES = [
    ("private_key", "critical", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    ("aws_access_key_id", "critical", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("github_pat", "critical", re.compile(r"\bghp_[A-Za-z0-9]{36}\b")),
    ("github_fine_grained_pat", "critical", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("slack_token", "critical", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
]


def iter_text_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.suffix.lower() in TEXT_EXTENSIONS:
            files.append(path)
    return sorted(files)


def run_secret_scan(root: Path) -> tuple[CheckOutcome, list[Finding]]:
    findings: list[Finding] = []
    for file_path in iter_text_files(root):
        rel = file_path.relative_to(root).as_posix()
        text = file_path.read_text(encoding="utf-8", errors="replace")
        for idx, line in enumerate(text.splitlines(), start=1):
            for rule_name, severity, pattern in SECRET_RULES:
                if not pattern.search(line):
                    continue
                findings.append(
                    Finding(
                        check="secret_scan",
                        severity=severity,
                        rule=rule_name,
                        file=rel,
                        line=idx,
                        snippet=line.strip()[:160],
                    )
                )

    critical_count = sum(1 for finding in findings if finding.severity == "critical")
    status = "pass" if critical_count == 0 else "fail"
    summary = "No critical secret findings" if critical_count == 0 else f"Critical findings: {critical_count}"
    return CheckOutcome("secret_scan", status, summary, critical_count), findings


def detect_manifest_files(root: Path) -> list[str]:
    globs = [
        "**/package.json",
        "**/pnpm-lock.yaml",
        "**/requirements*.txt",
        "**/pyproject.toml",
        "**/poetry.lock",
    ]
    found: set[str] = set()
    for pattern in globs:
        for item in root.glob(pattern):
            if any(part in SKIP_DIRS for part in item.parts):
                continue
            if item.is_file():
                found.add(item.relative_to(root).as_posix())
    return sorted(found)


def run_sca_readiness(root: Path) -> CheckOutcome:
    manifests = detect_manifest_files(root)
    if not manifests:
        return CheckOutcome(
            name="sca_readiness",
            status="pass_with_note",
            summary="No package manifests detected; SCA vulnerability execution not applicable in this docs/scripts repo state.",
            critical_count=0,
        )

    return CheckOutcome(
        name="sca_readiness",
        status="pass",
        summary=f"Manifest surface detected ({len(manifests)} files): {', '.join(manifests)}",
        critical_count=0,
    )


def run_license_readiness(root: Path) -> CheckOutcome:
    matrix_path = root / "docs" / "07_Infrastructure_DevOps" / "Monorepo_Dependency_Matrix.md"
    if not matrix_path.is_file():
        return CheckOutcome(
            name="license_readiness",
            status="fail",
            summary="Missing dependency matrix source for license baseline mapping.",
            critical_count=1,
        )

    text = matrix_path.read_text(encoding="utf-8", errors="replace")
    has_version_pin_signal = bool(re.search(r'"[A-Za-z0-9@/_-]+"\s*:\s*"\d+\.\d+\.\d+', text))
    if not has_version_pin_signal:
        return CheckOutcome(
            name="license_readiness",
            status="fail",
            summary="Dependency matrix does not show pinned dependency versions for baseline license scope.",
            critical_count=1,
        )

    return CheckOutcome(
        name="license_readiness",
        status="pass",
        summary="Dependency matrix includes pinned dependency baselines for license scope mapping.",
        critical_count=0,
    )


def build_markdown_report(
    generated_at: str,
    outcomes: list[CheckOutcome],
    findings: list[Finding],
    critical_findings_open: int,
) -> str:
    overall = "PASS" if critical_findings_open == 0 else "FAIL"
    lines = [
        "# Security Checks Report",
        "",
        f"- Generated at: {generated_at}",
        "- Scope: secret scan + SCA/license readiness",
        f"- Result: {overall}",
        f"- critical_findings_open: {critical_findings_open}",
        "",
        "## Check Outcomes",
        "",
        "| Check | Status | Summary |",
        "| :-- | :-- | :-- |",
    ]

    for item in outcomes:
        lines.append(f"| `{item.name}` | `{item.status}` | {item.summary} |")

    lines.extend(["", "## Secret Findings", ""]) 
    if not findings:
        lines.append("- None")
    else:
        for finding in findings:
            lines.append(
                f"- `{finding.severity}` `{finding.rule}` at `{finding.file}:{finding.line}` -> `{finding.snippet}`"
            )

    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run security baseline checks and write reports.")
    parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help="Directory for security report artifacts.",
    )
    args = parser.parse_args()

    generated_at = datetime.now(timezone.utc).isoformat()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    secret_outcome, findings = run_secret_scan(ROOT)
    sca_outcome = run_sca_readiness(ROOT)
    license_outcome = run_license_readiness(ROOT)
    outcomes = [secret_outcome, sca_outcome, license_outcome]

    critical_findings_open = sum(item.critical_count for item in outcomes)
    status = "pass" if critical_findings_open == 0 else "fail"

    payload = {
        "generated_at": generated_at,
        "status": status,
        "critical_findings_open": critical_findings_open,
        "checks": [asdict(item) for item in outcomes],
        "findings": [asdict(item) for item in findings],
        "artifact_pointers": {
            "security_checks_md": (output_dir / "security_checks.md").relative_to(ROOT).as_posix(),
            "security_checks_json": (output_dir / "security_checks.json").relative_to(ROOT).as_posix(),
            "webhook_security_report": "artifacts/rc/_release_tag_/security/webhook_security_report.md",
            "log_redaction_report": "artifacts/rc/_release_tag_/security/log_redaction_report.md",
        },
    }

    md_path = output_dir / "security_checks.md"
    json_path = output_dir / "security_checks.json"
    md_path.write_text(
        build_markdown_report(generated_at, outcomes, findings, critical_findings_open),
        encoding="utf-8",
    )
    json_path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    print(f"Security checks completed: status={status}, critical_findings_open={critical_findings_open}")
    print(f"Report: {md_path.relative_to(ROOT).as_posix()}")
    print(f"Report JSON: {json_path.relative_to(ROOT).as_posix()}")
    return 0 if status == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
