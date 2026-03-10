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
ACTIVE_RENDER_JOB_STATUSES = ("PENDING", "RUNNING")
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
