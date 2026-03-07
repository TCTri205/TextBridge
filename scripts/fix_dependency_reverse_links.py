#!/usr/bin/env python3
"""Fix story dependency direction for section 8.1.1 unblocks matrix.

For each pair `(story, unblocked_story)` this script enforces:
- `unblocked_story` depends on `story` (correct direction)

And it removes the accidentally reversed direction if present:
- `story` depends on `unblocked_story`
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ISSUES_PATH = ROOT / ".beads" / "issues.jsonl"


# story unblocks child_story => child_story depends_on story
UNBLOCKS_PAIRS: list[tuple[str, str]] = [
    ("E3-S2", "E6-S3"),
    ("E3-S4", "E7-S1"),
    ("E3-S4", "E8-S2"),
    ("E4-S4", "E8-S2"),
    ("E5-S2", "E8-S2"),
    ("E5-S2", "E8-S3"),
    ("E5-S6", "E8-S2"),
    ("E5-S6", "E8-S5"),
    ("E5-S7", "E8-S2"),
    ("E5-S7", "E8-S4"),
    ("E6-S2", "E6-S3"),
    ("E6-S2", "E8-S2"),
    ("E6-S11", "E9-S3"),
    ("E6-S12", "E9-S3"),
    ("E6-S13", "E6-S10"),
    ("E6-S13", "E6-S11"),
    ("E6-S13", "E6-S12"),
    ("E6-S9", "E9-S3"),
    ("E7-S3", "E8-S5"),
    ("E7-S7", "E8-S5"),
    ("E7-S8", "E8-S5"),
    ("E8-S3", "E9-S1"),
    ("E8-S5", "E9-S1"),
    ("E8-S5", "E9-S2"),
    ("E9-S5", "E9-S1"),
]


def run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)


def load_story_id_map() -> dict[str, str]:
    out: dict[str, str] = {}
    for line in ISSUES_PATH.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        row = json.loads(line)
        ext = (row.get("external_ref") or "").strip()
        issue_id = (row.get("id") or "").strip()
        if ext.startswith("E") and "-S" in ext and issue_id:
            out[ext] = issue_id
    return out


def main() -> int:
    if not ISSUES_PATH.is_file():
        print(f"issues file not found: {ISSUES_PATH}", file=sys.stderr)
        return 1

    story_to_id = load_story_id_map()

    removed = 0
    remove_miss = 0
    remove_failed = 0
    added = 0
    add_existing = 0
    add_failed = 0

    for story_ref, child_ref in UNBLOCKS_PAIRS:
        story_id = story_to_id.get(story_ref)
        child_id = story_to_id.get(child_ref)
        if not story_id or not child_id:
            print(f"MISSING_ID {story_ref} -> {child_ref}")
            add_failed += 1
            remove_failed += 1
            continue

        # Remove wrong direction if present: story depends on child
        rm = run(["bd", "dep", "remove", story_id, child_id])
        rm_text = ((rm.stdout or "") + (rm.stderr or "")).lower()
        if rm.returncode == 0:
            print(f"REMOVED_WRONG {story_ref}({story_id}) <- {child_ref}({child_id})")
            removed += 1
        elif "not found" in rm_text or "no dependency" in rm_text:
            remove_miss += 1
        else:
            print(f"REMOVE_FAILED {story_ref}({story_id}) <- {child_ref}({child_id})")
            print((rm.stderr or rm.stdout).strip())
            remove_failed += 1

        # Enforce correct direction: child depends on story
        res = run(["bd", "dep", "add", child_id, story_id, "--type", "blocks"])
        text = ((res.stdout or "") + (res.stderr or "")).lower()
        if res.returncode == 0:
            print(f"ADDED_CORRECT {child_ref}({child_id}) <- {story_ref}({story_id})")
            added += 1
        elif "already exists" in text or "duplicate" in text or "constraint failed" in text:
            print(f"EXISTS_CORRECT {child_ref}({child_id}) <- {story_ref}({story_id})")
            add_existing += 1
        else:
            print(f"ADD_FAILED {child_ref}({child_id}) <- {story_ref}({story_id})")
            print((res.stderr or res.stdout).strip())
            add_failed += 1

    print(
        "SUMMARY "
        f"removed_wrong={removed} "
        f"remove_not_found={remove_miss} "
        f"remove_failed={remove_failed} "
        f"added_correct={added} "
        f"add_existing={add_existing} "
        f"add_failed={add_failed} "
        f"total={len(UNBLOCKS_PAIRS)}"
    )
    return 0 if (remove_failed == 0 and add_failed == 0) else 1


if __name__ == "__main__":
    raise SystemExit(main())
