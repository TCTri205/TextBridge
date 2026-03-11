#!/usr/bin/env python3
"""Story-scoped Tier-1 suite inventory and runner for E8-S2."""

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
    "anchor_mapping",
    "adapter_fidelity",
    "render_safety",
    "determinism_semantics",
    "race_lease_idempotency",
    "snapshot_conflict",
    "memory_pressure",
)
PREREQUISITE_STORIES = (
    {
        "story": "E3-S4",
        "reason": "Render submit idempotency and single-active-job semantics.",
    },
    {
        "story": "E4-S4",
        "reason": "Deterministic reading-order confidence gate for manga flows.",
    },
    {
        "story": "E5-S2",
        "reason": "Deterministic fallback chain and seam-check behavior.",
    },
    {
        "story": "E5-S6",
        "reason": "Manifest audit evidence must be cited during final Tier-1 closure.",
    },
    {
        "story": "E5-S7",
        "reason": "Near-OOM retry and soft circuit-breaker semantics for G-10.",
    },
    {
        "story": "E6-S2",
        "reason": "baseSnapshotId conflict handling for layout persistence safety.",
    },
)
SHARED_ARTIFACT_KEYS = {
    "tier1_summary": "artifacts/rc/{release_tag}/qa/tier1_summary.md",
    "determinism_report": "artifacts/rc/{release_tag}/ai/determinism_report.md",
    "manifest_audit": "artifacts/rc/{release_tag}/ai/manifest_audit.md",
    "memory_pressure_report": "artifacts/rc/{release_tag}/qa/memory_pressure_report.md",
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
            key: SHARED_ARTIFACT_KEYS[key].format(release_tag=release_tag)
            for key in self.artifact_keys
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
        suite_id="anchor_mapping",
        title="Anchor and mapping integrity",
        gate_ids=("G-07",),
        test_files=(
            "tests/test_canonical_anchor_invariants.py",
            "tests/test_layout_stage2_invariants.py",
        ),
        artifact_keys=("tier1_summary", "determinism_report"),
        upstream_story_refs=("E4-S4",),
        notes="Covers deterministic anchor normalization, validator ordering, and Stage 2 layout ordering.",
    ),
    SuiteDefinition(
        suite_id="adapter_fidelity",
        title="Adapter fidelity",
        gate_ids=("G-07",),
        test_files=("tests/test_provider_adapter_invariants.py",),
        artifact_keys=("tier1_summary", "determinism_report"),
        upstream_story_refs=("E5-S2",),
        notes="Validates canonical provider normalization against the 8GB runtime envelope.",
    ),
    SuiteDefinition(
        suite_id="render_safety",
        title="Render safety",
        gate_ids=("G-07",),
        test_files=(
            "tests/test_stage3_inpaint_invariants.py",
            "tests/test_stage4_fit_policy_invariants.py",
        ),
        artifact_keys=("tier1_summary", "determinism_report", "manifest_audit"),
        upstream_story_refs=("E5-S2", "E5-S6"),
        notes="Locks fallback-chain, overflow, and manifest-completeness checks for render semantics.",
    ),
    SuiteDefinition(
        suite_id="determinism_semantics",
        title="Determinism semantics",
        gate_ids=("G-07",),
        test_files=("tests/test_golden_set_mvp.py",),
        artifact_keys=("tier1_summary", "determinism_report", "manifest_audit"),
        upstream_story_refs=("E4-S4", "E5-S6"),
        notes="Keeps the MVP golden-set minimum and manifest-linked determinism evidence inputs intact.",
    ),
    SuiteDefinition(
        suite_id="race_lease_idempotency",
        title="Race, lease, and idempotency",
        gate_ids=("G-07", "G-10"),
        test_files=(
            "tests/test_render_job_invariants.py",
            "tests/test_lease_fencing_invariants.py",
        ),
        artifact_keys=("tier1_summary",),
        upstream_story_refs=("E3-S4",),
        notes="Exercises submit-replay, single-active-job, reclaim, fencing, and stale-owner rejection paths.",
    ),
    SuiteDefinition(
        suite_id="snapshot_conflict",
        title="Snapshot conflict safety",
        gate_ids=("G-07",),
        test_files=("tests/test_snapshot_lifecycle_invariants.py",),
        artifact_keys=("tier1_summary",),
        upstream_story_refs=("E6-S2",),
        notes="Preserves baseSnapshotId conflict handling and read-only transitions during render.",
    ),
    SuiteDefinition(
        suite_id="memory_pressure",
        title="Memory pressure and OOM safety",
        gate_ids=("G-10",),
        test_files=("tests/test_render_worker_memory_pressure.py",),
        artifact_keys=("tier1_summary", "memory_pressure_report"),
        upstream_story_refs=("E5-S7",),
        notes="Confirms retry-stop policy, soft circuit breaker behavior, and deterministic degrade mode.",
    ),
)


def _artifact_paths(release_tag: str) -> dict[str, str]:
    return {
        key: template.format(release_tag=release_tag)
        for key, template in SHARED_ARTIFACT_KEYS.items()
    }


