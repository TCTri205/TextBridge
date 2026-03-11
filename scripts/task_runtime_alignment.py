#!/usr/bin/env python3
"""Shared helpers for distinguishing runtime implementation from harness/docs work."""

from __future__ import annotations

import re
from dataclasses import dataclass


RUNTIME_PREFIXES = (
    "apps/",
    "services/",
    "packages/",
    "infra/",
)

RUNTIME_ROOT_PREFIXES = (
    "apps/",
    "services/",
    "packages/",
    "infra/",
)

NON_RUNTIME_PREFIXES = (
    ".beads/",
    "docs/",
    "scripts/",
    "tests/",
    "artifacts/",
    ".github/",
)

ALIGNMENT_LINE_RE = re.compile(r"^-\s+(Implementation Class|Runtime Paths Required|Allowed Paths|Close Gate):\s*(.+)$")
NULL_TOKENS = {"", "none", "(none)", "n/a", "na", "null", "[]", "-"}

NON_RUNTIME_FILES = {
    ".gitignore",
    "AGENTS.md",
    "package.json",
    "pnpm-workspace.yaml",
    "turbo.json",
    "tsconfig.base.json",
}

RUNTIME_TARGETS_BY_EPIC = {
    "E0": [],
    "E1": [
        "packages/config/",
        "packages/contracts/",
        "infra/",
        ".github/workflows/",
        "package.json",
        "pnpm-workspace.yaml",
        "turbo.json",
    ],
    "E2": [
        "apps/api/",
        "services/worker-parse/",
        "services/worker-render/",
        "infra/",
    ],
    "E3": [
        "apps/api/",
        "packages/contracts/",
    ],
    "E4": [
        "services/worker-parse/",
        "packages/contracts/",
    ],
    "E5": [
        "services/worker-render/",
        "packages/contracts/",
    ],
    "E6": [
        "apps/web/",
        "packages/ui/",
        "packages/contracts/",
    ],
    "E7": [
        "apps/api/",
        "services/worker-parse/",
        "services/worker-render/",
        "infra/",
        "packages/config/",
    ],
    "E8": [
        "infra/",
        "apps/api/",
        "services/worker-parse/",
        "services/worker-render/",
        "artifacts/",
        "tests/",
    ],
    "E9": [
        "infra/",
        "apps/api/",
        "apps/web/",
        "artifacts/",
    ],
}


@dataclass(frozen=True)
class PathClassification:
    runtime_paths: list[str]
    non_runtime_paths: list[str]
    other_paths: list[str]

    @property
    def has_runtime_paths(self) -> bool:
        return bool(self.runtime_paths)

    @property
    def has_runtime_owned_paths(self) -> bool:
        return any(path.startswith(RUNTIME_ROOT_PREFIXES) for path in self.runtime_paths)


@dataclass(frozen=True)
class AlignmentMetadata:
    implementation_class: str
    runtime_paths_required: list[str]
    allowed_paths: list[str]
    close_gate: str
    metadata_source: str
    metadata_complete: bool


@dataclass(frozen=True)
class CloseValidationResult:
    ok: bool
    issue_kind: str
    implementation_class: str
    close_gate: str
    metadata_source: str
    metadata_complete: bool
    runtime_owned_paths_present: bool
    required_runtime_prefixes: list[str]
    detected_paths: list[str]
    detected_runtime_paths: list[str]
    detected_non_runtime_paths: list[str]
    detected_other_paths: list[str]
    reason: str
    suggested_action: str


def normalize_repo_path(path: str) -> str:
    return path.replace("\\", "/").strip()


def is_runtime_path(path: str) -> bool:
    normalized = normalize_repo_path(path)
    return any(normalized.startswith(prefix) for prefix in RUNTIME_PREFIXES)


def classify_paths(paths: list[str]) -> PathClassification:
    runtime_paths: list[str] = []
    non_runtime_paths: list[str] = []
    other_paths: list[str] = []

    for raw in paths:
        path = normalize_repo_path(raw)
        if not path:
            continue
        if is_runtime_path(path):
            runtime_paths.append(path)
        elif path in NON_RUNTIME_FILES or any(path.startswith(prefix) for prefix in NON_RUNTIME_PREFIXES):
            non_runtime_paths.append(path)
        else:
            other_paths.append(path)

    return PathClassification(
        runtime_paths=sorted(set(runtime_paths)),
        non_runtime_paths=sorted(set(non_runtime_paths)),
        other_paths=sorted(set(other_paths)),
    )


