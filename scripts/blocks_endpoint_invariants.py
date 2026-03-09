#!/usr/bin/env python3
"""GET /blocks invariant helpers for E3-S3.

This module encodes the contract-level rules for `GET /v2/documents/{documentId}/blocks`:
- return canonical block payloads with page-window metadata,
- keep editability bound to `TEXT` blocks through layout anchors,
- reject invented block-level editable/read-only fields.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone


BLOCKS_ENDPOINT = "/v2/documents/{documentId}/blocks"
BLOCK_TYPES = ("TEXT", "FIGURE", "TABLE", "DECORATIVE")
EDITABLE_BLOCK_TYPE = "TEXT"
MAX_PAGE_SIZE = 500
FORBIDDEN_BLOCK_FIELD_FRAGMENTS = ("editable", "readonly")


class BlocksEndpointInvariantError(ValueError):
    """Raised when block payloads or queries violate the canonical contract."""


@dataclass(frozen=True)
class CanonicalBlock:
    block_id: str
    page: int
    block_type: str
    polygon: list[list[int]]
    bounding_box: dict[str, int]
    original_text: str
    normalized_box: dict[str, float] | None = None
    confidence: float | None = None
    reading_order: int | None = None
    angle: float | None = None
    style_hints: dict[str, object] | None = None
    warnings: list[dict[str, object]] | None = None
    source: dict[str, object] | None = None

    def to_payload(self) -> dict[str, object]:
        payload: dict[str, object] = {
            "id": self.block_id,
            "page": self.page,
            "blockType": self.block_type,
            "polygon": self.polygon,
            "boundingBox": self.bounding_box,
            "originalText": self.original_text,
        }
        if self.normalized_box is not None:
            payload["normalizedBox"] = self.normalized_box
        if self.confidence is not None:
            payload["confidence"] = self.confidence
        if self.reading_order is not None:
            payload["readingOrder"] = self.reading_order
        if self.angle is not None:
            payload["angle"] = self.angle
        if self.style_hints is not None:
            payload["styleHints"] = self.style_hints
        if self.warnings is not None:
            payload["warnings"] = self.warnings
        if self.source is not None:
            payload["source"] = self.source
        return payload


@dataclass(frozen=True)
class LayoutAnchor:
    anchor_id: str
    block_id: str


def _require_non_empty(value: str, field_name: str) -> str:
    if not isinstance(value, str):
        raise BlocksEndpointInvariantError(f"{field_name} must be a string")
    normalized = value.strip()
    if not normalized:
        raise BlocksEndpointInvariantError(f"{field_name} must be non-empty")
    return normalized


def _require_non_negative_int(value: int, field_name: str) -> int:
    if not isinstance(value, int):
        raise BlocksEndpointInvariantError(f"{field_name} must be an integer")
    if value < 0:
        raise BlocksEndpointInvariantError(f"{field_name} must be >= 0")
    return value


def _normalize_optional_non_negative_int(
    value: int | None, field_name: str
) -> int | None:
    if value is None:
        return None
    return _require_non_negative_int(value, field_name)


def _require_block_type(block_type: str) -> str:
    block_type = _require_non_empty(block_type, "block_type").upper()
    if block_type not in BLOCK_TYPES:
        raise BlocksEndpointInvariantError(
            f"Unknown block_type '{block_type}'. Allowed: {list(BLOCK_TYPES)}"
        )
    return block_type


def _normalize_query(
    *,
    page_start: int | None,
    page_end: int | None,
    page_size: int | None,
) -> tuple[int | None, int | None, int | None]:
    page_start = _normalize_optional_non_negative_int(page_start, "page_start")
    page_end = _normalize_optional_non_negative_int(page_end, "page_end")
    page_size = _normalize_optional_non_negative_int(page_size, "page_size")

    if page_size == 0:
        raise BlocksEndpointInvariantError("page_size must be >= 1 when provided")
    if page_size is not None and page_size > MAX_PAGE_SIZE:
        raise BlocksEndpointInvariantError(
            f"page_size must be <= {MAX_PAGE_SIZE} per public contract"
        )
    if page_start is not None and page_end is not None and page_end < page_start:
        raise BlocksEndpointInvariantError("page_end must be >= page_start")
    return page_start, page_end, page_size


def _sort_blocks(blocks: list[CanonicalBlock]) -> list[CanonicalBlock]:
    return sorted(
        blocks,
        key=lambda block: (
            block.page,
            block.reading_order if block.reading_order is not None else 10**9,
            block.block_id,
        ),
    )


def _index_blocks_by_id(
    blocks: list[CanonicalBlock],
) -> dict[str, CanonicalBlock]:
    indexed: dict[str, CanonicalBlock] = {}
    for block in blocks:
        block_id = _require_non_empty(block.block_id, "block_id")
        _require_non_negative_int(block.page, f"page for block '{block_id}'")
        _require_block_type(block.block_type)
        if block_id in indexed:
            raise BlocksEndpointInvariantError(
                f"Duplicate block id '{block_id}' in canonical block layer"
            )
        indexed[block_id] = block
    return indexed


def assert_text_only_anchor_editability(
    blocks: list[CanonicalBlock],
    anchors: list[LayoutAnchor],
) -> set[str]:
    indexed = _index_blocks_by_id(blocks)
    editable_ids: set[str] = set()

    for anchor in anchors:
        anchor_id = _require_non_empty(anchor.anchor_id, "anchor_id")
        block_id = _require_non_empty(anchor.block_id, "block_id")
        if anchor_id != block_id:
            raise BlocksEndpointInvariantError(
                "Anchor mapping must stay 1-1: anchor_id must equal block_id"
            )
        block = indexed.get(block_id)
        if block is None:
            raise BlocksEndpointInvariantError(
                f"Anchor '{anchor_id}' targets unknown block '{block_id}'"
            )
        if block.block_type != EDITABLE_BLOCK_TYPE:
            raise BlocksEndpointInvariantError(
                f"Anchor '{anchor_id}' targets non-editable block type '{block.block_type}'"
            )
        editable_ids.add(block_id)

    return editable_ids


def filter_blocks_window(
    blocks: list[CanonicalBlock],
    *,
    page_start: int | None = None,
    page_end: int | None = None,
    page_size: int | None = None,
) -> tuple[list[CanonicalBlock], int | None, dict[str, int] | None]:
    page_start, page_end, page_size = _normalize_query(
        page_start=page_start,
        page_end=page_end,
        page_size=page_size,
    )
    ordered_blocks = _sort_blocks(blocks)
    if not ordered_blocks:
        return [], None, None

    pages = sorted({block.page for block in ordered_blocks})
    total_pages = pages[-1] + 1

    effective_start = page_start if page_start is not None else pages[0]
    effective_end = page_end if page_end is not None else pages[-1]
    if page_size is not None:
        effective_end = min(effective_end, effective_start + page_size - 1)

    filtered = [
        block
        for block in ordered_blocks
        if effective_start <= block.page <= effective_end
    ]
    if not filtered:
        return [], total_pages, None

    loaded_page_range = {"from": filtered[0].page, "to": filtered[-1].page}
    return filtered, total_pages, loaded_page_range


def build_blocks_envelope(
    *,
    document_id: str,
    blocks: list[CanonicalBlock],
    anchors: list[LayoutAnchor],
    request_id: str,
    page_start: int | None = None,
    page_end: int | None = None,
    page_size: int | None = None,
    timestamp: str | None = None,
) -> dict[str, object]:
    document_id = _require_non_empty(document_id, "document_id")
    request_id = _require_non_empty(request_id, "request_id")
    if timestamp is None:
        timestamp = datetime.now(timezone.utc).isoformat()
    else:
        timestamp = _require_non_empty(timestamp, "timestamp")

    assert_text_only_anchor_editability(blocks, anchors)
    windowed_blocks, total_pages, loaded_page_range = filter_blocks_window(
        blocks,
        page_start=page_start,
        page_end=page_end,
        page_size=page_size,
    )

    data: dict[str, object] = {
        "documentId": document_id,
        "blocks": [block.to_payload() for block in windowed_blocks],
    }
    if total_pages is not None:
        data["totalPages"] = total_pages
    if loaded_page_range is not None:
        data["loadedPageRange"] = loaded_page_range

    assert_blocks_payload_contract_shape(data)
    return {
        "data": data,
        "meta": {
            "requestId": request_id,
            "timestamp": timestamp,
        },
    }


def assert_blocks_payload_contract_shape(payload: dict[str, object]) -> None:
    if not isinstance(payload, dict):
        raise BlocksEndpointInvariantError("payload must be a dict")

    document_id = payload.get("documentId")
    if not isinstance(document_id, str) or not document_id.strip():
        raise BlocksEndpointInvariantError("documentId must be a non-empty string")

    blocks = payload.get("blocks")
    if not isinstance(blocks, list):
        raise BlocksEndpointInvariantError("blocks must be a list")

    for index, block in enumerate(blocks):
        if not isinstance(block, dict):
            raise BlocksEndpointInvariantError(f"blocks[{index}] must be an object")
        block_type = block.get("blockType")
        if not isinstance(block_type, str):
            raise BlocksEndpointInvariantError(
                f"blocks[{index}].blockType must be a string"
            )
        _require_block_type(block_type)

        for key in block:
            normalized = key.replace("_", "").replace("-", "").lower()
            if any(fragment == normalized for fragment in FORBIDDEN_BLOCK_FIELD_FRAGMENTS):
                raise BlocksEndpointInvariantError(
                    f"blocks[{index}].{key} is forbidden; editability stays implicit via anchors"
                )

