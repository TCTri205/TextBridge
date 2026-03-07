#!/usr/bin/env python3
"""Validate implementation-plan coverage and signed-doc hygiene.

Checks:
1) Story source-map coverage for S0-S3 stories in docs/implement_plan.md
2) Placeholder hygiene for governance docs explicitly marked as Signed

Exit code:
- 0 when all checks pass
- 1 when one or more checks fail
"""

from __future__ import annotations

import json
import re
from pathlib import Path


PLAN_PATH = Path("docs/implement_plan.md")
MAP_PATH = Path("docs/09_Execution_Governance/Task_Document_Source_Map_V21.md")
GOV_DIR = Path("docs/09_Execution_Governance")
ISSUES_PATH = Path(".beads/issues.jsonl")

STORY_ROW_RE = re.compile(r"\|\s*(E\d+-S\d+)\s*\|\s*(S\d+)\s*\|")
MAP_ROW_RE = re.compile(r"\|\s*(E\d+-S\d+)\s*\|")
SIGNED_RE = re.compile(r"Trang thai sign-off:\s*\*\*Signed\*\*", re.IGNORECASE)
PLACEHOLDER_RE = re.compile(r"\b(TBD(?:-[A-Za-z0-9_]+)?|TODO|Unassigned)\b")
STORY_SP_RE = re.compile(r"^\s*-\s+(E\d+-S\d+):", re.M)
SP_VALUE_RE = re.compile(r"^\s*-\s+Owner / QA Owner / SP:\s*.+?/\s*(\d+)\.?\s*$", re.M)
SUBTASK_REF_RE = re.compile(r"E\d+-S\d+-T\d+")
GENERIC_VERIFY_RE = re.compile(r"Related test suite for story AC", re.IGNORECASE)
REQUIRED_READS_RE = re.compile(r"Required Reads:\n(.*?)\n\nOptional Reads:", re.S)
OPTIONAL_READS_RE = re.compile(r"Optional Reads:\n(.*?)\n\nNo Touch:", re.S)


def _is_source_doc_path(path: str) -> bool:
    p = path.strip().replace("\\", "/")
    if not p:
        return False
    return p.startswith("docs/") or p.startswith("scripts/")


def _split_doc_list(cell: str) -> list[str]:
    return [x.strip().strip("`") for x in cell.split(";") if x.strip()]

MANDATORY_SUBTASK_FIELDS = (
    "Required Reads:",
    "Optional Reads:",
    "No Touch:",
    "Required Outputs:",
    "Verification:",
    "Done Evidence:",
    "Blocked By:",
    "Unblocks:",
)