def build_story_plan(release_tag: str = DEFAULT_RELEASE_TAG) -> dict[str, object]:
    return {
        "story": "E8-S2",
        "issueId": "TextBridge-urf.9.2.2",
        "releaseTag": release_tag,
        "goal": (
            "Build the Tier-1 execution substrate for anchor, adapter, render, "
            "determinism, race/lease/idempotency, snapshot conflict, and memory safety."
        ),
        "boundary": {
            "gateRisk": ["G-07", "G-10"],
            "qaBaseline": "cpu-8gb",
            "capacityDeferredTo": "E8-S3",
            "sequencingConstraint": (
                "Final Tier-1 closure must cite the E5-S6 manifest audit with artifact id, "
                "commit SHA, and runtime profile."
            ),
        },
        "artifacts": _artifact_paths(release_tag),
        "prerequisiteStories": list(PREREQUISITE_STORIES),
        "suites": [suite.to_payload(release_tag) for suite in SUITE_DEFINITIONS],
    }


def _suite_map() -> dict[str, SuiteDefinition]:
    return {suite.suite_id: suite for suite in SUITE_DEFINITIONS}


def select_suites(selected_suite_ids: list[str] | None = None) -> list[SuiteDefinition]:
    if not selected_suite_ids:
        return list(SUITE_DEFINITIONS)

    by_id = _suite_map()
    selected: list[SuiteDefinition] = []
    for suite_id in selected_suite_ids:
        suite = by_id.get(suite_id)
        if suite is None:
            raise ValueError(f"Unknown suite id: {suite_id}")
        selected.append(suite)
    return selected


def validate_story_plan(root: Path = ROOT, release_tag: str = DEFAULT_RELEASE_TAG) -> list[str]:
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

    prerequisite_ids = {item["story"] for item in plan["prerequisiteStories"]}
    expected_prerequisites = {item["story"] for item in PREREQUISITE_STORIES}
    if prerequisite_ids != expected_prerequisites:
        errors.append(
            "prerequisite story drift: expected "
            f"{sorted(expected_prerequisites)}, found {sorted(prerequisite_ids)}"
        )

    artifacts = plan["artifacts"]
    for key in SHARED_ARTIFACT_KEYS:
        if key not in artifacts:
            errors.append(f"missing shared artifact key: {key}")

    for suite in SUITE_DEFINITIONS:
        for relative_path in suite.test_files:
            if not (root / relative_path).is_file():
                errors.append(f"missing test file: {relative_path}")

        if not suite.artifact_keys:
            errors.append(f"suite missing artifact mapping: {suite.suite_id}")

        for artifact_key in suite.artifact_keys:
            if artifact_key not in SHARED_ARTIFACT_KEYS:
                errors.append(
                    f"suite {suite.suite_id} references unknown artifact key {artifact_key}"
                )

    return errors


def run_suites(
    *,
    selected_suite_ids: list[str] | None = None,
    execute: bool = False,
) -> dict[str, object]:
    suites = select_suites(selected_suite_ids)
    commands: list[dict[str, object]] = []
    failures: list[str] = []

    for suite in suites:
        command = suite.pytest_command()
        commands.append({"suiteId": suite.suite_id, "command": command})
        if not execute:
            continue

        result = subprocess.run(command, cwd=ROOT, check=False)
        if result.returncode != 0:
            failures.append(suite.suite_id)

    return {
        "selectedSuites": [suite.suite_id for suite in suites],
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
        f"Capacity deferred to: {plan['boundary']['capacityDeferredTo']}",
        "Suites:",
    ]
    for suite in plan["suites"]:
        lines.append(f"- {suite['suiteId']}: {suite['title']}")
        lines.append(f"  tests: {', '.join(suite['testFiles'])}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="List or execute the E8-S2 Tier-1 harness plan."
    )
    parser.add_argument(
        "--release-tag",
        default=DEFAULT_RELEASE_TAG,
        help="Release tag folder name under artifacts/rc/.",
    )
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
        help="Output format for the harness plan or run summary.",
    )
    parser.add_argument(
        "--run",
        action="store_true",
        help="Execute the selected suites instead of only printing commands.",
    )
    parser.add_argument(
        "--validate",
        action="store_true",
        help="Validate suite inventory and file references before printing output.",
    )
    args = parser.parse_args()

    if args.validate:
        errors = validate_story_plan(release_tag=args.release_tag)
        if errors:
            for error in errors:
                print(f"FAIL: {error}")
            return 1

    try:
        plan = build_story_plan(args.release_tag)
        run_summary = run_suites(
            selected_suite_ids=args.suites,
            execute=args.run,
        )
    except ValueError as error:
        print(f"FAIL: {error}")
        return 2

    payload = {
        "plan": plan,
        "run": run_summary,
    }
    if args.format == "json":
        print(json.dumps(payload, indent=2))
    else:
        print(_render_text_plan(plan))
        print(json.dumps(run_summary, indent=2))
    return 0 if run_summary["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