def _clean_token(value: str) -> str:
    return normalize_repo_path(value.strip().strip("`").strip('"').strip("'").rstrip(".,:;)"))


def _parse_list_field(raw: str) -> list[str]:
    text = raw.strip()
    if not text or text.lower() in NULL_TOKENS:
        return []
    tick_values = [item.strip() for item in re.findall(r"`([^`]+)`", text) if item.strip()]
    values = tick_values if tick_values else re.split(r"[;,]", text)
    out: list[str] = []
    for item in values:
        cleaned = _clean_token(item)
        if cleaned and cleaned.lower() not in NULL_TOKENS and cleaned not in out:
            out.append(cleaned)
    return out


def default_runtime_targets(epic: str) -> list[str]:
    return list(RUNTIME_TARGETS_BY_EPIC.get(epic, []))


def epic_from_issue(issue: dict) -> str:
    external_ref = str(issue.get("external_ref") or "").strip()
    if external_ref:
        return external_ref.split("-", 1)[0]
    for label in issue.get("labels") or []:
        if str(label).startswith("story:"):
            story_ref = str(label).split(":", 1)[1].strip()
            if story_ref:
                return story_ref.split("-", 1)[0]
    title = str(issue.get("title") or "").strip()
    if "-" in title:
        return title.split("-", 1)[0]
    return ""


def infer_issue_kind(title: str) -> str:
    lowered = title.lower()
    if "runtime replacement" in lowered:
        return "implementation"
    if "verification" in lowered or "evidence" in lowered:
        return "verification_evidence"
    if "spec" in lowered or "scope" in lowered or "boundary" in lowered or "alignment" in lowered or "baseline" in lowered:
        return "spec_or_contract"
    if "implementation" in lowered or "integration" in lowered or "hardening" in lowered:
        return "implementation"
    return "other"


def is_runtime_replacement_issue(title: str) -> bool:
    return "runtime replacement" in str(title or "").lower()


def default_implementation_class(epic: str, role: str) -> str:
    if role == "spec":
        return "docs"
    if role == "verify":
        return "verification"
    if epic == "E0":
        return "docs"
    if epic in {"E8", "E9"}:
        return "harness"
    return "runtime"


def default_close_gate(implementation_class: str) -> str:
    mapping = {
        "docs": "docs_only_close_ok",
        "verification": "verification_evidence_only",
        "harness": "harness_paths_only_close_ok",
        "runtime": "runtime_paths_required",
    }
    return mapping.get(implementation_class, "manual_review_required")


def parse_alignment_metadata_from_description(description: str) -> dict[str, str]:
    parsed: dict[str, str] = {}
    for raw_line in str(description or "").splitlines():
        match = ALIGNMENT_LINE_RE.match(raw_line.strip())
        if not match:
            continue
        parsed[match.group(1).strip().lower()] = match.group(2).strip()
    return parsed


def alignment_metadata_for_issue(issue: dict) -> AlignmentMetadata:
    description = str(issue.get("description") or "")
    parsed = parse_alignment_metadata_from_description(description)
    issue_kind = infer_issue_kind(str(issue.get("title") or ""))
    epic = epic_from_issue(issue)

    implementation_class = parsed.get("implementation class", "").strip().lower()
    runtime_paths_required = _parse_list_field(parsed.get("runtime paths required", ""))
    allowed_paths = _parse_list_field(parsed.get("allowed paths", ""))
    close_gate = parsed.get("close gate", "").strip()

    metadata_complete = bool(implementation_class and close_gate)
    if metadata_complete:
        return AlignmentMetadata(
            implementation_class=implementation_class,
            runtime_paths_required=runtime_paths_required,
            allowed_paths=allowed_paths,
            close_gate=close_gate,
            metadata_source="description",
            metadata_complete=True,
        )

    inferred_class = "runtime"
    if issue_kind == "verification_evidence":
        inferred_class = "verification"
    elif issue_kind == "spec_or_contract":
        inferred_class = "docs"
    elif "runtime replacement" in str(issue.get("title") or "").lower():
        inferred_class = "runtime"
    elif epic:
        inferred_class = default_implementation_class(epic, "impl")

    inferred_runtime_targets = default_runtime_targets(epic) if inferred_class == "runtime" else []
    inferred_allowed_paths = list(dict.fromkeys(inferred_runtime_targets + ["tests/", "artifacts/", ".beads/issues.jsonl"]))
    if inferred_class in {"docs", "verification", "harness"}:
        inferred_allowed_paths = ["docs/", "scripts/", "tests/", "artifacts/", ".beads/issues.jsonl"]

    return AlignmentMetadata(
        implementation_class=inferred_class,
        runtime_paths_required=inferred_runtime_targets,
        allowed_paths=inferred_allowed_paths,
        close_gate=default_close_gate(inferred_class),
        metadata_source="fallback_inferred",
        metadata_complete=metadata_complete,
    )


