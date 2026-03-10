#!/usr/bin/env python3
"""Frontend editor/canvas invariant helpers for E6-S1.

This module encodes the repo-local implementation slice for:
- split editor/canvas coordination through canonical `block_id`,
- editable-anchor-only behavior for `TEXT` blocks,
- client-side preflight guards before `PATCH /layout`,
- conflict-safe local draft retention for `ERROR_SNAPSHOT_CONFLICT`.
"""

from __future__ import annotations

from dataclasses import dataclass
import re


TEXT_BLOCK_TYPE = "TEXT"
NON_EDITABLE_BLOCK_TYPES = ("FIGURE", "TABLE", "DECORATIVE")
CLIENT_MARKDOWN_SYNTAX_INVALID = "CLIENT_MARKDOWN_SYNTAX_INVALID"
ERROR_MAPPING_FAILED = "ERROR_MAPPING_FAILED"
ERROR_SNAPSHOT_CONFLICT = "ERROR_SNAPSHOT_CONFLICT"
ERROR_RENDER_ALREADY_IN_PROGRESS = "ERROR_RENDER_ALREADY_IN_PROGRESS"
ACTIVE_RENDER_JOB_STATUSES = ("PENDING", "RUNNING")
TERMINAL_RENDER_JOB_STATUSES = ("COMPLETED", "FAILED")
ANCHOR_TOKEN_PATTERN = re.compile(r"\[(?P<label>[^\]]+)\]\{#(?P<block_id>[A-Za-z0-9_-]+)\}")


class EditorCanvasInvariantError(ValueError):
    """Raised when editor/canvas state violates the canonical FE contract."""


@dataclass(frozen=True)
class BlockRecord:
    block_id: str
    block_type: str
    page: int = 0


@dataclass(frozen=True)
class LayoutAnchorRecord:
    anchor_id: str
    block_id: str


@dataclass(frozen=True)
class AnchorToken:
    label: str
    block_id: str
    start: int
    end: int


def _require_string(value: object, field_name: str) -> str:
    if not isinstance(value, str):
        raise EditorCanvasInvariantError(f"{field_name} must be a string")
    normalized = value.strip()
    if not normalized:
        raise EditorCanvasInvariantError(f"{field_name} must be non-empty")
    return normalized


def _index_blocks(blocks: list[BlockRecord]) -> dict[str, BlockRecord]:
    indexed: dict[str, BlockRecord] = {}
    for block in blocks:
        block_id = _require_string(block.block_id, "block_id")
        block_type = _require_string(block.block_type, f"block_type for {block_id}").upper()
        if block_type not in (TEXT_BLOCK_TYPE, *NON_EDITABLE_BLOCK_TYPES):
            raise EditorCanvasInvariantError(
                f"Unknown block type '{block_type}' for block '{block_id}'"
            )
        if block_id in indexed:
            raise EditorCanvasInvariantError(f"Duplicate block id '{block_id}'")
        indexed[block_id] = BlockRecord(block_id=block_id, block_type=block_type, page=block.page)
    return indexed


def derive_editable_anchor_ids(
    blocks: list[BlockRecord],
    anchors: list[LayoutAnchorRecord],
) -> set[str]:
    indexed_blocks = _index_blocks(blocks)
    editable_ids: set[str] = set()

    for anchor in anchors:
        anchor_id = _require_string(anchor.anchor_id, "anchor_id")
        block_id = _require_string(anchor.block_id, "block_id")
        if anchor_id != block_id:
            raise EditorCanvasInvariantError(
                "Layout anchors must keep 1:1 identity: anchor_id must equal block_id"
            )
        block = indexed_blocks.get(block_id)
        if block is None:
            raise EditorCanvasInvariantError(
                f"Anchor '{anchor_id}' targets unknown block '{block_id}'"
            )
        if block.block_type != TEXT_BLOCK_TYPE:
            raise EditorCanvasInvariantError(
                f"Anchor '{anchor_id}' targets non-editable block type '{block.block_type}'"
            )
        editable_ids.add(block_id)

    return editable_ids


def extract_anchor_tokens(markdown: str) -> list[AnchorToken]:
    _require_string(markdown, "markdown")
    return [
        AnchorToken(
            label=match.group("label"),
            block_id=match.group("block_id"),
            start=match.start(),
            end=match.end(),
        )
        for match in ANCHOR_TOKEN_PATTERN.finditer(markdown)
    ]


def _has_malformed_anchor_syntax(markdown: str) -> bool:
    scan_from = 0
    while True:
        anchor_prefix = markdown.find("[", scan_from)
        if anchor_prefix == -1:
            return False
        brace_prefix = markdown.find("]{#", anchor_prefix)
        if brace_prefix == -1:
            scan_from = anchor_prefix + 1
            continue
        closing_brace = markdown.find("}", brace_prefix + 3)
        if closing_brace == -1:
            return True
        candidate = markdown[anchor_prefix : closing_brace + 1]
        if ANCHOR_TOKEN_PATTERN.fullmatch(candidate) is None:
            return True
        scan_from = closing_brace + 1


