#!/usr/bin/env python3
"""Deterministic incremental recompute helpers for E5-S4.

This module models the story-local implementation slice for:
- block-level cache key construction,
- edited-block plus neighborhood invalidation,
- deterministic invalidate-reason priority and execution ordering.
"""

from __future__ import annotations

from dataclasses import dataclass


NEIGHBOR_OVERLAP_THRESHOLD = 0.15
INVALIDATE_REASON_PRIORITY = (
    "SELF_EDIT",
    "NEIGHBOR_OVERLAP",
    "POLICY_VERSION_MISMATCH",
)


@dataclass(frozen=True)
class IncrementalRecomputeInvariantError(ValueError):
    """Raised when recompute/invalidation inputs violate the contract."""

    message: str

    def __str__(self) -> str:
        return self.message


@dataclass(frozen=True)
class Point:
    x: float
    y: float


@dataclass(frozen=True)
class TextBlock:
    block_id: str
    page: int
    polygon: tuple[Point, ...]
    block_type: str = "TEXT"


@dataclass(frozen=True)
class InvalidationDecision:
    block_id: str
    reasons: tuple[str, ...]
    selected_reason: str
    overlap_ratio: float
    cache_key: str

    def to_payload(self) -> dict[str, object]:
        return {
            "blockId": self.block_id,
            "reasons": list(self.reasons),
            "selectedReason": self.selected_reason,
            "overlapRatio": self.overlap_ratio,
            "cacheKey": self.cache_key,
        }


@dataclass(frozen=True)
class IncrementalRecomputePlan:
    edited_block_id: str
    invalidated_block_ids: tuple[str, ...]
    rerun_scope: str
    decisions: tuple[InvalidationDecision, ...]

    def to_payload(self) -> dict[str, object]:
        return {
            "editedBlockId": self.edited_block_id,
            "rerunScope": self.rerun_scope,
            "invalidatedBlockIds": list(self.invalidated_block_ids),
            "decisions": [decision.to_payload() for decision in self.decisions],
        }


def _require_non_empty(value: object, field_name: str) -> str:
    if not isinstance(value, str):
        raise IncrementalRecomputeInvariantError(f"{field_name} must be a string")
    normalized = value.strip()
    if not normalized:
        raise IncrementalRecomputeInvariantError(f"{field_name} must be non-empty")
    return normalized


