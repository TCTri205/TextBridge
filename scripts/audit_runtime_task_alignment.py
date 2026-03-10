#!/usr/bin/env python3
"""Audit Beads implementation tasks against runtime path requirements."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from task_runtime_alignment import classify_paths, infer_issue_kind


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


def load_issues() -> list[dict]:
    rows: list[dict] = []
    for line in ISSUES_PATH.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows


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


def sanitize_evidence_path(path: str) -> str | None:
    cleaned = path.strip().rstrip(".,:;)")
    if cleaned.endswith("/.") or cleaned in {"docs/", "tests/", "artifacts/"}:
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


def classify_closed_issue(issue: dict, commit: str, changed_files: list[str]) -> dict:
    evidence_paths = evidence_paths_from_issue(issue)
    effective_paths = changed_files or evidence_paths
    path_info = classify_paths(effective_paths)
    title = issue.get("title", "")
    issue_kind = infer_issue_kind(title)
    external_ref = issue.get("external_ref")
    story_ref = story_ref_from_external_ref(external_ref)
    epic = epic_from_external_ref(external_ref)
    actual_class = classify_actual_class(path_info)
    mismatch_reason = ""

    if issue_kind == "implementation" and not path_info.has_runtime_paths:
        mismatch_reason = "runtime_missing"

    return {
        "id": issue.get("id"),
        "external_ref": external_ref,
        "story": story_ref,
        "epic": epic,
        "title": title,
        "status": issue.get("status"),
        "issue_kind": issue_kind,
        "close_commit": commit,
        "paths_source": "git_diff" if changed_files else ("issue_comments" if evidence_paths else "none"),
        "runtime_paths": path_info.runtime_paths,
        "non_runtime_paths": path_info.non_runtime_paths,
        "other_paths": path_info.other_paths,
        "actual_class": actual_class,
        "mismatch_reason": mismatch_reason,
        "correction_action": correction_action_for(actual_class, mismatch_reason),
        "follow_up_runtime_task_needed": bool(mismatch_reason),
        "priority_bucket": "priority_runtime_epic" if epic in PRIORITY_EPICS else "other_epic",
    }


def build_summary(report: dict) -> dict:
    actual_class_counts: dict[str, int] = {}
    priority_mismatches: list[dict] = []

    for row in report["rows"]:
        actual_class = row["actual_class"]
        actual_class_counts[actual_class] = actual_class_counts.get(actual_class, 0) + 1
        if row["mismatch_reason"] and row["priority_bucket"] == "priority_runtime_epic":
            priority_mismatches.append(row)

    return {
        "actual_class_counts": actual_class_counts,
        "priority_runtime_epic_mismatches": len(priority_mismatches),
        "priority_runtime_epic_refs": [row["external_ref"] for row in priority_mismatches],
    }


def build_markdown_summary(report: dict) -> str:
    summary = report["summary"]
    lines = [
        "# Runtime Task Alignment Audit",
        "",
        f"- Mode: `{report['mode']}`",
        f"- Implementation tasks audited: `{report['implementation_tasks_closed']}`"
        if report["mode"] == "history"
        else f"- Closed transitions audited: `{report['closed_transitions']}`",
        f"- Mismatches: `{report['mismatches']}`",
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
                f"| `{row['external_ref']}` | `{row['story'] or 'unknown'}` | "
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
                f"- `{row['external_ref']}` ({row['title']}), story `{row['story'] or 'unknown'}`, "
                f"actual=`{row['actual_class']}`, action=`{row['correction_action']}`"
            )
            lines.append(
                f"  - close commit: `{row['close_commit']}`; path source: `{row['paths_source']}`; changed paths: "
                f"{', '.join(f'`{path}`' for path in changed_paths) if changed_paths else '`none detected`'}"
            )

    return "\n".join(lines) + "\n"


def history_report() -> dict:
    issues = load_issues()
    findings: list[dict] = []

    for issue in issues:
        if issue.get("status") != "closed":
            continue
        if infer_issue_kind(issue.get("title", "")) != "implementation":
            continue
        external_ref = issue.get("external_ref")
        if not external_ref:
            continue
        close_commit = find_close_commit(external_ref)
        if not close_commit:
            continue
        findings.append(
            classify_closed_issue(issue, close_commit, changed_files_for_commit(close_commit))
        )

    mismatches = [row for row in findings if row["mismatch_reason"]]
    report = {
        "mode": "history",
        "implementation_tasks_closed": len(findings),
        "mismatches": len(mismatches),
        "rows": findings,
    }
    report["summary"] = build_summary(report)
    return report


def range_report(commit_range: str) -> dict:
    findings: list[dict] = []
    by_id = {issue.get("id"): issue for issue in load_issues()}

    for commit in commits_in_range(commit_range):
        changed_files = changed_files_for_commit(commit)
        for issue in parse_close_transition_issues(commit):
            merged = dict(by_id.get(issue.get("id"), {}))
            merged.update(issue)
            findings.append(classify_closed_issue(merged, commit, changed_files))

    mismatches = [row for row in findings if row["mismatch_reason"]]
    report = {
        "mode": "range",
        "range": commit_range,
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
                    f"Mismatch: {row['external_ref']} closed in {row['close_commit']} without runtime paths",
                    file=sys.stderr,
                )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
