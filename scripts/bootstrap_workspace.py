#!/usr/bin/env python3
"""One-command local workspace bootstrap for TextBridge foundation tasks."""

from __future__ import annotations

import argparse
import platform
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


MIN_RAM_GB = 7.5


@dataclass
class StepResult:
    name: str
    passed: bool
    details: str


def detect_total_ram_gb() -> float | None:
    """Best-effort total RAM detection in GiB."""
    try:
        if sys.platform.startswith("linux"):
            page_size = int(subprocess.check_output(["getconf", "PAGESIZE"], text=True).strip())
            phys_pages = int(subprocess.check_output(["getconf", "_PHYS_PAGES"], text=True).strip())
            return (page_size * phys_pages) / (1024 ** 3)
        if sys.platform == "darwin":
            total_bytes = int(subprocess.check_output(["sysctl", "-n", "hw.memsize"], text=True).strip())
            return total_bytes / (1024 ** 3)
        if sys.platform in {"win32", "cygwin"}:
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            ok = ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
            if ok:
                return stat.ullTotalPhys / (1024 ** 3)
    except Exception:
        return None
    return None


def run_preflight_checks(repo_root: Path) -> tuple[bool, str]:
    scripts_dir = repo_root / "scripts"
    checks: list[tuple[str, list[str]]] = [
        ("check_docs_consistency.py", []),
        ("validate_jsonschemas.py", []),
    ]

    failed: list[str] = []
    for script_name, args in checks:
        script = scripts_dir / script_name
        if not script.is_file():
            failed.append(f"missing {script_name}")
            continue
        command = [sys.executable, str(script)] + args
        result = subprocess.run(command, cwd=repo_root)
        if result.returncode != 0:
            failed.append(f"{script_name}:exit {result.returncode}")

    if failed:
        return False, "; ".join(failed)
    return True, "check_docs_consistency.py + validate_jsonschemas.py passed"


def build_report(results: list[StepResult], total_ram_gb: float | None, checks_ran: bool) -> str:
    passed = sum(1 for item in results if item.passed)
    total = len(results)
    lines = [
        "# Workspace Bootstrap Setup Log",
        "",
        f"- Timestamp (UTC): {datetime.now(timezone.utc).isoformat()}",
        f"- Platform: {platform.platform()}",
        f"- Python: {sys.version.split()[0]}",
        f"- RAM (GiB): {total_ram_gb:.2f}" if total_ram_gb is not None else "- RAM (GiB): unknown",
        f"- Preflight checks executed: {'yes' if checks_ran else 'no'}",
        f"- Result: {passed}/{total} steps passed",
        "",
        "| Step | Status | Details |",
        "| :--- | :---: | :--- |",
    ]
    for item in results:
        lines.append(f"| {item.name} | {'PASS' if item.passed else 'FAIL'} | {item.details} |")
    lines.append("")
    return "\n".join(lines)


def bootstrap(repo_root: Path, skip_checks: bool, output: Path) -> int:
    results: list[StepResult] = []

    docs_exists = (repo_root / "docs").is_dir()
    results.append(
        StepResult(
            name="Repository structure",
            passed=docs_exists,
            details="docs/ exists" if docs_exists else "docs/ directory missing",
        )
    )

    total_ram_gb = detect_total_ram_gb()
    ram_ok = total_ram_gb is None or total_ram_gb >= MIN_RAM_GB
    details = "RAM detection unavailable; continuing" if total_ram_gb is None else f"detected {total_ram_gb:.2f} GiB"
    if total_ram_gb is not None and total_ram_gb < MIN_RAM_GB:
        details += f" (< {MIN_RAM_GB:.0f} GiB minimum)"
    results.append(StepResult(name="8GB profile check", passed=ram_ok, details=details))

    checks_ran = not skip_checks
    if skip_checks:
        results.append(StepResult(name="Preflight checks", passed=True, details="skipped by flag"))
    else:
        checks_ok, checks_details = run_preflight_checks(repo_root)
        results.append(StepResult(name="Preflight checks", passed=checks_ok, details=checks_details))

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(build_report(results, total_ram_gb, checks_ran), encoding="utf-8")

    all_passed = all(item.passed for item in results)
    print(output.as_posix())
    print("OK: workspace bootstrap passed" if all_passed else "FAIL: workspace bootstrap failed")
    return 0 if all_passed else 1


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Bootstrap TextBridge workspace in one command")
    parser.add_argument(
        "--output",
        default="artifacts/setup/workspace_setup_log.md",
        help="Path to setup log output",
    )
    parser.add_argument(
        "--skip-checks",
        action="store_true",
        help="Skip preflight checks (for dry-run troubleshooting)",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    repo_root = Path(__file__).resolve().parents[1]
    output = repo_root / args.output
    return bootstrap(repo_root=repo_root, skip_checks=args.skip_checks, output=output)


if __name__ == "__main__":
    raise SystemExit(main())
