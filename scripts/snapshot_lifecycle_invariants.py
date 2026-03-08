#!/usr/bin/env python3
"""Snapshot lifecycle invariant helpers for E2-S1.

This module encodes the canonical status transition policy and read-only
synchronization rules used by the DB trigger contract.
"""

from __future__ import annotations

from dataclasses import dataclass

SNAPSHOT_STATUSES = ("DRAFT", "LOCKED", "ARCHIVED")

READ_ONLY_BY_STATUS = {
    "DRAFT": False,
    "LOCKED": True,
    "ARCHIVED": True,
}

ALLOWED_FORWARD_TRANSITIONS = {
    "DRAFT": {"LOCKED"},
    "LOCKED": {"ARCHIVED"},
    "ARCHIVED": set(),
}


class SnapshotLifecycleError(ValueError):
    """Raised when snapshot lifecycle invariants are violated."""


@dataclass(frozen=True)
class SnapshotConflictDetails:
    expected_snapshot_id: str
    provided_base_snapshot_id: str | None
    latest_snapshot_id: str


@dataclass(frozen=True)
class LayoutPatchDecision:
    action: str
    base_snapshot_id_for_new_draft: str | None = None
    conflict: SnapshotConflictDetails | None = None


def _require_valid_status(status: str) -> None:
    if status not in READ_ONLY_BY_STATUS:
        allowed = ", ".join(SNAPSHOT_STATUSES)
        raise SnapshotLifecycleError(f"Unknown snapshot status '{status}'. Allowed: {allowed}")


def derive_is_read_only(status: str) -> bool:
    """Return canonical read-only value for snapshot status."""
    _require_valid_status(status)
    return READ_ONLY_BY_STATUS[status]


def validate_read_only_sync(status: str, is_read_only: bool) -> None:
    """Validate that is_read_only is synchronized with status."""
    expected = derive_is_read_only(status)
    if is_read_only != expected:
        raise SnapshotLifecycleError(
            "is_read_only out of sync for status "
            f"'{status}': expected {expected}, got {is_read_only}"
        )


def assert_transition_allowed(from_status: str, to_status: str) -> None:
    """Enforce forward-only lifecycle transitions.

    Allowed transitions are strictly: DRAFT -> LOCKED -> ARCHIVED.
    No-op transitions are accepted.
    """
    _require_valid_status(from_status)
    _require_valid_status(to_status)

    if from_status == to_status:
        return

    allowed_targets = ALLOWED_FORWARD_TRANSITIONS[from_status]
    if to_status not in allowed_targets:
        raise SnapshotLifecycleError(
            "Invalid snapshot lifecycle transition "
            f"'{from_status}' -> '{to_status}'. Allowed next: "
            f"{sorted(allowed_targets) if allowed_targets else '[]'}"
        )


def assert_archived_immutable(status: str, operation: str = "update") -> None:
    """Reject business mutations on ARCHIVED snapshots."""
    _require_valid_status(status)
    if status == "ARCHIVED":
        raise SnapshotLifecycleError(
            f"ARCHIVED snapshot is immutable: operation '{operation}' is not allowed"
        )


def apply_status_transition(from_status: str, to_status: str) -> tuple[str, bool]:
    """Apply a validated transition and return synchronized status/read-only pair."""
    assert_transition_allowed(from_status, to_status)
    return to_status, derive_is_read_only(to_status)


def assert_layout_patch_allowed(
    current_status: str,
    *,
    base_snapshot_matches_current: bool,
) -> None:
    """Validate PATCH /layout safety guardrails."""
    _require_valid_status(current_status)

    if current_status != "DRAFT":
        raise SnapshotLifecycleError(
            "Layout patch rejected: snapshot is not writable "
            f"(status='{current_status}')"
        )

    if not base_snapshot_matches_current:
        raise SnapshotLifecycleError(
            "Layout patch rejected: base snapshot conflict "
            "(ERROR_SNAPSHOT_CONFLICT semantics)"
        )


def evaluate_layout_patch(
    *,
    current_status: str,
    current_snapshot_id: str,
    provided_base_snapshot_id: str | None,
) -> LayoutPatchDecision:
    """Evaluate stale-write guard semantics for PATCH /layout."""
    _require_valid_status(current_status)
    expected = current_snapshot_id.strip()
    if not expected:
        raise SnapshotLifecycleError("current_snapshot_id must be non-empty")

    provided = (
        provided_base_snapshot_id.strip()
        if isinstance(provided_base_snapshot_id, str)
        else None
    )

    if current_status != "DRAFT":
        raise SnapshotLifecycleError(
            "Layout patch rejected: snapshot is not writable "
            f"(status='{current_status}')"
        )

    if provided != expected:
        return LayoutPatchDecision(
            action="reject",
            conflict=SnapshotConflictDetails(
                expected_snapshot_id=expected,
                provided_base_snapshot_id=provided,
                latest_snapshot_id=expected,
            ),
        )

    return LayoutPatchDecision(
        action="create",
        base_snapshot_id_for_new_draft=expected,
    )


def integrate_render_start(current_status: str) -> tuple[str, bool]:
    """Apply lifecycle transition used by render enqueue boundary."""
    return apply_status_transition(current_status, "LOCKED")


def integrate_render_success(current_status: str) -> tuple[str, bool]:
    """Apply lifecycle transition used by render completion boundary."""
    return apply_status_transition(current_status, "ARCHIVED")
