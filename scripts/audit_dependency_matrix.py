#!/usr/bin/env python3
"""Audit dependency matrix consistency between plan and beads issues.

Policy (D-009):
- `blocked_by` is enforced as hard dependency and is FAIL-on-mismatch
- `unblocks` is derived traceability and reported as informational only
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import cast


ROOT = Path(__file__).resolve().parents[1]
PLAN_PATH = ROOT / "docs" / "implement_plan.md"
ISSUES_PATH = ROOT / ".beads" / "issues.jsonl"


def load_rows() -> list[dict]:
    rows: list[dict] = []
    for line in ISSUES_PATH.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        rows.append(json.loads(line))
    return rows


def parse_matrix(plan_text: str) -> list[tuple[str, list[str], list[str]]]:
    out: list[tuple[str, list[str], list[str]]] = []
    in_matrix = False
    for line in plan_text.splitlines():
        t = line.strip()
        if t.startswith("| Story ID | blocked_by | unblocks | criticality |"):
            in_matrix = True
            continue
        if not in_matrix:
            continue
        if not t.startswith("|"):
            if out:
                break
            continue
        if ":--" in t:
            continue

        parts = [p.strip() for p in t.strip("|").split("|")]
        if len(parts) < 3:
            continue

        story = parts[0]
        if not re.fullmatch(r"E\d+-S\d+", story):
            continue

        blocked = [
            x.strip()
            for x in parts[1].split(",")
            if re.fullmatch(r"E\d+-S\d+", x.strip())
        ]
        unblocks = [
            x.strip()
            for x in parts[2].split(",")
            if re.fullmatch(r"E\d+-S\d+", x.strip())
        ]
        out.append((story, blocked, unblocks))

    return out


def main() -> int:
    rows = load_rows()
    plan = PLAN_PATH.read_text(encoding="utf-8", errors="replace")
    matrix = parse_matrix(plan)

    id_to_ext = {r.get("id"): r.get("external_ref") for r in rows if r.get("id")}
    ext_to_id = {
        r.get("external_ref"): r.get("id") for r in rows if r.get("external_ref")
    }

    deps: dict[str, set[str]] = {}
    for r in rows:
        ext = r.get("external_ref")
        if not ext:
            continue
        s: set[str] = set()
        for d in r.get("dependencies") or []:
            dep_ext = id_to_ext.get(d.get("depends_on_id"))
            if dep_ext and re.fullmatch(r"E\d+-S\d+", dep_ext):
                s.add(dep_ext)
        deps[ext] = s

    missing_blocked_by: list[tuple[str, str, str]] = []
    missing_unblocks: list[tuple[str, str, str]] = []

    for story, blocked_by, unblocks in matrix:
        for blocker in blocked_by:
            if blocker not in deps.get(story, set()):
                story_issue_id = cast(str, ext_to_id.get(story, "") or "")
                missing_blocked_by.append((story, blocker, story_issue_id))

        for child in unblocks:
            if story not in deps.get(child, set()):
                child_issue_id = cast(str, ext_to_id.get(child, "") or "")
                missing_unblocks.append((story, child, child_issue_id))

    print("# Dependency Matrix Audit")
    print(f"- matrix_rows={len(matrix)}")
    print(f"- missing_blocked_by={len(missing_blocked_by)}")
    print(f"- missing_unblocks_info={len(missing_unblocks)}")

    if missing_blocked_by:
        print("\nmissing_blocked_by_details:")
        for story, blocker, issue_id in missing_blocked_by:
            print(f"- {story}({issue_id}) missing blocker {blocker}")

    if missing_unblocks:
        print("\nmissing_unblocks_info_details:")
        for story, child, issue_id in missing_unblocks:
            print(f"- {story} should unblock {child}({issue_id})")

    return 0 if not missing_blocked_by else 1


if __name__ == "__main__":
    raise SystemExit(main())