def _load(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def _story_sort_key(story_id: str) -> tuple[int, int]:
    epic = int(story_id[1 : story_id.index("-")])
    story = int(story_id.split("-S", 1)[1])
    return epic, story


def check_source_map_coverage(root: Path) -> tuple[bool, str]:
    plan_text = _load(root / PLAN_PATH)
    map_text = _load(root / MAP_PATH)

    needed = {
        sid
        for sid, sprint in STORY_ROW_RE.findall(plan_text)
        if int(sprint[1:]) <= 3
    }
    mapped = set(MAP_ROW_RE.findall(map_text))

    missing = sorted(needed - mapped, key=_story_sort_key)
    extras = sorted(mapped - needed, key=_story_sort_key)

    if missing:
        parts: list[str] = []
        if missing:
            parts.append("missing=" + ",".join(missing))
        return False, "; ".join(parts)

    extra_note = f";extra={len(extras)}" if extras else ""
    return True, f"covered={len(needed)}{extra_note}"


def check_story_source_map_path_hygiene(root: Path) -> tuple[bool, str]:
    map_text = _load(root / MAP_PATH)
    offenders: list[str] = []

    for line in map_text.splitlines():
        if not line.startswith("|") or ":--" in line or "Story ID" in line:
            continue
        parts = [p.strip() for p in line.strip().strip("|").split("|")]
        if len(parts) < 8:
            continue
        story_id = parts[0]
        if not re.fullmatch(r"E\d+-S\d+", story_id):
            continue
        reads = _split_doc_list(parts[2]) + _split_doc_list(parts[3])
        bad = [p for p in reads if not _is_source_doc_path(p)]
        if bad:
            offenders.append(f"{story_id}:{','.join(bad[:3])}")

    if offenders:
        return False, "offenders=" + "; ".join(offenders[:20])
    return True, "offenders=none"


def check_signed_doc_hygiene(root: Path) -> tuple[bool, str]:
    offenders: list[str] = []
    for path in sorted((root / GOV_DIR).glob("*.md")):
        text = _load(path)
        if not SIGNED_RE.search(text):
            continue
        if PLACEHOLDER_RE.search(text):
            offenders.append(path.relative_to(root).as_posix())

    if offenders:
        return False, "offenders=" + ", ".join(offenders)
    return True, "offenders=none"


def _parse_story_points(plan_text: str) -> dict[str, int]:
    stories = []
    current_story = None
    for line in plan_text.splitlines():
        m = re.match(r"^\s*-\s+(E\d+-S\d+):\s+", line)
        if m:
            current_story = m.group(1)
            continue
        if current_story is None:
            continue
        s = re.match(r"^\s*-\s+Owner / QA Owner / SP:\s+.+?/\s*(\d+)\.?\s*$", line)
        if s:
            stories.append((current_story, int(s.group(1))))
            current_story = None
            continue
        if re.match(r"^\s*###\s+", line) or re.match(r"^\s*##\s+", line):
            current_story = None
    return dict(stories)


def _expected_subtask_count(sp: int) -> int:
    if 1 <= sp <= 3:
        return 2
    if sp == 5:
        return 3
    if sp == 8:
        return 4
    return 0


def _load_issue_rows(root: Path) -> list[dict]:
    rows: list[dict] = []
    p = root / ISSUES_PATH
    if not p.is_file():
        return rows
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows


def check_subtask_coverage_and_metadata(root: Path) -> tuple[bool, str]:
    plan_text = _load(root / PLAN_PATH)
    story_sp = _parse_story_points(plan_text)

    issues = _load_issue_rows(root)
    subtask_by_story: dict[str, list[dict]] = {}
    for issue in issues:
        ref = issue.get("external_ref") or ""
        m = re.fullmatch(r"(E\d+-S\d+)-T(\d+)", ref)
        if not m:
            continue
        story_id = m.group(1)
        subtask_by_story.setdefault(story_id, []).append(issue)

    missing: list[str] = []
    wrong_count: list[str] = []
    metadata_bad: list[str] = []
    overlap_reads: list[str] = []
    artifact_reads: list[str] = []
    missing_required_read_files: list[str] = []
    generic_verify: list[str] = []
    closed_story_open_subtasks: list[str] = []

    story_status_by_ref: dict[str, str] = {}
    for issue in issues:
        ref = issue.get("external_ref") or ""
        if re.fullmatch(r"E\d+-S\d+", ref):
            story_status_by_ref[ref] = (issue.get("status") or "").lower()

    def _extract_bulleted_paths(section_text: str) -> list[str]:
        vals: list[str] = []
        for ln in section_text.splitlines():
            ln = ln.strip()
            if ln.startswith("- `") and ln.endswith("`"):
                vals.append(ln[3:-1])
        return vals

    for story_id, sp in sorted(story_sp.items(), key=lambda kv: _story_sort_key(kv[0])):
        expected = _expected_subtask_count(sp)
        if expected == 0:
            continue
        subtasks = subtask_by_story.get(story_id, [])
        if not subtasks:
            missing.append(story_id)
            continue
        if story_status_by_ref.get(story_id) == "closed" and any(
            (sub.get("status") or "").lower() != "closed" for sub in subtasks
        ):
            closed_story_open_subtasks.append(story_id)
        if len(subtasks) != expected:
            wrong_count.append(f"{story_id}:{len(subtasks)}/{expected}")

        for sub in subtasks:
            ref = sub.get("external_ref") or ""
            desc = sub.get("description") or ""
            title = sub.get("title") or ""
            if not title.startswith(ref + ":"):
                metadata_bad.append(ref + ":title")
            for field in MANDATORY_SUBTASK_FIELDS:
                if field not in desc:
                    metadata_bad.append(ref + ":" + field.rstrip(":"))

            req_m = REQUIRED_READS_RE.search(desc)
            opt_m = OPTIONAL_READS_RE.search(desc)
            req_reads = _extract_bulleted_paths(req_m.group(1)) if req_m else []
            opt_reads = _extract_bulleted_paths(opt_m.group(1)) if opt_m else []

            if set(req_reads) & set(opt_reads):
                overlap_reads.append(ref)

            for path in req_reads:
                p = path.replace("\\", "/").lower()
                if p.startswith("artifacts/"):
                    artifact_reads.append(ref)
                    break
                if _is_source_doc_path(path) and not (root / path).exists():
                    missing_required_read_files.append(ref)
                    break

            if GENERIC_VERIFY_RE.search(desc):
                generic_verify.append(ref)

    if (
        missing
        or wrong_count
        or metadata_bad
        or overlap_reads
        or artifact_reads
        or missing_required_read_files
        or generic_verify
        or closed_story_open_subtasks
    ):
        parts: list[str] = []
        if missing:
            parts.append("missing_story_subtasks=" + ",".join(missing[:20]))
        if wrong_count:
            parts.append("wrong_count=" + ",".join(wrong_count[:20]))
        if metadata_bad:
            parts.append("metadata_errors=" + ",".join(metadata_bad[:20]))
        if overlap_reads:
            parts.append("optional_required_overlap=" + ",".join(overlap_reads[:20]))
        if artifact_reads:
            parts.append("artifact_path_in_required_reads=" + ",".join(artifact_reads[:20]))
        if missing_required_read_files:
            parts.append("missing_required_read_files=" + ",".join(missing_required_read_files[:20]))
        if generic_verify:
            parts.append("generic_verification=" + ",".join(generic_verify[:20]))
        if closed_story_open_subtasks:
            parts.append("closed_story_open_subtasks=" + ",".join(closed_story_open_subtasks[:20]))
        return False, "; ".join(parts)

    story_count = sum(1 for sp in story_sp.values() if _expected_subtask_count(sp) > 0)
    subtask_total = sum(len(v) for v in subtask_by_story.values())
    return True, f"stories={story_count};subtasks={subtask_total}"


def main() -> int:
    root = Path(__file__).resolve().parents[1]

    checks = [
        ("Source map coverage S0-S3",) + check_source_map_coverage(root),
        ("Story source-map path hygiene",) + check_story_source_map_path_hygiene(root),
        ("Signed doc placeholder hygiene",) + check_signed_doc_hygiene(root),
        ("Subtask coverage and metadata",) + check_subtask_coverage_and_metadata(root),
    ]

    print("# Plan Coverage & Governance Hygiene")
    failures = 0
    for name, ok, detail in checks:
        print(f"- {name}: {'PASS' if ok else 'FAIL'} ({detail})")
        if not ok:
            failures += 1

    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
