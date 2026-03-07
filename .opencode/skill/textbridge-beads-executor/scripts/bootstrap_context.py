#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

MAX_HEAD_CHARS = 3500


def _load_json(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"Missing file: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description="Load startup context for textbridge-beads-executor")
    parser.add_argument("--skill-dir", required=True, help="Path to skill root directory")
    args = parser.parse_args()

    skill_dir = Path(args.skill_dir).resolve()
    head_path = skill_dir / "COMPACT_HEAD.json"

    data = _load_json(head_path)
    compact = json.dumps(data, ensure_ascii=True)

    summary = {
        "skill": "textbridge-beads-executor",
        "head_path": str(head_path),
        "head_char_count": len(compact),
        "head_within_budget": len(compact) <= MAX_HEAD_CHARS,
        "last_completed_issue": data.get("last_completed_issue", ""),
        "current_focus": data.get("current_focus", ""),
        "open_blockers": data.get("open_blockers", []),
        "preferred_gates": data.get("preferred_gates", []),
        "environment_notes": data.get("environment_notes", []),
        "next_candidates": data.get("next_candidates", []),
    }

    print(json.dumps(summary, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