def preflight_markdown(
    *,
    markdown: str,
    blocks: list[BlockRecord],
    anchors: list[LayoutAnchorRecord],
) -> dict[str, object]:
    editable_ids = derive_editable_anchor_ids(blocks, anchors)
    indexed_blocks = _index_blocks(blocks)

    if _has_malformed_anchor_syntax(markdown):
        return {
            "ok": False,
            "code": CLIENT_MARKDOWN_SYNTAX_INVALID,
            "mappingReport": None,
        }

    token_block_ids = [token.block_id for token in extract_anchor_tokens(markdown)]
    missing_anchors = sorted(editable_ids.difference(token_block_ids))
    seen_ids: set[str] = set()
    duplicate_anchors: list[str] = []
    orphan_anchors: list[str] = []

    for block_id in token_block_ids:
        if block_id not in indexed_blocks or indexed_blocks[block_id].block_type != TEXT_BLOCK_TYPE:
            orphan_anchors.append(block_id)
            continue
        if block_id in seen_ids:
            duplicate_anchors.append(block_id)
            continue
        seen_ids.add(block_id)

    mapping_report = {
        "missingAnchors": missing_anchors,
        "duplicateAnchors": sorted(set(duplicate_anchors)),
        "orphanAnchors": sorted(set(orphan_anchors)),
    }
    if any(mapping_report.values()):
        return {
            "ok": False,
            "code": ERROR_MAPPING_FAILED,
            "mappingReport": mapping_report,
        }

    return {
        "ok": True,
        "code": None,
        "mappingReport": mapping_report,
    }


def select_block_from_canvas(
    *,
    block_id: str,
    editable_anchor_ids: set[str],
) -> str | None:
    block_id = _require_string(block_id, "block_id")
    return block_id if block_id in editable_anchor_ids else None


def derive_render_action_state(
    *,
    is_mapping_valid: bool,
    snapshot_status: str | None,
    job_status: str | None,
) -> str:
    if not is_mapping_valid:
        return "blocked_by_validator"
    if snapshot_status in ("LOCKED", "ARCHIVED"):
        return "blocked_by_lock"
    if job_status in ACTIVE_RENDER_JOB_STATUSES:
        return "blocked_by_active_job"
    return "enabled"


def derive_next_job_poll_delay_ms(
    *,
    job_status: str,
    pending_ms: int,
    running_ms: int,
    background_multiplier: int,
    is_background: bool,
    retry_after_seconds: int | None = None,
) -> int | None:
    job_status = _require_string(job_status, "job_status").upper()
    if job_status in TERMINAL_RENDER_JOB_STATUSES:
        return None
    if job_status not in ACTIVE_RENDER_JOB_STATUSES:
        raise EditorCanvasInvariantError(f"Unsupported job status '{job_status}'")

    if not isinstance(pending_ms, int) or pending_ms <= 0:
        raise EditorCanvasInvariantError("pending_ms must be a positive integer")
    if not isinstance(running_ms, int) or running_ms <= 0:
        raise EditorCanvasInvariantError("running_ms must be a positive integer")
    if not isinstance(background_multiplier, int) or background_multiplier < 1:
        raise EditorCanvasInvariantError("background_multiplier must be >= 1")

    if retry_after_seconds is not None:
        if not isinstance(retry_after_seconds, int) or retry_after_seconds <= 0:
            raise EditorCanvasInvariantError("retry_after_seconds must be a positive integer")
        return retry_after_seconds * 1000

    base_delay = pending_ms if job_status == "PENDING" else running_ms
    if is_background:
        return base_delay * background_multiplier
    return base_delay


def should_warn_before_unload(
    *,
    has_unsaved_changes: bool,
    save_status: str,
) -> bool:
    if not isinstance(has_unsaved_changes, bool):
        raise EditorCanvasInvariantError("has_unsaved_changes must be a boolean")
    normalized_status = _require_string(save_status, "save_status").lower()
    if normalized_status not in ("idle", "debouncing", "saving", "saved", "conflict", "error"):
        raise EditorCanvasInvariantError(f"Unsupported save status '{save_status}'")
    if not has_unsaved_changes:
        return False
    return normalized_status in ("idle", "debouncing", "saving", "conflict", "error")