def _require_int(value: object, field_name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise IncrementalRecomputeInvariantError(f"{field_name} must be an int")
    return value


def _require_float(value: object, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise IncrementalRecomputeInvariantError(f"{field_name} must be numeric")
    return float(value)


def _normalize_point(raw_point: object, *, field_name: str) -> Point:
    if not isinstance(raw_point, dict):
        raise IncrementalRecomputeInvariantError(f"{field_name} must be a dict")
    return Point(
        x=_require_float(raw_point.get("x"), f"{field_name}.x"),
        y=_require_float(raw_point.get("y"), f"{field_name}.y"),
    )


def _polygon_area(points: tuple[Point, ...]) -> float:
    if len(points) < 3:
        raise IncrementalRecomputeInvariantError("polygon must have at least 3 points")
    doubled_area = 0.0
    for index, point in enumerate(points):
        nxt = points[(index + 1) % len(points)]
        doubled_area += (point.x * nxt.y) - (nxt.x * point.y)
    area = abs(doubled_area) / 2.0
    if area <= 0.0:
        raise IncrementalRecomputeInvariantError("polygon area must be > 0")
    return area


def _inside(point: Point, edge_start: Point, edge_end: Point) -> bool:
    cross = ((edge_end.x - edge_start.x) * (point.y - edge_start.y)) - (
        (edge_end.y - edge_start.y) * (point.x - edge_start.x)
    )
    return cross >= -1e-9


def _segment_intersection(
    line_start: Point,
    line_end: Point,
    clip_start: Point,
    clip_end: Point,
) -> Point:
    x1, y1 = line_start.x, line_start.y
    x2, y2 = line_end.x, line_end.y
    x3, y3 = clip_start.x, clip_start.y
    x4, y4 = clip_end.x, clip_end.y
    denominator = ((x1 - x2) * (y3 - y4)) - ((y1 - y2) * (x3 - x4))
    if abs(denominator) <= 1e-12:
        return line_end
    det_first = (x1 * y2) - (y1 * x2)
    det_second = (x3 * y4) - (y3 * x4)
    return Point(
        x=((det_first * (x3 - x4)) - ((x1 - x2) * det_second)) / denominator,
        y=((det_first * (y3 - y4)) - ((y1 - y2) * det_second)) / denominator,
    )


def _clip_polygon(
    subject_polygon: tuple[Point, ...],
    clip_polygon: tuple[Point, ...],
) -> tuple[Point, ...]:
    output = list(subject_polygon)
    for index, clip_end in enumerate(clip_polygon):
        clip_start = clip_polygon[index - 1]
        input_polygon = output
        output = []
        if not input_polygon:
            break
        previous = input_polygon[-1]
        for current in input_polygon:
            current_inside = _inside(current, clip_start, clip_end)
            previous_inside = _inside(previous, clip_start, clip_end)
            if current_inside:
                if not previous_inside:
                    output.append(
                        _segment_intersection(previous, current, clip_start, clip_end)
                    )
                output.append(current)
            elif previous_inside:
                output.append(
                    _segment_intersection(previous, current, clip_start, clip_end)
                )
            previous = current
    return tuple(output)


def _normalize_block(raw_block: object) -> TextBlock:
    if not isinstance(raw_block, dict):
        raise IncrementalRecomputeInvariantError("each block must be a dict")
    block_type = raw_block.get("blockType", "TEXT")
    if block_type != "TEXT":
        raise IncrementalRecomputeInvariantError("only TEXT blocks are supported")
    polygon = raw_block.get("polygon")
    if not isinstance(polygon, list):
        raise IncrementalRecomputeInvariantError("polygon must be a list")
    normalized_polygon = tuple(
        _normalize_point(point, field_name="polygon") for point in polygon
    )
    _polygon_area(normalized_polygon)
    return TextBlock(
        block_id=_require_non_empty(raw_block.get("id"), "id"),
        page=_require_int(raw_block.get("page"), "page"),
        polygon=normalized_polygon,
        block_type=block_type,
    )


def normalize_text_blocks(blocks: object) -> tuple[TextBlock, ...]:
    if not isinstance(blocks, list):
        raise IncrementalRecomputeInvariantError("blocks must be a list")
    normalized = tuple(_normalize_block(block) for block in blocks)
    if not normalized:
        raise IncrementalRecomputeInvariantError("at least one TEXT block is required")
    seen_ids: set[str] = set()
    for block in normalized:
        if block.page < 0:
            raise IncrementalRecomputeInvariantError(
                f"page must be a non-negative int for {block.block_id}"
            )
        if block.block_id in seen_ids:
            raise IncrementalRecomputeInvariantError(
                f"duplicate TEXT block id {block.block_id!r}"
            )
        seen_ids.add(block.block_id)
    return tuple(sorted(normalized, key=lambda block: (block.page, block.block_id)))


def build_artifact_cache_key(
    *,
    snapshot_id: str,
    block_id: str,
    render_mode: str,
    quality_mode: str,
    artifact_type: str,
    algo_version: str,
) -> str:
    parts = (
        _require_non_empty(snapshot_id, "snapshot_id"),
        _require_non_empty(block_id, "block_id"),
        _require_non_empty(render_mode, "render_mode"),
        _require_non_empty(quality_mode, "quality_mode"),
        _require_non_empty(artifact_type, "artifact_type"),
        _require_non_empty(algo_version, "algo_version"),
    )
    return ":".join(parts)


def compute_overlap_ratio(
    edited_polygon: tuple[Point, ...],
    candidate_polygon: tuple[Point, ...],
) -> float:
    clipped = _clip_polygon(candidate_polygon, edited_polygon)
    if not clipped:
        return 0.0
    intersection_area = _polygon_area(clipped)
    candidate_area = _polygon_area(candidate_polygon)
    return intersection_area / candidate_area


def _selected_reason(reasons: tuple[str, ...]) -> str:
    for reason in INVALIDATE_REASON_PRIORITY:
        if reason in reasons:
            return reason
    raise IncrementalRecomputeInvariantError("reasons must not be empty")


def plan_incremental_recompute(
    blocks: object,
    *,
    edited_block_id: str,
    new_polygon: object,
    snapshot_id: str,
    render_mode: str,
    quality_mode: str,
    artifact_type: str,
    algo_version: str,
    changed_fields: tuple[str, ...] = ("newText",),
    policy_version_mismatch_block_ids: tuple[str, ...] = (),
) -> IncrementalRecomputePlan:
    normalized_blocks = normalize_text_blocks(blocks)
    edited_block_id = _require_non_empty(edited_block_id, "edited_block_id")
    if not isinstance(new_polygon, list):
        raise IncrementalRecomputeInvariantError("new_polygon must be a list")
    normalized_new_polygon = tuple(
        _normalize_point(point, field_name="new_polygon") for point in new_polygon
    )
    _polygon_area(normalized_new_polygon)

    if not changed_fields:
        raise IncrementalRecomputeInvariantError("changed_fields must not be empty")
    for field_name in changed_fields:
        _require_non_empty(field_name, "changed_field")

    blocks_by_id = {block.block_id: block for block in normalized_blocks}
    if edited_block_id not in blocks_by_id:
        raise IncrementalRecomputeInvariantError(
            f"edited block {edited_block_id!r} is not present"
        )
    edited_block = blocks_by_id[edited_block_id]
    mismatch_ids = {
        _require_non_empty(block_id, "policy_version_mismatch_block_id")
        for block_id in policy_version_mismatch_block_ids
    }
    unknown_mismatch_ids = mismatch_ids - set(blocks_by_id)
    if unknown_mismatch_ids:
        raise IncrementalRecomputeInvariantError(
            "policy_version_mismatch_block_ids must reference known blocks"
        )

    decisions: list[InvalidationDecision] = []
    for block in normalized_blocks:
        reasons: list[str] = []
        overlap_ratio = 0.0

        if block.block_id == edited_block_id:
            if any(field in {"newText", "styleOverrides"} for field in changed_fields):
                reasons.append("SELF_EDIT")
            overlap_ratio = 1.0
        elif block.page == edited_block.page:
            overlap_ratio = compute_overlap_ratio(normalized_new_polygon, block.polygon)
            if overlap_ratio > NEIGHBOR_OVERLAP_THRESHOLD:
                reasons.append("NEIGHBOR_OVERLAP")

        if block.block_id in mismatch_ids:
            reasons.append("POLICY_VERSION_MISMATCH")

        if not reasons:
            continue

        ordered_reasons = tuple(
            reason for reason in INVALIDATE_REASON_PRIORITY if reason in reasons
        )
        decisions.append(
            InvalidationDecision(
                block_id=block.block_id,
                reasons=ordered_reasons,
                selected_reason=_selected_reason(ordered_reasons),
                overlap_ratio=round(overlap_ratio, 6),
                cache_key=build_artifact_cache_key(
                    snapshot_id=snapshot_id,
                    block_id=block.block_id,
                    render_mode=render_mode,
                    quality_mode=quality_mode,
                    artifact_type=artifact_type,
                    algo_version=algo_version,
                ),
            )
        )

    ordered_decisions = tuple(sorted(decisions, key=lambda decision: decision.block_id))
    return IncrementalRecomputePlan(
        edited_block_id=edited_block_id,
        invalidated_block_ids=tuple(
            decision.block_id for decision in ordered_decisions
        ),
        rerun_scope="block-level",
        decisions=ordered_decisions,
    )
