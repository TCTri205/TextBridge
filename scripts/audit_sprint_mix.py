#!/usr/bin/env python3
"""Audit must-have vs stretch story points by sprint from Beads issues.

Reads `.beads/issues.jsonl`, selects Story issues by `external_ref` pattern `E*-S*`,
then aggregates story points by sprint and delivery class (`must-have` / `stretch`).

Primary sources:
- Sprint: story label `S<digit>`; fallback to description line `Target sprint: S*`
- Delivery class: labels `must-have` or `stretch`
- Story points: description line `Owner/QA/SP: ... / <n>.`

Exit code:
- 0 when audit succeeds (or only warnings in non-strict mode)
- 1 when strict validation fails or threshold is violated
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path


STORY_REF_RE = re.compile(r"E\d+-S\d+$")
SPRINT_LABEL_RE = re.compile(r"S\d+$")
SPRINT_DESC_RE = re.compile(r"Target sprint:\s*(S\d+)", re.IGNORECASE)
SP_DESC_RE = re.compile(r"Owner/QA/SP:\s*.+?/\s*(\d+)\.")

PROFILE_PRESETS: dict[str, tuple[int | None, int | None]] = {
    "none": (None, None),
    "solo-ideal": (16, 4),
    "solo-tight": (18, 13),
    "solo-current": (23, 18),
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Audit must-have vs stretch SP per sprint from .beads/issues.jsonl"
    )
    parser.add_argument(
        "--issues",
        default=".beads/issues.jsonl",
        help="Path to issues.jsonl (default: .beads/issues.jsonl)",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Fail when sprint/class/SP metadata is missing or ambiguous",
    )
    parser.add_argument(
        "--profile",
        choices=sorted(PROFILE_PRESETS.keys()),
        default="none",
        help=(
            "Optional threshold preset. "
            "solo-ideal=16/4, solo-tight=18/13, solo-current=23/18"
        ),
    )
    parser.add_argument(
        "--sprint",
        action="append",
        default=[],
        help="Optional sprint filter (repeatable), e.g. --sprint S6 --sprint S7",
    )
    parser.add_argument(
        "--max-must-have-sp",
        type=int,
        default=None,
        help="Optional threshold: fail/warn when must-have SP exceeds this value",
    )
    parser.add_argument(
        "--max-stretch-sp",
        type=int,
        default=None,
        help="Optional threshold: fail/warn when stretch SP exceeds this value",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON summary",
    )
    return parser.parse_args()


def load_rows(path: Path) -> list[dict]:
    rows: list[dict] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows


def sprint_from_issue(issue: dict) -> str | None:
    labels = issue.get("labels") or []
    sprint_labels = [x for x in labels if isinstance(x, str) and SPRINT_LABEL_RE.fullmatch(x)]
    if len(sprint_labels) == 1:
        return sprint_labels[0]
    if len(sprint_labels) > 1:
        return None

    desc = issue.get("description") or ""
    m = SPRINT_DESC_RE.search(desc)
    if m:
        return m.group(1)
    return None


def delivery_class_from_issue(issue: dict) -> str | None:
    labels = set(issue.get("labels") or [])
    has_must = "must-have" in labels
    has_stretch = "stretch" in labels
    if has_must and has_stretch:
        return None
    if has_must:
        return "must-have"
    if has_stretch:
        return "stretch"
    return None


def sp_from_issue(issue: dict) -> int | None:
    desc = issue.get("description") or ""
    m = SP_DESC_RE.search(desc)
    if not m:
        return None
    try:
        return int(m.group(1))
    except ValueError:
        return None


def sprint_sort_key(sprint: str) -> tuple[int, str]:
    if not sprint.startswith("S"):
        return (10_000, sprint)
    try:
        return (int(sprint[1:]), sprint)
    except ValueError:
        return (10_000, sprint)


def main() -> int:
    args = parse_args()
    path = Path(args.issues)
    if not path.is_file():
        print(f"ERROR: issues file not found: {path}", file=sys.stderr)
        return 1

    if args.profile != "none":
        preset_must, preset_stretch = PROFILE_PRESETS[args.profile]
        if args.max_must_have_sp is None:
            args.max_must_have_sp = preset_must
        if args.max_stretch_sp is None:
            args.max_stretch_sp = preset_stretch

    rows = load_rows(path)
    stories = [
        r
        for r in rows
        if STORY_REF_RE.fullmatch((r.get("external_ref") or "").strip())
    ]

    by_sprint: dict[str, dict[str, int]] = defaultdict(
        lambda: {
            "must_sp": 0,
            "stretch_sp": 0,
            "must_count": 0,
            "stretch_count": 0,
        }
    )

    missing_sprint: list[str] = []
    missing_class: list[str] = []
    missing_sp: list[str] = []

    for story in stories:
        ref = story.get("external_ref") or "<unknown>"
        sprint = sprint_from_issue(story)
        clazz = delivery_class_from_issue(story)
        sp = sp_from_issue(story)

        if sprint is None:
            missing_sprint.append(ref)
            continue
        if clazz is None:
            missing_class.append(ref)
            continue
        if sp is None:
            missing_sp.append(ref)
            continue

        bucket = by_sprint[sprint]
        if clazz == "must-have":
            bucket["must_sp"] += sp
            bucket["must_count"] += 1
        else:
            bucket["stretch_sp"] += sp
            bucket["stretch_count"] += 1

    requested_sprints = {s.upper() for s in args.sprint}
    all_sprints = sorted(by_sprint.keys(), key=sprint_sort_key)
    selected_sprints = [
        s for s in all_sprints if (not requested_sprints or s in requested_sprints)
    ]
    missing_requested_sprints = sorted(requested_sprints - set(all_sprints), key=sprint_sort_key)

    table_rows: list[dict] = []
    for sprint in selected_sprints:
        row = by_sprint[sprint]
        total = row["must_sp"] + row["stretch_sp"]
        table_rows.append(
            {
                "sprint": sprint,
                "must_have_sp": row["must_sp"],
                "stretch_sp": row["stretch_sp"],
                "total_sp": total,
                "must_have_stories": row["must_count"],
                "stretch_stories": row["stretch_count"],
            }
        )

    threshold_violations: list[str] = []
    for row in table_rows:
        sprint_name = row["sprint"]
        if args.max_must_have_sp is not None and row["must_have_sp"] > args.max_must_have_sp:
            threshold_violations.append(
                f"{sprint_name}:must_have_sp={row['must_have_sp']}>{args.max_must_have_sp}"
            )
        if args.max_stretch_sp is not None and row["stretch_sp"] > args.max_stretch_sp:
            threshold_violations.append(
                f"{sprint_name}:stretch_sp={row['stretch_sp']}>{args.max_stretch_sp}"
            )

    warnings: list[str] = []
    if missing_sprint:
        warnings.append(f"missing_sprint={len(missing_sprint)}")
    if missing_class:
        warnings.append(f"missing_delivery_class={len(missing_class)}")
    if missing_sp:
        warnings.append(f"missing_story_points={len(missing_sp)}")
    if missing_requested_sprints:
        warnings.append(f"requested_sprint_not_found={len(missing_requested_sprints)}")

    result = {
        "issues_file": path.as_posix(),
        "stories_scanned": len(stories),
        "sprints": table_rows,
        "warnings": warnings,
        "missing_sprint_refs": missing_sprint,
        "missing_delivery_class_refs": missing_class,
        "missing_story_points_refs": missing_sp,
        "missing_requested_sprints": missing_requested_sprints,
        "threshold_violations": threshold_violations,
        "thresholds": {
            "max_must_have_sp": args.max_must_have_sp,
            "max_stretch_sp": args.max_stretch_sp,
        },
    }

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("# Sprint Mix Audit (Stories Only)")
        print(f"- Issues file: {path.as_posix()}")
        print(f"- Stories scanned: {len(stories)}")
        if requested_sprints:
            print("- Sprint filter: " + ", ".join(sorted(requested_sprints, key=sprint_sort_key)))
        if args.profile != "none":
            print(f"- Threshold profile: {args.profile}")
        if args.max_must_have_sp is not None:
            print(f"- Max must-have SP: {args.max_must_have_sp}")
        if args.max_stretch_sp is not None:
            print(f"- Max stretch SP: {args.max_stretch_sp}")

        print("\n| Sprint | Must-have SP | Stretch SP | Total SP | Must Stories | Stretch Stories |")
        print("| :-- | --: | --: | --: | --: | --: |")
        for row in table_rows:
            print(
                f"| {row['sprint']} | {row['must_have_sp']} | {row['stretch_sp']} | {row['total_sp']} | "
                f"{row['must_have_stories']} | {row['stretch_stories']} |"
            )

        if warnings:
            print("\n## Audit Warnings")
            for warning in warnings:
                print(f"- {warning}")
            if missing_sprint:
                print("- sample missing sprint: " + ", ".join(missing_sprint[:10]))
            if missing_class:
                print("- sample missing class: " + ", ".join(missing_class[:10]))
            if missing_sp:
                print("- sample missing SP: " + ", ".join(missing_sp[:10]))
            if missing_requested_sprints:
                print("- requested sprints not found: " + ", ".join(missing_requested_sprints))

        if threshold_violations:
            print("\n## Threshold Violations")
            for violation in threshold_violations:
                print(f"- {violation}")

    if args.strict and (warnings or threshold_violations):
        if not args.json:
            print("\nFAIL: strict mode failed due to metadata gaps or threshold violations.")
        return 1

    if not args.json:
        print("\nPASS: sprint mix audit completed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
