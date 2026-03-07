#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

LEAF_REF_RE = re.compile(r"^E\d+-S\d+-T\d+$")
SPRINT_LABEL_RE = re.compile(r"^S\d+$")
TARGET_SPRINT_RE = re.compile(r"Target\s+Sprint:\s*(S\d+)", re.IGNORECASE)


def _extract_json(text: str) -> list[dict]:
    text = text.strip()
    if not text:
        return []
    arr = text.find("[")
    obj = text.find("{")
    if arr == -1 and obj == -1:
        return []
    start = arr if arr != -1 and (obj == -1 or arr < obj) else obj
    data = json.loads(text[start:])
    if isinstance(data, list):
        return [x for x in data if isinstance(x, dict)]
    if isinstance(data, dict):
        return [data]
    return []


def _sprint_from_issue(issue: dict) -> str:
    labels = issue.get("labels") or []
    sprint_labels = [x for x in labels if isinstance(x, str) and SPRINT_LABEL_RE.fullmatch(x)]
    if len(sprint_labels) == 1:
        return sprint_labels[0]
    desc = str(issue.get("description") or "")
    m = TARGET_SPRINT_RE.search(desc)
    if m:
        return m.group(1)
    return "S999"


def _sprint_num(sprint: str) -> int:
    if not sprint.startswith("S"):
        return 999
    try:
        return int(sprint[1:])
    except ValueError:
        return 999


def _delivery_rank(issue: dict) -> int:
    labels = set(issue.get("labels") or [])
    if "must-have" in labels:
        return 0
    if "stretch" in labels:
        return 1
    return 2


def _is_leaf_subtask(issue: dict) -> bool:
    if issue.get("issue_type") != "task":
        return False
    labels = set(issue.get("labels") or [])
    if "subtask" not in labels:
        return False
    ref = str(issue.get("external_ref") or "").strip()
    if not LEAF_REF_RE.fullmatch(ref):
        return False
    if str(issue.get("status") or "").lower() not in {"open", "in_progress"}:
        return False
    return True


def _select(issues: list[dict]) -> tuple[dict | None, list[dict]]:
    leaves = [x for x in issues if _is_leaf_subtask(x)]
    leaves.sort(
        key=lambda i: (
            _sprint_num(_sprint_from_issue(i)),
            int(i.get("priority", 99)),
            _delivery_rank(i),
            str(i.get("external_ref") or i.get("id") or ""),
        )
    )
    return (leaves[0] if leaves else None, leaves)


def _load_from_bd(limit: int) -> list[dict]:
    cmd = [
        "bd",
        "ready",
        "--type",
        "task",
        "--sort",
        "priority",
        "--limit",
        str(limit),
        "--json",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or "bd ready failed")
    return _extract_json(proc.stdout)


def _load_from_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            rows.append(obj)
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description="Select next leaf subtask (E*-S*-T*)")
    parser.add_argument("--limit", type=int, default=200, help="Max ready tasks to inspect")
    parser.add_argument(
        "--issues-file",
        default="",
        help="Optional .beads/issues.jsonl fallback source (for dry-run/testing)",
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args()

    try:
        if args.issues_file:
            issues = _load_from_jsonl(Path(args.issues_file))
        else:
            issues = _load_from_bd(args.limit)
        selected, leaves = _select(issues)
    except (OSError, RuntimeError, json.JSONDecodeError) as exc:
        if args.json:
            print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=True))
        else:
            print(f"ERROR: {exc}")
        return 1

    payload = {
        "ok": selected is not None,
        "selected": selected,
        "leaf_candidates": len(leaves),
        "source_count": len(issues),
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=True, indent=2))
    else:
        if not selected:
            print("NO_LEAF_SUBTASK_READY")
            return 2
        print(selected.get("id") or "")
    return 0 if selected else 2


if __name__ == "__main__":
    raise SystemExit(main())
