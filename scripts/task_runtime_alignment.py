#!/usr/bin/env python3
"""Shared helpers for distinguishing runtime implementation from harness/docs work."""

from __future__ import annotations

from dataclasses import dataclass


RUNTIME_PREFIXES = (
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


def default_runtime_targets(epic: str) -> list[str]:
    return list(RUNTIME_TARGETS_BY_EPIC.get(epic, []))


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
