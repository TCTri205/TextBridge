#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

MAX_BLOCKERS = 3
MAX_NEXT = 5
MAX_RECENT = 5

DEFAULT_CURRENT_FOCUS = "Execute one terminal TextBridge task cycle with strict single-WIP and blocked-state protocol"
DEFAULT_PREFERRED_GATES = [
    "bd show <id>",
    "python .opencode/skill/textbridge-beads-executor/scripts/select_leaf_task.py",
    "bd set-state <id> flow=blocked --reason \"...\"",
    "project-specific validation commands by task type",
]
DEFAULT_ENVIRONMENT_NOTES = [
    "Use bd + compact memory in all environments; add git push workflow only when repository is initialized",
    "Use sprint-first ordering (S0 then S1+) unless user overrides",
    "Keep exactly one task in_progress at all times",
]
DEFAULT_NEXT_CANDIDATES = [
    "TextBridge-urf.1.1",
    "TextBridge-urf.1.2",
    "TextBridge-urf.1.3",
    "TextBridge-urf.1.4",
    "TextBridge-urf.2.1",
]


def _parse_log(log_text: str) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    current: dict[str, str] | None = None
    for raw in log_text.splitlines():
        line = raw.strip()
        if line.startswith("## "):
            if current:
                out.append(current)
            title = line[3:]
            parts = [x.strip() for x in title.split(" - ")]
            if len(parts) >= 3:
                current = {"date": parts[0], "issue_id": parts[1], "status": parts[2]}
            else:
                current = None
            continue
        if current is None:
            continue
        if line.startswith("- Next:"):
            current["next"] = line[len("- Next:") :].strip().strip(".`")
        if line.startswith("- Risks:"):
            current["risk"] = line[len("- Risks:") :].strip().strip(".")
    if current:
        out.append(current)
    return out


def _clean_reason(raw: str) -> str:
    reason = raw.strip()
    if not reason or reason.lower() == "none":
        return "blocked issue"
    return reason


def _build_open_blockers(items: list[dict[str, str]]) -> list[dict[str, str]]:
    latest_state: dict[str, dict[str, str]] = {}
    for item in reversed(items):
        issue_id = (item.get("issue_id") or "").strip()
        if not issue_id:
            continue
        latest_state.setdefault(issue_id, item)
    open_blockers: list[dict[str, str]] = []
    for issue_id, item in latest_state.items():
        if item.get("status") != "blocked":
            continue
        open_blockers.append(
            {"issue_id": issue_id, "reason": _clean_reason(item.get("risk", "blocked issue"))}
        )
        if len(open_blockers) >= MAX_BLOCKERS:
            break
    return open_blockers


def _build_next_candidates(items: list[dict[str, str]]) -> list[str]:
    next_candidates: list[str] = []
    for item in reversed(items):
        nxt = (item.get("next") or "").strip().strip("`")
        if not nxt or nxt == "none" or nxt in next_candidates:
            continue
        next_candidates.append(nxt)
        if len(next_candidates) >= MAX_NEXT:
            break
    return next_candidates


def _normalize_environment_notes(existing: object) -> list[str]:
    if not isinstance(existing, list):
        return DEFAULT_ENVIRONMENT_NOTES
    out: list[str] = []
    for raw in existing:
        note = str(raw).strip()
        if not note:
            continue
        if note == "This project runs without git workflow; completion is tracked via bd + compact memory":
            note = (
                "Use bd + compact memory in all environments; add git push workflow only when repository is initialized"
            )
        out.append(note)
    if not out:
        return DEFAULT_ENVIRONMENT_NOTES
    required = DEFAULT_ENVIRONMENT_NOTES[0]
    if required not in out:
        out.insert(0, required)
    return out[:8]


def _normalize_preferred_gates(existing: object) -> list[str]:
    if not isinstance(existing, list):
        return DEFAULT_PREFERRED_GATES
    out: list[str] = []
    for raw in existing:
        gate = str(raw).strip()
        if not gate:
            continue
        if gate == "bd ready --type task --sort priority --limit 50":
            gate = "python .opencode/skill/textbridge-beads-executor/scripts/select_leaf_task.py"
        out.append(gate)
    if not out:
        return DEFAULT_PREFERRED_GATES
    required = DEFAULT_PREFERRED_GATES[0]
    if required not in out:
        out.insert(0, required)
    return out[:10]


def _build_recent_entries(items: list[dict[str, str]]) -> list[dict[str, str]]:
    recent = items[-MAX_RECENT:]
    return [
        {
            "issue_id": item.get("issue_id", ""),
            "status": item.get("status", "blocked"),
            "date": item.get("date", ""),
        }
        for item in recent
        if item.get("status") in {"closed", "blocked"}
    ]


def _load_existing_head(head_path: Path) -> dict:
    if not head_path.exists():
        return {}
    try:
        raw = json.loads(head_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}
    if not isinstance(raw, dict):
        return {}
    return raw


def _last_closed_issue(items: list[dict[str, str]]) -> str:
    for item in reversed(items):
        if item.get("status") == "closed":
            return item.get("issue_id", "")
    return ""


def main() -> int:
    parser = argparse.ArgumentParser(description="Refresh COMPACT_HEAD.json from COMPACT_LOG.md")
    parser.add_argument("--skill-dir", required=True)
    args = parser.parse_args()

    skill_dir = Path(args.skill_dir).resolve()
    log_path = skill_dir / "COMPACT_LOG.md"
    head_path = skill_dir / "COMPACT_HEAD.json"

    if not log_path.exists():
        raise FileNotFoundError(f"Missing file: {log_path}")

    items = _parse_log(log_path.read_text(encoding="utf-8"))
    existing_head = _load_existing_head(head_path)
    last_completed = _last_closed_issue(items)
    open_blockers = _build_open_blockers(items)
    next_candidates = _build_next_candidates(items)

    preferred_gates = _normalize_preferred_gates(existing_head.get("preferred_gates"))

    environment_notes = _normalize_environment_notes(existing_head.get("environment_notes"))

    if not next_candidates:
        seed_next = existing_head.get("next_candidates", DEFAULT_NEXT_CANDIDATES)
        if isinstance(seed_next, list) and seed_next:
            next_candidates = [str(x).strip() for x in seed_next if str(x).strip()][:MAX_NEXT]
        else:
            next_candidates = DEFAULT_NEXT_CANDIDATES

    head = {
        "version": "1.0",
        "updated_at": datetime.now().strftime("%Y-%m-%d"),
        "last_completed_issue": last_completed,
        "current_focus": str(existing_head.get("current_focus", DEFAULT_CURRENT_FOCUS)),
        "open_blockers": open_blockers,
        "preferred_gates": preferred_gates,
        "environment_notes": environment_notes,
        "next_candidates": next_candidates,
        "recent_entries": _build_recent_entries(items),
    }

    head_path.write_text(json.dumps(head, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    print(f"Refreshed {head_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
