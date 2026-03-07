#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

MAX_HEAD_CHARS = 3500
MAX_BLOCKERS = 3
MAX_NEXT = 5
MAX_RECENT = 5


def _fail(msg: str) -> int:
    print(f"ERROR: {msg}")
    return 1


def _load_inputs(skill_dir: Path) -> tuple[str, str]:
    head_path = skill_dir / "COMPACT_HEAD.json"
    log_path = skill_dir / "COMPACT_LOG.md"
    schema_path = skill_dir / "schemas" / "compact_head.schema.json"
    for path in [head_path, log_path, schema_path]:
        if not path.exists():
            raise FileNotFoundError(f"Missing required file: {path}")
    return head_path.read_text(encoding="utf-8"), schema_path.read_text(encoding="utf-8")


def _parse_json(raw: str, label: str) -> dict:
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid {label} JSON: {exc}") from exc
    if not isinstance(obj, dict):
        raise ValueError(f"{label} root must be an object")
    return obj


def _validate_required_keys(data: dict, schema: dict) -> None:
    for key in schema.get("required", []):
        if key not in data:
            raise ValueError(f"Missing key (schema): {key}")
    required = [
        "version",
        "updated_at",
        "last_completed_issue",
        "current_focus",
        "open_blockers",
        "preferred_gates",
        "environment_notes",
        "next_candidates",
        "recent_entries",
    ]
    for key in required:
        if key not in data:
            raise ValueError(f"Missing key: {key}")


def _validate_shapes(data: dict) -> None:
    for key in ["open_blockers", "next_candidates", "recent_entries"]:
        if not isinstance(data[key], list):
            raise ValueError(f"{key} must be a list")
    if len(data["open_blockers"]) > MAX_BLOCKERS:
        raise ValueError(f"Too many open_blockers: {len(data['open_blockers'])}")
    if len(data["next_candidates"]) > MAX_NEXT:
        raise ValueError(f"Too many next_candidates: {len(data['next_candidates'])}")
    if len(data["recent_entries"]) > MAX_RECENT:
        raise ValueError(f"Too many recent_entries: {len(data['recent_entries'])}")


def _validate_blockers(data: dict) -> None:
    seen_blockers: set[tuple[str, str]] = set()
    for blocker in data["open_blockers"]:
        if not isinstance(blocker, dict):
            raise ValueError("Each open_blocker must be an object")
        issue_id = str(blocker.get("issue_id", "")).strip()
        reason = str(blocker.get("reason", "")).strip()
        if not issue_id:
            raise ValueError("open_blockers.issue_id must be non-empty")
        if not reason or reason.lower() == "none":
            raise ValueError("open_blockers.reason must be meaningful")
        key = (issue_id, reason)
        if key in seen_blockers:
            raise ValueError("Duplicate blocker entry detected")
        seen_blockers.add(key)


def _validate_string_arrays(data: dict) -> None:
    for key in ["preferred_gates", "environment_notes", "next_candidates"]:
        values = data.get(key, [])
        if not isinstance(values, list):
            raise ValueError(f"{key} must be a list")
        if not all(isinstance(item, str) and item.strip() for item in values):
            raise ValueError(f"{key} must contain non-empty strings only")


def _validate_recent_entries(data: dict) -> None:
    for entry in data["recent_entries"]:
        if not isinstance(entry, dict):
            raise ValueError("Each recent_entries item must be an object")
        if entry.get("status") not in {"closed", "blocked"}:
            raise ValueError("recent_entries.status must be closed or blocked")
        if not str(entry.get("issue_id", "")).strip():
            raise ValueError("recent_entries.issue_id must be non-empty")
        if not str(entry.get("date", "")).strip():
            raise ValueError("recent_entries.date must be non-empty")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate compact memory files")
    parser.add_argument("--skill-dir", required=True)
    args = parser.parse_args()

    skill_dir = Path(args.skill_dir).resolve()

    try:
        raw, schema_raw = _load_inputs(skill_dir)
        if len(raw) > MAX_HEAD_CHARS:
            return _fail(f"COMPACT_HEAD.json too large: {len(raw)} chars > {MAX_HEAD_CHARS}")
        data = _parse_json(raw, "head")
        schema = _parse_json(schema_raw, "schema")
        _validate_required_keys(data, schema)
        _validate_shapes(data)
        _validate_blockers(data)
        _validate_string_arrays(data)
        _validate_recent_entries(data)
    except (FileNotFoundError, ValueError) as exc:
        return _fail(str(exc))

    print("OK: compact memory files validated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
