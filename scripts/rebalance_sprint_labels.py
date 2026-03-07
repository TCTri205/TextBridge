#!/usr/bin/env python3
"""Rebalance story sprint labels and target sprint text in Beads issues.

This script updates `.beads/issues.jsonl` for story and subtask issues:

- Stories (`E*-S*`): assign new sprint labels from an internal mapping.
- Subtasks (`E*-S*-T*`): inherit sprint from parent story.
- Replace/add delivery class label (`must-have` / `stretch`) based on story map.
- Normalize `Target sprint: S*` text in description when present.

Usage:
  python scripts/rebalance_sprint_labels.py
  python scripts/rebalance_sprint_labels.py --dry-run
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


ISSUES_PATH = Path(".beads/issues.jsonl")
STORY_RE = re.compile(r"^(E\d+-S\d+)$")
SUBTASK_RE = re.compile(r"^(E\d+-S\d+)-T\d+$")
SPRINT_LABEL_RE = re.compile(r"^S\d+$")


TARGET_MAP: dict[str, str] = {
    "E0-S1": "S0",
    "E0-S2": "S0",
    "E0-S3": "S0",
    "E0-S4": "S0",
    "E1-S1": "S0",
    "E1-S2": "S1",
    "E1-S3": "S1",
    "E1-S4": "S1",
    "E1-S5": "S1",
    "E2-S1": "S1",
    "E2-S2": "S2",
    "E2-S3": "S2",
    "E2-S4": "S2",
    "E2-S5": "S2",
    "E2-S6": "S3",
    "E2-S7": "S3",
    "E2-S8": "S3",
    "E2-S9": "S3",
    "E3-S1": "S3",
    "E3-S2": "S4",
    "E3-S3": "S5",
    "E3-S4": "S5",
    "E3-S5": "S5",
    "E3-S6": "S4",
    "E3-S7": "S5",
    "E3-S8": "S5",
    "E3-S9": "S5",
    "E3-S10": "S5",
    "E3-S11": "S5",
    "E3-S12": "S6",
    "E3-S13": "S6",
    "E3-S14": "S4",
    "E3-S15": "S6",
    "E4-S1": "S6",
    "E4-S2": "S6",
    "E4-S3": "S6",
    "E4-S4": "S7",
    "E4-S5": "S7",
    "E4-S6": "S7",
    "E4-S7": "S7",
    "E4-S8": "S7",
    "E5-S1": "S7",
    "E5-S2": "S7",
    "E5-S3": "S8",
    "E5-S4": "S8",
    "E5-S5": "S8",
    "E5-S6": "S8",
    "E5-S7": "S10",
    "E5-S8": "S9",
    "E5-S9": "S9",
    "E6-S1": "S7",
    "E6-S2": "S8",
    "E6-S3": "S8",
    "E6-S4": "S9",
    "E6-S5": "S9",
    "E6-S6": "S9",
    "E6-S7": "S9",
    "E6-S8": "S9",
    "E6-S9": "S9",
    "E6-S10": "S6",
    "E6-S11": "S10",
    "E6-S12": "S12",
    "E6-S13": "S6",
    "E7-S1": "S10",
    "E7-S2": "S10",
    "E7-S3": "S10",
    "E7-S4": "S10",
    "E7-S5": "S10",
    "E7-S6": "S11",
    "E7-S7": "S11",
    "E7-S8": "S11",
    "E8-S1": "S11",
    "E8-S2": "S11",
    "E8-S3": "S11",
    "E8-S4": "S11",
    "E8-S5": "S12",
    "E9-S1": "S12",
    "E9-S2": "S12",
    "E9-S3": "S12",
    "E9-S4": "S12",
    "E9-S5": "S12",
}


MUST_HAVE: set[str] = {
    "E0-S1",
    "E0-S2",
    "E0-S3",
    "E0-S4",
    "E1-S1",
    "E1-S2",
    "E1-S3",
    "E2-S1",
    "E2-S2",
    "E2-S3",
    "E2-S4",
    "E2-S6",
    "E2-S7",
    "E2-S9",
    "E3-S1",
    "E3-S2",
    "E3-S6",
    "E3-S3",
    "E3-S4",
    "E3-S9",
    "E3-S10",
    "E4-S1",
    "E4-S2",
    "E4-S3",
    "E6-S13",
    "E4-S5",
    "E5-S1",
    "E5-S2",
    "E6-S1",
    "E5-S4",
    "E6-S2",
    "E6-S3",
    "E5-S8",
    "E5-S9",
    "E6-S4",
    "E6-S5",
    "E7-S1",
    "E7-S2",
    "E7-S3",
    "E8-S1",
    "E8-S2",
    "E8-S3",
    "E8-S5",
    "E9-S1",
    "E9-S2",
    "E9-S3",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Rebalance beads sprint/class labels.")
    parser.add_argument("--dry-run", action="store_true", help="Print summary only")
    return parser.parse_args()


def normalize_labels(labels: list[str], sprint: str, delivery_class: str) -> list[str]:
    kept = [
        x
        for x in labels
        if not SPRINT_LABEL_RE.fullmatch(x) and x not in ("must-have", "stretch")
    ]
    kept.append(sprint)
    kept.append(delivery_class)
    return kept


def update_target_sprint_text(desc: str, sprint: str) -> str:
    if not desc:
        return desc
    out = re.sub(r"Target sprint:\s*S\d+", f"Target sprint: {sprint}", desc)
    out = re.sub(r"Target Sprint:\s*S\d+", f"Target Sprint: {sprint}", out)
    return out


def main() -> int:
    args = parse_args()
    if not ISSUES_PATH.is_file():
        raise SystemExit(f"issues file not found: {ISSUES_PATH}")

    rows = [
        json.loads(line)
        for line in ISSUES_PATH.read_text(encoding="utf-8", errors="replace").splitlines()
        if line.strip()
    ]

    updated = 0
    stories_updated = 0
    subtasks_updated = 0

    for row in rows:
        ref = (row.get("external_ref") or "").strip()
        story_ref = None

        m_story = STORY_RE.fullmatch(ref)
        m_sub = SUBTASK_RE.fullmatch(ref)
        if m_story:
            story_ref = m_story.group(1)
        elif m_sub:
            story_ref = m_sub.group(1)
        else:
            continue

        sprint = TARGET_MAP.get(story_ref)
        if not sprint:
            continue
        delivery_class = "must-have" if story_ref in MUST_HAVE else "stretch"

        old_labels = row.get("labels") or []
        new_labels = normalize_labels(old_labels, sprint, delivery_class)
        old_desc = row.get("description") or ""
        new_desc = update_target_sprint_text(old_desc, sprint)

        changed = new_labels != old_labels or new_desc != old_desc
        if changed:
            row["labels"] = new_labels
            row["description"] = new_desc
            updated += 1
            if m_story:
                stories_updated += 1
            elif m_sub:
                subtasks_updated += 1

    print(f"updated_rows={updated}")
    print(f"updated_stories={stories_updated}")
    print(f"updated_subtasks={subtasks_updated}")

    if not args.dry_run:
        ISSUES_PATH.write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n",
            encoding="utf-8",
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
