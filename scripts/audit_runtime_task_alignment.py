#!/usr/bin/env python3
"""Audit Beads implementation tasks against runtime path requirements."""

from __future__ import annotations

import argparse
from datetime import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

from task_runtime_alignment import alignment_metadata_for_issue, classify_paths, infer_issue_kind


ROOT = Path(__file__).resolve().parents[1]
ISSUES_PATH = ROOT / ".beads" / "issues.jsonl"
PRIORITY_EPICS = {"E3", "E4", "E5", "E6", "E7"}


def run_git(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def run_bd(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bd", "--no-daemon", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def parse_jsonl_rows(raw_text: str) -> list[dict]:
    rows: list[dict] = []
    for line in raw_text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows


def load_issues() -> tuple[list[dict], str]:
    exported = run_bd(["export", "--format", "jsonl"])
    if exported.returncode == 0 and exported.stdout.strip():
        rows = parse_jsonl_rows(exported.stdout)
        if rows:
            return rows, "bd_export"

    rows = parse_jsonl_rows(ISSUES_PATH.read_text(encoding="utf-8", errors="replace"))
    return rows, "issues_jsonl"


def parse_close_transition_issues(commit: str) -> list[dict]:
    show = run_git(["show", "--format=", "--unified=0", commit, "--", str(ISSUES_PATH.relative_to(ROOT))])
    if show.returncode != 0:
        return []

    closed: list[dict] = []
    for raw in show.stdout.splitlines():
        if not raw.startswith("+{"):
            continue
        payload = raw[1:]
        try:
            issue = json.loads(payload)
        except json.JSONDecodeError:
            continue
        if issue.get("status") != "closed":
            continue
        closed.append(issue)
    return closed


def changed_files_for_commit(commit: str) -> list[str]:
    diff = run_git(["diff-tree", "--no-commit-id", "--name-only", "-r", commit])
    if diff.returncode != 0:
        return []
    return [line.strip() for line in diff.stdout.splitlines() if line.strip()]


def issue_specific_paths(
    issue: dict,
    changed_files: list[str],
    close_transition_count: int,
) -> tuple[list[str], str]:
    evidence_paths = evidence_paths_from_issue(issue)
    if evidence_paths:
        return evidence_paths, "issue_comments"
    if close_transition_count == 1 and changed_files:
        return changed_files, "git_diff"
    return [], "none"


def commits_in_range(commit_range: str) -> list[str]:
    log = run_git(["rev-list", commit_range])
    if log.returncode != 0:
        raise RuntimeError(log.stderr.strip() or f"Unable to read commit range {commit_range}")
    return [line.strip() for line in log.stdout.splitlines() if line.strip()]


def find_close_commit(external_ref: str) -> str | None:
    history = run_git(
        [
            "log",
            "--format=%H",
            "-G",
            f'"external_ref":"{external_ref}"',
            "--",
            str(ISSUES_PATH.relative_to(ROOT)),
        ]
    )
    if history.returncode != 0:
        return None

    for commit in history.stdout.splitlines():
        if not commit.strip():
            continue
        for issue in parse_close_transition_issues(commit.strip()):
            if issue.get("external_ref") == external_ref:
                return commit.strip()
    return None


def find_close_commit_by_issue_id(issue_id: str) -> str | None:
    history = run_git(
        [
            "log",
            "--format=%H",
            "-G",
            f'"id":"{issue_id}"',
            "--",
            str(ISSUES_PATH.relative_to(ROOT)),
        ]
    )
    if history.returncode != 0:
        return None

    for commit in history.stdout.splitlines():
        if not commit.strip():
            continue
        for issue in parse_close_transition_issues(commit.strip()):
            if issue.get("id") == issue_id:
                return commit.strip()
    return None


def story_ref_from_issue(issue: dict) -> str | None:
    external_ref = str(issue.get("external_ref") or "").strip()
    if external_ref:
        return story_ref_from_external_ref(external_ref)

    for label in issue.get("labels") or []:
        if str(label).startswith("story:"):
            return str(label).split(":", 1)[1].strip() or None

    title = str(issue.get("title") or "").strip()
    match = re.match(r"^(E\d+-S\d+)", title)
    if match:
        return match.group(1)
    return None


def epic_from_issue(issue: dict) -> str | None:
    story_ref = story_ref_from_issue(issue)
    if story_ref:
        return story_ref.split("-", 1)[0]
    external_ref = str(issue.get("external_ref") or "").strip()
    if external_ref:
        return epic_from_external_ref(external_ref)
    title = str(issue.get("title") or "").strip()
    match = re.match(r"^(E\d+)", title)
    if match:
        return match.group(1)
    return None


def story_ref_from_external_ref(external_ref: str | None) -> str | None:
    if not external_ref:
        return None
    parts = external_ref.split("-")
    if len(parts) >= 2:
        return "-".join(parts[:2])
    return None


def epic_from_external_ref(external_ref: str | None) -> str | None:
    if not external_ref:
        return None
    return external_ref.split("-", 1)[0]


COMMENT_PATH_RE = re.compile(r"(?P<path>(?:apps|services|packages|infra|docs|scripts|tests|artifacts|\.github)/[^\s,;:`)]+)")
RECONCILED_COMMIT_RE = re.compile(
    r"matching runtime .*?commit landed later in (?P<sha>[0-9a-f]{7,40})",
    re.IGNORECASE | re.DOTALL,
)


def sanitize_evidence_path(path: str) -> str | None:
    cleaned = path.strip().rstrip(".,:;)")
    if cleaned.endswith("/.") or cleaned in {
        "apps/",
        "services/",
        "packages/",
        "infra/",
        "docs/",
        "scripts/",
        "tests/",
        "artifacts/",
        ".github/",
        ".beads/",
    }:
        return None
    return cleaned or None


def evidence_paths_from_issue(issue: dict) -> list[str]:
    paths: list[str] = []
    for comment in issue.get("comments") or []:
        text = comment.get("text") or ""
        for match in COMMENT_PATH_RE.finditer(text):
            cleaned = sanitize_evidence_path(match.group("path"))
            if cleaned:
                paths.append(cleaned)
    return sorted(set(paths))


def commit_author_time(commit: str) -> str | None:
    show = run_git(["show", "-s", "--format=%aI", commit])
    if show.returncode != 0:
        return None
    value = show.stdout.strip()
    return value or None


def parse_iso_timestamp(raw: str | None) -> datetime | None:
    if not raw:
        return None
    try:
        return datetime.fromisoformat(raw)
    except ValueError:
        return None


def reconciled_runtime_commit(issue: dict) -> str | None:
    for comment in issue.get("comments") or []:
        text = comment.get("text") or ""
        if "close-before-commit" not in text.lower():
            continue
        match = RECONCILED_COMMIT_RE.search(text)
        if match:
            return match.group("sha")
    return None


def close_before_commit_reconciled(issue: dict, canonical_commit: str) -> bool:
    closed_at = parse_iso_timestamp(issue.get("closed_at"))
    commit_time = parse_iso_timestamp(commit_author_time(canonical_commit))
    if not closed_at or not commit_time:
        return False
    return commit_time > closed_at


def classify_actual_class(path_info) -> str:
    if path_info.has_runtime_paths:
        return "runtime_valid"
    if path_info.other_paths:
        return "backlog_misaligned"

    non_runtime = path_info.non_runtime_paths
    if not non_runtime:
        return "backlog_misaligned"

    docs_like = {"docs/"}
    verification_like = {"tests/", "artifacts/"}
    harness_like = {"scripts/", ".github/", ".beads/"}

    prefixes = {
        next((prefix for prefix in (*docs_like, *verification_like, *harness_like) if path.startswith(prefix)), path)
        for path in non_runtime
    }

    if prefixes <= docs_like:
        return "docs_only"
    if prefixes <= verification_like:
        return "verification_only"
    if prefixes <= harness_like:
        return "harness_only"
    if prefixes <= (docs_like | verification_like | harness_like):
        return "harness_only"
    return "backlog_misaligned"


def correction_action_for(actual_class: str, mismatch_reason: str) -> str:
    if not mismatch_reason:
        return "none"
    mapping = {
        "docs_only": "annotate_closed_task_as_docs_only_and_create_runtime_replacement",
        "verification_only": "annotate_closed_task_as_verification_only_and_create_runtime_replacement",
        "harness_only": "annotate_closed_task_as_harness_only_and_create_runtime_replacement",
        "backlog_misaligned": "manual_review_close_record_and_create_runtime_replacement_if_story_still_open",
    }
    return mapping.get(actual_class, "manual_review_required")


def is_historically_corrected(issue: dict) -> bool:
    labels = set(issue.get("labels") or [])
    if "correction:runtime-alignment" not in labels:
        return False
    corrected_markers = {
        "implemented:harness-only",
        "implemented:docs-only",
        "verification:harness-only",
        "needs:runtime-replacement",
        "needs:harness-rescope",
    }
    return bool(labels & corrected_markers)


def classify_closed_issue(
    issue: dict,
    commit: str,
    changed_files: list[str],
    close_transition_count: int = 1,
) -> dict:
    effective_paths, paths_source = issue_specific_paths(issue, changed_files, close_transition_count)
    path_info = classify_paths(effective_paths)
    title = issue.get("title", "")
    issue_kind = infer_issue_kind(title)
    alignment = alignment_metadata_for_issue(issue)
    external_ref = issue.get("external_ref")
    story_ref = story_ref_from_issue(issue)
    epic = epic_from_issue(issue)
    actual_class = classify_actual_class(path_info)
    mismatch_reason = ""
    historically_corrected = is_historically_corrected(issue)
    issue_ref = external_ref or issue.get("id")

    if issue_kind == "implementation" and not path_info.has_runtime_paths and not historically_corrected:
        mismatch_reason = "runtime_missing"

    return {
        "id": issue.get("id"),
        "external_ref": external_ref,
        "issue_ref": issue_ref,
        "story": story_ref,
        "epic": epic,
        "title": title,
        "status": issue.get("status"),
        "issue_kind": issue_kind,
        "alignment_metadata_source": alignment.metadata_source,
        "metadata_enforcement_ready": alignment.metadata_source == "description",
        "close_commit": commit,
        "paths_source": paths_source,
        "runtime_paths": path_info.runtime_paths,
        "non_runtime_paths": path_info.non_runtime_paths,
        "other_paths": path_info.other_paths,
        "actual_class": actual_class,
        "historically_corrected": historically_corrected,
        "mismatch_reason": mismatch_reason,
        "correction_action": "already_corrected" if historically_corrected else correction_action_for(actual_class, mismatch_reason),
        "follow_up_runtime_task_needed": bool(mismatch_reason),
        "priority_bucket": "priority_runtime_epic" if epic in PRIORITY_EPICS else "other_epic",
        "historical_exception_reason": "",
        "historical_exception_commit": None,
    }


def maybe_reconcile_close_before_commit(issue: dict, row: dict) -> dict:
    if row["mismatch_reason"] != "runtime_missing":
        return row

    canonical_commit = reconciled_runtime_commit(issue)
    if not canonical_commit:
        return row
    if not close_before_commit_reconciled(issue, canonical_commit):
        return row

    canonical_changed_files = changed_files_for_commit(canonical_commit)
    canonical_path_info = classify_paths(canonical_changed_files)
    if classify_actual_class(canonical_path_info) != "runtime_valid":
        return row

    row.update(
        {
            "runtime_paths": canonical_path_info.runtime_paths,
            "non_runtime_paths": canonical_path_info.non_runtime_paths,
            "other_paths": canonical_path_info.other_paths,
            "actual_class": "runtime_valid",
            "paths_source": "canonical_runtime_commit",
            "mismatch_reason": "",
            "correction_action": "historical_exception_reconciled",
            "follow_up_runtime_task_needed": False,
            "historically_corrected": True,
            "historical_exception_reason": "close_before_commit_reconciled",
            "historical_exception_commit": canonical_commit,
        }
    )
    return row


def build_summary(report: dict) -> dict:
    actual_class_counts: dict[str, int] = {}
    priority_mismatches: list[dict] = []
    enforcement_ready = 0
    historical_exceptions_reconciled = 0

    for row in report["rows"]:
        actual_class = row["actual_class"]
        actual_class_counts[actual_class] = actual_class_counts.get(actual_class, 0) + 1
        if row.get("metadata_enforcement_ready"):
            enforcement_ready += 1
        if row.get("historical_exception_reason"):
            historical_exceptions_reconciled += 1
        if row["mismatch_reason"] and row["priority_bucket"] == "priority_runtime_epic":
            priority_mismatches.append(row)

    return {
        "actual_class_counts": actual_class_counts,
        "metadata_enforcement_ready": enforcement_ready,
        "historical_exceptions_reconciled": historical_exceptions_reconciled,
        "priority_runtime_epic_mismatches": len(priority_mismatches),
        "priority_runtime_epic_refs": [row["issue_ref"] for row in priority_mismatches],
    }


def build_markdown_summary(report: dict) -> str:
    summary = report["summary"]
    lines = [
        "# Runtime Task Alignment Audit",
        "",
        f"- Mode: `{report['mode']}`",
        f"- Issue source: `{report.get('issue_source', 'unknown')}`",
        f"- Implementation tasks audited: `{report['implementation_tasks_closed']}`"
        if report["mode"] == "history"
        else f"- Closed transitions audited: `{report['closed_transitions']}`",
        f"- Mismatches: `{report['mismatches']}`",
        f"- Metadata enforcement ready: `{summary['metadata_enforcement_ready']}`",
        f"- Historical exceptions reconciled: `{summary['historical_exceptions_reconciled']}`",
        f"- Priority runtime epic mismatches: `{summary['priority_runtime_epic_mismatches']}`",
        "",
        "## Actual Class Counts",
    ]

    if summary["actual_class_counts"]:
        for actual_class in sorted(summary["actual_class_counts"]):
            lines.append(f"- `{actual_class}`: {summary['actual_class_counts'][actual_class]}")
    else:
        lines.append("- None")

    lines.extend(
        [
            "",
            "## Correction Master",
            "",
            "| Issue | Story | Current Class | Actual Class | Correction Action | Follow-up Runtime Task |",
            "| :-- | :-- | :-- | :-- | :-- | :--: |",
        ]
    )

    if report["rows"]:
        for row in report["rows"]:
            lines.append(
                f"| `{row['issue_ref']}` | `{row['story'] or 'unknown'}` | "
                f"`{row['issue_kind']}` | `{row['actual_class']}` | "
                f"`{row['correction_action']}` | "
                f"{'yes' if row['follow_up_runtime_task_needed'] else 'no'} |"
            )
    else:
        lines.append("| `none` | `none` | `n/a` | `n/a` | `none` | no |")

    mismatches = [row for row in report["rows"] if row["mismatch_reason"]]
    lines.extend(["", "## Mismatch Details"])
    if not mismatches:
        lines.append("- None")
    else:
        for row in mismatches:
            changed_paths = row["runtime_paths"] + row["non_runtime_paths"] + row["other_paths"]
            lines.append(
                f"- `{row['issue_ref']}` ({row['title']}), story `{row['story'] or 'unknown'}`, "
                f"actual=`{row['actual_class']}`, action=`{row['correction_action']}`"
            )
            lines.append(
                f"  - close commit: `{row['close_commit']}`; path source: `{row['paths_source']}`; changed paths: "
                f"{', '.join(f'`{path}`' for path in changed_paths) if changed_paths else '`none detected`'}"
            )

    historical_exceptions = [row for row in report["rows"] if row.get("historical_exception_reason")]
    lines.extend(["", "## Historical Exceptions"])
    if not historical_exceptions:
        lines.append("- None")
    else:
        for row in historical_exceptions:
            lines.append(
                f"- `{row['issue_ref']}` reconciled as `{row['historical_exception_reason']}` via "
                f"`{row['historical_exception_commit']}`"
            )

    return "\n".join(lines) + "\n"


def history_report() -> dict:
    issues, issue_source = load_issues()
    findings: list[dict] = []

    for issue in issues:
        if issue.get("status") != "closed":
            continue
        if infer_issue_kind(issue.get("title", "")) != "implementation":
            continue
        external_ref = issue.get("external_ref")
        close_commit = find_close_commit(external_ref) if external_ref else find_close_commit_by_issue_id(str(issue.get("id") or ""))
        close_transitions = parse_close_transition_issues(close_commit) if close_commit else []
        findings.append(
            maybe_reconcile_close_before_commit(
                issue,
                classify_closed_issue(
                    issue,
                    close_commit or "LIVE_DB",
                    changed_files_for_commit(close_commit) if close_commit else [],
                    close_transition_count=len(close_transitions),
                ),
            )
        )

    mismatches = [row for row in findings if row["mismatch_reason"]]
    report = {
        "mode": "history",
        "issue_source": issue_source,
        "implementation_tasks_closed": len(findings),
        "mismatches": len(mismatches),
        "rows": findings,
    }
    report["summary"] = build_summary(report)
    return report


def range_report(commit_range: str) -> dict:
    findings: list[dict] = []
    issues, issue_source = load_issues()
    by_id = {issue.get("id"): issue for issue in issues}

    for commit in commits_in_range(commit_range):
        changed_files = changed_files_for_commit(commit)
        closed_issues = parse_close_transition_issues(commit)
        close_transition_count = len(closed_issues)
        for issue in closed_issues:
            merged = dict(by_id.get(issue.get("id"), {}))
            merged.update(issue)
            findings.append(
                maybe_reconcile_close_before_commit(
                    merged,
                    classify_closed_issue(
                        merged,
                        commit,
                        changed_files,
                        close_transition_count=close_transition_count,
                    ),
                )
            )

    mismatches = [row for row in findings if row["mismatch_reason"]]
    report = {
        "mode": "range",
        "range": commit_range,
        "issue_source": issue_source,
        "closed_transitions": len(findings),
        "mismatches": len(mismatches),
        "rows": findings,
    }
    report["summary"] = build_summary(report)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Beads task alignment with runtime paths.")
    parser.add_argument(
        "--range",
        dest="commit_range",
        default=None,
        help="Optional git commit range to audit only new close transitions.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit non-zero if any implementation task closes without runtime paths.",
    )
    parser.add_argument(
        "--output-json",
        default=None,
        help="Optional path to write machine-readable report.",
    )
    parser.add_argument(
        "--output-md",
        default=None,
        help="Optional path to write markdown summary report.",
    )
    args = parser.parse_args()

    report = range_report(args.commit_range) if args.commit_range else history_report()

    if args.output_json:
        output_path = Path(args.output_json)
        if not output_path.is_absolute():
            output_path = ROOT / output_path
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if args.output_md:
        output_path = Path(args.output_md)
        if not output_path.is_absolute():
            output_path = ROOT / output_path
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(build_markdown_summary(report), encoding="utf-8")

    print(json.dumps(report, ensure_ascii=False, indent=2))

    if args.strict and report["mismatches"]:
        for row in report["rows"]:
            if row["mismatch_reason"]:
                print(
                    f"Mismatch: {row['issue_ref']} closed in {row['close_commit']} without runtime paths",
                    file=sys.stderr,
                )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