def derive_unsaved_changes_banner(
    *,
    has_unsaved_changes: bool,
    save_status: str,
    is_network_degraded: bool,
    retry_after_seconds: int | None = None,
) -> dict[str, object]:
    normalized_status = _require_string(save_status, "save_status").lower()
    if not isinstance(has_unsaved_changes, bool):
        raise EditorCanvasInvariantError("has_unsaved_changes must be a boolean")
    if not isinstance(is_network_degraded, bool):
        raise EditorCanvasInvariantError("is_network_degraded must be a boolean")
    if retry_after_seconds is not None and (
        not isinstance(retry_after_seconds, int) or retry_after_seconds <= 0
    ):
        raise EditorCanvasInvariantError("retry_after_seconds must be a positive integer")

    if normalized_status == "conflict":
        return {
            "tone": "warning",
            "message": "Snapshot conflict detected. Refresh or merge before retrying save.",
            "blocksAutoPersist": True,
            "preservesLocalDraft": True,
            "retryAfterMs": None,
        }
    if normalized_status == "error" and is_network_degraded:
        return {
            "tone": "warning",
            "message": "Network degraded. Local draft is preserved until persistence succeeds.",
            "blocksAutoPersist": False,
            "preservesLocalDraft": True,
            "retryAfterMs": retry_after_seconds * 1000 if retry_after_seconds is not None else None,
        }
    if has_unsaved_changes:
        return {
            "tone": "info",
            "message": "Unsaved local changes pending.",
            "blocksAutoPersist": False,
            "preservesLocalDraft": True,
            "retryAfterMs": retry_after_seconds * 1000 if retry_after_seconds is not None else None,
        }
    return {
        "tone": "neutral",
        "message": "All changes saved.",
        "blocksAutoPersist": False,
        "preservesLocalDraft": False,
        "retryAfterMs": None,
    }


def apply_render_submit_result(
    *,
    current_job_id: str | None,
    current_job_status: str | None,
    response_code: str | None,
    error_details: dict[str, object] | None = None,
    accepted_job_id: str | None = None,
) -> dict[str, object]:
    if response_code is None:
        next_job_id = _require_string(accepted_job_id, "accepted_job_id")
        return {
            "activeJobId": next_job_id,
            "jobStatus": "PENDING",
            "renderActionState": "blocked_by_active_job",
            "followExistingJob": False,
        }

    if response_code != ERROR_RENDER_ALREADY_IN_PROGRESS:
        raise EditorCanvasInvariantError(f"Unsupported render response code '{response_code}'")

    if not isinstance(error_details, dict):
        raise EditorCanvasInvariantError("error_details must be provided for active-job conflicts")
    active_job_id = _require_string(
        str(error_details.get("activeJobId", "")),
        "error_details.activeJobId",
    )
    active_job_status = _require_string(
        str(error_details.get("activeJobStatus", "")),
        "error_details.activeJobStatus",
    ).upper()
    if active_job_status not in ACTIVE_RENDER_JOB_STATUSES:
        raise EditorCanvasInvariantError(
            "error_details.activeJobStatus must be PENDING or RUNNING"
        )

    return {
        "activeJobId": active_job_id,
        "jobStatus": active_job_status,
        "renderActionState": "blocked_by_active_job",
        "followExistingJob": current_job_id != active_job_id
        or current_job_status != active_job_status,
    }


def apply_patch_response(
    *,
    local_markdown: str,
    server_markdown: str,
    base_snapshot_id: str | None,
    response_code: str | None,
    next_snapshot_id: str | None = None,
    mapping_report: dict[str, list[str]] | None = None,
) -> dict[str, object]:
    if response_code is None:
        next_id = _require_string(next_snapshot_id, "next_snapshot_id")
        return {
            "layoutMarkdown": local_markdown,
            "serverMarkdown": local_markdown,
            "currentSnapshotId": next_id,
            "baseSnapshotId": next_id,
            "hasUnsavedChanges": False,
            "saveStatus": "saved",
            "syncStatus": "in_sync",
            "mappingReport": mapping_report
            or {"missingAnchors": [], "duplicateAnchors": [], "orphanAnchors": []},
        }

    if response_code == ERROR_MAPPING_FAILED:
        return {
            "layoutMarkdown": local_markdown,
            "serverMarkdown": server_markdown,
            "currentSnapshotId": base_snapshot_id,
            "baseSnapshotId": base_snapshot_id,
            "hasUnsavedChanges": True,
            "saveStatus": "error",
            "syncStatus": "in_sync",
            "mappingReport": mapping_report
            or {"missingAnchors": [], "duplicateAnchors": [], "orphanAnchors": []},
        }

    if response_code == ERROR_SNAPSHOT_CONFLICT:
        return {
            "layoutMarkdown": local_markdown,
            "serverMarkdown": server_markdown,
            "currentSnapshotId": base_snapshot_id,
            "baseSnapshotId": base_snapshot_id,
            "hasUnsavedChanges": True,
            "saveStatus": "conflict",
            "syncStatus": "stale_local",
            "mappingReport": mapping_report
            or {"missingAnchors": [], "duplicateAnchors": [], "orphanAnchors": []},
        }

    raise EditorCanvasInvariantError(f"Unsupported patch response code '{response_code}'")
