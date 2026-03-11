#!/usr/bin/env python3
"""Central entrypoint for repository validation checks.

Profiles:
- full (default): docs, links, plan coverage, markdown format, optional index sync.
- preflight: sprint/session readiness gates (no formatter step).
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def run_script(script_path: Path, args: list[str]) -> bool:
    """Run a Python script and return True if it succeeds (exit code 0)."""
    print("\n==============================================")
    print(f"Running: {script_path.name} {' '.join(args)}")
    print("==============================================\n")
    
    cmd = [sys.executable, str(script_path)] + args
    result = subprocess.run(cmd)
    
    return result.returncode == 0


def build_checkers(args: argparse.Namespace, scripts_dir: Path) -> list[tuple[Path, list[str]]]:
    docs_dir = args.directory
    base = [
        (scripts_dir / "check_docs_consistency.py", []),
        (scripts_dir / "check_contract_drift.py", []),
        (
            scripts_dir / "audit_runtime_task_alignment.py",
            [
                "--strict",
                "--output-json",
                "artifacts/ci/runtime_task_alignment_report.json",
                "--output-md",
                "artifacts/ci/runtime_task_alignment_report.md",
            ],
        ),
        (scripts_dir / "verify_markdown_links.py", [docs_dir]),
        (scripts_dir / "check_plan_coverage.py", []),
        (scripts_dir / "audit_sprint_mix.py", ["--profile", "solo-current"]),
        (scripts_dir / "validate_jsonschemas.py", []),
    ]

    if args.profile == "preflight":
        checkers = list(base)
    else:
        checkers = list(base)
        format_args = [docs_dir]
        if not args.fix:
            format_args.insert(0, "--check")
        checkers.append((scripts_dir / "format_markdown.py", format_args))
        if args.fix:
            checkers.append((scripts_dir / "sync_docs_index.py", [docs_dir]))

    if args.rc_tag:
        checkers.append((scripts_dir / "check_rc_evidence_pack.py", [args.rc_tag]))

    return checkers


def main() -> int:
    parser = argparse.ArgumentParser(description="Run project validation checks.")
    parser.add_argument(
        "--profile",
        choices=["full", "preflight"],
        default="full",
        help=(
            "Check profile to run. "
            "'full' includes markdown format checks; "
            "'preflight' runs sprint/session readiness gates only."
        ),
    )
    parser.add_argument("--fix", action="store_true", help="Auto-fix format issues if possible")
    parser.add_argument(
        "--rc-tag",
        default=None,
        help="Optional RC tag to validate artifacts/rc/<tag> completeness",
    )
    parser.add_argument("directory", nargs="?", default="docs", help="Directory to check")
    args = parser.parse_args()

    scripts_dir = Path(__file__).resolve().parent
    checkers = build_checkers(args, scripts_dir)

    print(f"Profile: {args.profile}")

    all_passed = True
    for script_path, script_args in checkers:
        if not script_path.is_file():
            print(f"Script not found: {script_path}", file=sys.stderr)
            continue
            
        success = run_script(script_path, script_args)
        if not success:
            all_passed = False

    print("\n==============================================")
    if all_passed:
        print("OK: ALL CHECKS PASSED.")
        return 0
    else:
        print("FAIL: SOME CHECKS FAILED.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