def required_runtime_prefixes(meta: AlignmentMetadata) -> list[str]:
    required = [path for path in meta.runtime_paths_required if path.startswith(RUNTIME_ROOT_PREFIXES)]
    if required:
        return required
    return list(RUNTIME_ROOT_PREFIXES)


def validate_close_eligibility(issue: dict, changed_paths: list[str], evidence_paths: list[str] | None = None) -> CloseValidationResult:
    title = str(issue.get("title") or "")
    issue_kind = infer_issue_kind(title)
    meta = alignment_metadata_for_issue(issue)
    detected_paths = sorted(set(normalize_repo_path(path) for path in (changed_paths or []) if normalize_repo_path(path)))
    path_info = classify_paths(detected_paths)
    runtime_required = required_runtime_prefixes(meta)
    runtime_owned_present = any(path.startswith(tuple(runtime_required)) for path in path_info.runtime_paths)

    if issue_kind == "implementation" and meta.metadata_source != "description":
        return CloseValidationResult(
            ok=False,
            issue_kind=issue_kind,
            implementation_class=meta.implementation_class,
            close_gate=meta.close_gate,
            metadata_source=meta.metadata_source,
            metadata_complete=False,
            runtime_owned_paths_present=runtime_owned_present,
            required_runtime_prefixes=runtime_required,
            detected_paths=detected_paths,
            detected_runtime_paths=path_info.runtime_paths,
            detected_non_runtime_paths=path_info.non_runtime_paths,
            detected_other_paths=path_info.other_paths,
            reason="metadata_incomplete_for_close",
            suggested_action="refresh_task_metadata_before_closing",
        )

    close_gate = meta.close_gate
    reason = ""
    suggested_action = "close_allowed"
    ok = True
    if close_gate == "runtime_paths_required":
        if not runtime_owned_present:
            ok = False
            reason = "runtime_owned_paths_missing"
            suggested_action = "implement_runtime_owned_diff_or_reclassify_task"
    elif close_gate == "docs_only_close_ok":
        if path_info.runtime_paths or path_info.other_paths or any(not path.startswith("docs/") for path in path_info.non_runtime_paths):
            ok = False
            reason = "docs_only_scope_violated"
            suggested_action = "limit_changes_to_docs_scope_or_reclassify_task"
    elif close_gate == "verification_evidence_only":
        allowed_prefixes = ("tests/", "artifacts/", "docs/", "scripts/", ".beads/")
        if path_info.runtime_paths or path_info.other_paths or any(not path.startswith(allowed_prefixes) for path in path_info.non_runtime_paths):
            ok = False
            reason = "verification_scope_violated"
            suggested_action = "limit_changes_to_verification_scope_or_reclassify_task"
    elif close_gate == "harness_paths_only_close_ok":
        allowed_prefixes = ("scripts/", "tests/", "artifacts/", "docs/", ".beads/", ".github/")
        if path_info.runtime_paths or path_info.other_paths or any(not path.startswith(allowed_prefixes) for path in path_info.non_runtime_paths):
            ok = False
            reason = "harness_scope_violated"
            suggested_action = "limit_changes_to_harness_scope_or_reclassify_task"

    if ok and not detected_paths and evidence_paths:
        suggested_action = "close_allowed_by_metadata_but_no_changed_paths_detected"

    return CloseValidationResult(
        ok=ok,
        issue_kind=issue_kind,
        implementation_class=meta.implementation_class,
        close_gate=close_gate,
        metadata_source=meta.metadata_source,
        metadata_complete=meta.metadata_complete,
        runtime_owned_paths_present=runtime_owned_present,
        required_runtime_prefixes=runtime_required,
        detected_paths=detected_paths,
        detected_runtime_paths=path_info.runtime_paths,
        detected_non_runtime_paths=path_info.non_runtime_paths,
        detected_other_paths=path_info.other_paths,
        reason=reason or "none",
        suggested_action=suggested_action,
    )
