#!/usr/bin/env python3
"""Story-scoped benchmark + capacity harness plan for E8-S3."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RELEASE_TAG = "_release_tag_"
REQUIRED_SUITE_IDS = (
    "stage_budget_g08",
    "e2e_latency_g09",
    "capacity_queue_g09",
)

ARTIFACT_KEYS = {
    "benchmark_report": "perf/benchmark_report_8gb.md",
    "api_capacity_report": "perf/api_capacity_report.md",
    "e2e_capacity_report": "perf/e2e_capacity_report.md",
    "variance_soak_report": "perf/variance_soak_report.md",
}


@dataclass(frozen=True)
class SuiteDefinition:
    suite_id: str
    title: str
    gate_ids: tuple[str, ...]
    test_files: tuple[str, ...]
    artifact_keys: tuple[str, ...]
    upstream_story_refs: tuple[str, ...]
    notes: str

    def pytest_command(self) -> list[str]:
        return [sys.executable, "-m", "pytest", *self.test_files]

    def to_payload(self, release_tag: str) -> dict[str, object]:
        artifacts = {
            key: f"artifacts/rc/{release_tag}/{path}"
            for key, path in ARTIFACT_KEYS.items()
        }
        return {
            "suiteId": self.suite_id,
            "title": self.title,
            "gateIds": list(self.gate_ids),
            "testFiles": list(self.test_files),
            "command": self.pytest_command(),
            "artifacts": artifacts,
            "upstreamStoryRefs": list(self.upstream_story_refs),
            "notes": self.notes,
        }


SUITE_DEFINITIONS = (
    SuiteDefinition(
        suite_id="stage_budget_g08",
        title="Stage budget (G-08) regression guardrails",
        gate_ids=("G-08",),
        test_files=(
            "tests/test_stage3_inpaint_invariants.py",
            "tests/test_stage4_fit_policy_invariants.py",
            "tests/test_layout_stage2_invariants.py",
        ),
        artifact_keys=("benchmark_report",),
        upstream_story_refs=("E3-S4",),
        notes=(
            "Validates stage-level runtime invariants used by gate G-08, "
            "covering median/p95 expectations and deterministic boundaries."
        ),
    ),
    SuiteDefinition(
        suite_id="e2e_latency_g09",
        title="E2E latency (G-09) guardrails for 8GB profile",
        gate_ids=("G-09",),
        test_files=("tests/test_canonical_anchor_invariants.py", "tests/test_stage3_inpaint_invariants.py"),
        artifact_keys=("benchmark_report", "e2e_capacity_report"),
        upstream_story_refs=("E5-S2",),
        notes=(
            "Binds E2E p95 evidence support to canonical tests that cover deterministic "
            "anchor and stage behavior on the approved baseline profile."
        ),
    ),
    SuiteDefinition(
        suite_id="capacity_queue_g09",
        title="Queue, throughput, and capacity envelope (G-09)",
        gate_ids=("G-09",),
        test_files=("tests/test_job_status_runtime_contracts.py", "tests/test_job_status_invariants.py"),
        artifact_keys=("api_capacity_report", "variance_soak_report"),
        upstream_story_refs=("E7-S5",),
        notes=(
            "Captures queue-depth/drain and throughput-facing signals required by the "
            "capacity gate and supports downstream RC capacity report generation."
        ),
    ),
)


def _artifact_paths(release_tag: str) -> dict[str, str]:
    return {
        key: f"artifacts/rc/{release_tag}/{relative_path}"
        for key, relative_path in ARTIFACT_KEYS.items()
    }


def build_story_plan(release_tag: str = DEFAULT_RELEASE_TAG) -> dict[str, object]:
    return {
        "story": "E8-S3",
        "issueId": "TextBridge-urf.9.3.2",
        "releaseTag": release_tag,
        "goal": (
            "Prepare story-owned benchmark and capacity execution instructions for G-08 and G-09 "
            "under the approved 8GB baseline, including stage budget and queue envelope evidence."
        ),
        "boundary": {
            "gateRisk": ["G-08", "G-09"],
            "qaBaseline": "cpu-8gb",
            "capacityContract": ">= 4.0 pages/min, queue max depth <= 40, e2e p95 <= 15000 ms",
            "sequencingConstraint": (
                "Use runtime outputs from E5-S9 and E7-S5 when available, but do not restate "
                "their source-of-truth thresholds."
            ),
        },
        "artifacts": _artifact_paths(release_tag),
        "prerequisiteStories": [
            {
                "story": "E5-S9",
                "reason": "Mode split and preview/export latency profile references for benchmark interpretation.",
            },
            {
                "story": "E7-S5",
                "reason": "Queue telemetry and throughput signal families required by G-09 evidence.",
            },
            {
                "story": "E8-S2",
                "reason": "Tier-1 baseline evidence is deferred and consumed by capacity interpretation.",
            },
        ],
        "suites": [suite.to_payload(release_tag) for suite in SUITE_DEFINITIONS],
    }


def validate_story_plan(release_tag: str = DEFAULT_RELEASE_TAG) -> list[str]:
    errors: list[str] = []
    plan = build_story_plan(release_tag)
    suite_ids = [suite["suiteId"] for suite in plan["suites"]]

    if tuple(suite_ids) != REQUIRED_SUITE_IDS:
        errors.append(
            "suite inventory drift: expected "
            f"{list(REQUIRED_SUITE_IDS)}, found {suite_ids}"
        )

    if len(set(suite_ids)) != len(suite_ids):
        errors.append("suite inventory contains duplicate suite ids")

    for key in ARTIFACT_KEYS:
        if key not in plan["artifacts"]:
            errors.append(f"missing artifact key: {key}")

    for suite in SUITE_DEFINITIONS:
        for relative_path in suite.test_files:
            if not (ROOT / relative_path).is_file():
                errors.append(f"missing test file: {relative_path}")

        if not suite.artifact_keys:
            errors.append(f"suite missing artifact mapping: {suite.suite_id}")

    return errors


def run_suites(
    *,
    selected_suite_ids: list[str] | None = None,
    execute: bool = False,
) -> dict[str, object]:
    by_id = {suite.suite_id: suite for suite in SUITE_DEFINITIONS}
    if selected_suite_ids:
        selected: list[SuiteDefinition] = []
        for suite_id in selected_suite_ids:
            if suite_id not in by_id:
                raise ValueError(f"Unknown suite id: {suite_id}")
            selected.append(by_id[suite_id])
    else:
        selected = list(SUITE_DEFINITIONS)

    commands: list[dict[str, object]] = []
    failures: list[str] = []
    for suite in selected:
        command = suite.pytest_command()
        commands.append({"suiteId": suite.suite_id, "command": command})
        if not execute:
            continue
        result = subprocess.run(command, cwd=ROOT, check=False)
        if result.returncode != 0:
            failures.append(suite.suite_id)

    return {
        "selectedSuites": [suite.suite_id for suite in selected],
        "commands": commands,
        "failures": failures,
        "ok": not failures,
        "executed": execute,
    }


def _render_text_plan(plan: dict[str, object]) -> str:
    lines = [
        f"Story: {plan['story']} ({plan['issueId']})",
        f"Release tag: {plan['releaseTag']}",
        f"QA baseline: {plan['boundary']['qaBaseline']}",
        f"Gate risks: {', '.join(plan['boundary']['gateRisk'])}",
        "Suites:",
    ]
    for suite in plan["suites"]:
        lines.append(f"- {suite['suiteId']}: {suite['title']}")
        lines.append(f"  tests: {', '.join(suite['testFiles'])}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="List or execute the E8-S3 benchmark + capacity harness plan."
    )
    parser.add_argument("--release-tag", default=DEFAULT_RELEASE_TAG)
    parser.add_argument(
        "--suite",
        action="append",
        dest="suites",
        help="Optional suite id to select. Repeat for multiple suites.",
    )
    parser.add_argument(
        "--format",
        choices=("json", "text"),
        default="json",
    )
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--validate", action="store_true")
    args = parser.parse_args()

    if args.validate:
        errors = validate_story_plan(args.release_tag)
        if errors:
            for error in errors:
                print(f"FAIL: {error}")
            return 1

    try:
        plan = build_story_plan(args.release_tag)
        run_summary = run_suites(selected_suite_ids=args.suites, execute=args.run)
    except ValueError as error:
        print(f"FAIL: {error}")
        return 2

    payload = {"plan": plan, "run": run_summary}
    if args.format == "json":
        print(json.dumps(payload, indent=2))
    else:
        print(_render_text_plan(plan))
        print(json.dumps(run_summary, indent=2))

    return 0 if run_summary["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
