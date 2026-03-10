#!/usr/bin/env python3
"""Large-document virtualization helpers for E6-S7."""

from __future__ import annotations

from dataclasses import dataclass


LARGE_DOCUMENT_TEXT_BLOCK_THRESHOLD = 3000
LARGE_DOCUMENT_PREFETCH_RADIUS = 1


class LargeDocumentVirtualizationError(ValueError):
    """Raised when virtualization inputs violate the canonical FE contract."""


@dataclass(frozen=True)
class BlocksWindowRequest:
    page_start: int
    page_end: int


def _require_non_negative_int(value: object, field_name: str) -> int:
    if not isinstance(value, int) or value < 0:
        raise LargeDocumentVirtualizationError(f"{field_name} must be a non-negative integer")
    return value


def clamp_page(page: int, total_pages: int) -> int:
    page = _require_non_negative_int(page, "page")
    total_pages = _require_non_negative_int(total_pages, "total_pages")
    if total_pages == 0:
        return 0
    return min(page, total_pages - 1)


def derive_blocks_window_request(
    *,
    current_page: int,
    total_pages: int,
    prefetch_radius: int = LARGE_DOCUMENT_PREFETCH_RADIUS,
) -> BlocksWindowRequest:
    total_pages = _require_non_negative_int(total_pages, "total_pages")
    prefetch_radius = _require_non_negative_int(prefetch_radius, "prefetch_radius")
    safe_page = clamp_page(current_page, total_pages)

    if total_pages == 0:
        return BlocksWindowRequest(page_start=0, page_end=0)

    return BlocksWindowRequest(
        page_start=max(0, safe_page - prefetch_radius),
        page_end=min(total_pages - 1, safe_page + prefetch_radius),
    )


def derive_loaded_page_range(
    *,
    current_page: int,
    total_pages: int,
    prefetch_radius: int = LARGE_DOCUMENT_PREFETCH_RADIUS,
) -> dict[str, int]:
    window = derive_blocks_window_request(
        current_page=current_page,
        total_pages=total_pages,
        prefetch_radius=prefetch_radius,
    )
    return {"from": window.page_start, "to": window.page_end}


def derive_large_document_mode(*, text_block_count: int) -> str:
    text_block_count = _require_non_negative_int(text_block_count, "text_block_count")
    if text_block_count >= LARGE_DOCUMENT_TEXT_BLOCK_THRESHOLD:
        return "degraded"
    return "standard"


def derive_prefetch_behavior(*, mode: str, is_background: bool) -> str:
    if mode not in ("standard", "degraded"):
        raise LargeDocumentVirtualizationError("mode must be 'standard' or 'degraded'")
    if not isinstance(is_background, bool):
        raise LargeDocumentVirtualizationError("is_background must be a boolean")
    if mode == "degraded" or is_background:
        return "viewport_only"
    return "viewport_plus_neighbors"
