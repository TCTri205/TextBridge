from __future__ import annotations

from dataclasses import dataclass
import importlib.util
import json
from pathlib import Path
from statistics import median
import sys

try:
    from .content_policy import ContentPolicyVerifier, create_content_policy_verifier
except ImportError:  # pragma: no cover - fallback for direct file loading in tests
    _CONTENT_POLICY_PATH = Path(__file__).with_name("content_policy.py")
    _CONTENT_POLICY_SPEC = importlib.util.spec_from_file_location(
        "textbridge_worker_parse.content_policy",
        _CONTENT_POLICY_PATH,
    )
    if _CONTENT_POLICY_SPEC is None or _CONTENT_POLICY_SPEC.loader is None:
        raise
    _CONTENT_POLICY_MODULE = importlib.util.module_from_spec(_CONTENT_POLICY_SPEC)
    sys.modules.setdefault("textbridge_worker_parse.content_policy", _CONTENT_POLICY_MODULE)
    _CONTENT_POLICY_SPEC.loader.exec_module(_CONTENT_POLICY_MODULE)
    ContentPolicyVerifier = _CONTENT_POLICY_MODULE.ContentPolicyVerifier
    create_content_policy_verifier = _CONTENT_POLICY_MODULE.create_content_policy_verifier


CANONICAL_RUNTIME_PROFILE_PATH = (
    Path(__file__).resolve().parents[4]
    / "packages"
    / "config"
    / "src"
    / "canonical-runtime-profile.json"
)
OBSERVABILITY_PACK_PATH = (
    Path(__file__).resolve().parents[4]
    / "packages"
    / "config"
    / "src"
    / "observability-pack.json"
)
UI_DOMAIN = "UI"
MANGA_DOMAIN = "MANGA"
ALLOWED_DOMAINS = (UI_DOMAIN, MANGA_DOMAIN)
MANGA_READING_ORDER_CONFIDENCE_THRESHOLD = 0.70
LAYOUT_POLICY_VERSION = "layout-stage2-v1"


def load_canonical_runtime_profile() -> dict[str, object]:
    return json.loads(CANONICAL_RUNTIME_PROFILE_PATH.read_text(encoding="utf-8"))


def load_observability_pack() -> dict[str, object]:
    return json.loads(OBSERVABILITY_PACK_PATH.read_text(encoding="utf-8"))


@dataclass(frozen=True)
class ParseJob:
    job_id: str
    profile: str
    source_uri: str
    worker_concurrency: int
    queue_prefetch: int
    thread_caps: dict[str, str]
    retry_policies: dict[str, dict[str, object]]
    observability_pack: dict[str, object]


@dataclass(frozen=True)
class Stage2LayoutInvariantError(ValueError):
    message: str

    def __str__(self) -> str:
        return self.message


@dataclass(frozen=True)
class TextBlock:
    block_id: str
    page: int
    left: float
    top: float
    width: float
    height: float
    angle: float
    reading_order: int | None = None

    @property
    def right(self) -> float:
        return self.left + self.width

    @property
    def bottom(self) -> float:
        return self.top + self.height

    @property
    def center_y(self) -> float:
        return self.top + (self.height / 2.0)


@dataclass(frozen=True)
class ResolvedLine:
    line_id: str
    page: int
    block_ids: tuple[str, ...]
    top: float
    bottom: float
    left: float
    right: float
    engine_reading_order: int | None

    def to_payload(self) -> dict[str, object]:
        return {
            "lineId": self.line_id,
            "page": self.page,
            "blockIds": list(self.block_ids),
            "top": self.top,
            "bottom": self.bottom,
            "left": self.left,
            "right": self.right,
            "engineReadingOrder": self.engine_reading_order,
        }


@dataclass(frozen=True)
class ResolvedParagraph:
    paragraph_id: str
    page: int
    line_ids: tuple[str, ...]
    block_ids: tuple[str, ...]

    def to_payload(self) -> dict[str, object]:
        return {
            "paragraphId": self.paragraph_id,
            "page": self.page,
            "lineIds": list(self.line_ids),
            "blockIds": list(self.block_ids),
        }


@dataclass(frozen=True)
class Stage2LayoutResolution:
    domain: str
    layout_policy_version: str
    reading_order_source: str
    reading_order_confidence: float | None
    height_median: float
    ordered_block_ids: tuple[str, ...]
    lines: tuple[ResolvedLine, ...]
    paragraphs: tuple[ResolvedParagraph, ...]

    def to_payload(self) -> dict[str, object]:
        return {
            "domain": self.domain,
            "layoutPolicyVersion": self.layout_policy_version,
            "readingOrderSource": self.reading_order_source,
            "readingOrderConfidence": self.reading_order_confidence,
            "heightMedian": self.height_median,
            "orderedBlockIds": list(self.ordered_block_ids),
            "lines": [line.to_payload() for line in self.lines],
            "paragraphs": [paragraph.to_payload() for paragraph in self.paragraphs],
        }


@dataclass(frozen=True)
class _LineDraft:
    page: int
    block_ids: tuple[str, ...]
    top: float
    bottom: float
    left: float
    right: float
    engine_reading_order: int | None


def create_parse_content_policy_verifier() -> ContentPolicyVerifier:
    return create_content_policy_verifier()


def bootstrap_parse_worker() -> ParseJob:
    runtime_profile = load_canonical_runtime_profile()
    observability_pack = load_observability_pack()
    worker = runtime_profile["worker"]
    return ParseJob(
        job_id="bootstrap-parse",
        profile=str(runtime_profile["profileName"]),
        source_uri="workspace://bootstrap/input",
        worker_concurrency=int(worker["concurrency"]),
        queue_prefetch=int(worker["queuePrefetch"]),
        thread_caps=dict(worker["threadCaps"]),
        retry_policies=dict(runtime_profile["retryPolicies"]),
        observability_pack={
            "story_ref": observability_pack["storyRef"],
            "allowed_label_keys": list(observability_pack["lowCardinalityPolicy"]["allowedLabelKeys"]),
            "signals": [
                signal
                for signal in observability_pack["signals"]
                if "worker-parse" in signal["services"]
            ],
        },
    )


def _require_domain(domain: object) -> str:
    if not isinstance(domain, str):
        raise Stage2LayoutInvariantError("domain must be a string")
    normalized = domain.strip().upper()
    if normalized not in ALLOWED_DOMAINS:
        raise Stage2LayoutInvariantError(
            f"domain must be one of {ALLOWED_DOMAINS}, got {domain!r}"
        )
    return normalized


def _require_float(value: object, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise Stage2LayoutInvariantError(f"{field_name} must be numeric")
    return float(value)


def _require_int(value: object, field_name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise Stage2LayoutInvariantError(f"{field_name} must be an int")
    return value


def _require_block_id(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise Stage2LayoutInvariantError("block id must be a non-empty string")
    return value.strip()


def _normalize_text_blocks(blocks: object) -> tuple[TextBlock, ...]:
    if not isinstance(blocks, list):
        raise Stage2LayoutInvariantError("blocks must be a list")

    normalized: list[TextBlock] = []
    seen_ids: set[str] = set()
    for block in blocks:
        if not isinstance(block, dict):
            raise Stage2LayoutInvariantError("each block must be a dict")
        if block.get("blockType") != "TEXT":
            continue

        block_id = _require_block_id(block.get("id"))
        if block_id in seen_ids:
            raise Stage2LayoutInvariantError(f"duplicate TEXT block id {block_id!r}")
        seen_ids.add(block_id)

        page = _require_int(block.get("page"), f"page for {block_id}")
        if page < 0:
            raise Stage2LayoutInvariantError(f"page must be a non-negative int for {block_id}")

        bounding_box = block.get("boundingBox")
        if not isinstance(bounding_box, dict):
            raise Stage2LayoutInvariantError(f"boundingBox must be a dict for {block_id}")

        left = _require_float(bounding_box.get("x"), f"boundingBox.x for {block_id}")
        top = _require_float(bounding_box.get("y"), f"boundingBox.y for {block_id}")
        width = _require_float(bounding_box.get("w"), f"boundingBox.w for {block_id}")
        height = _require_float(bounding_box.get("h"), f"boundingBox.h for {block_id}")
        if width <= 0 or height <= 0:
            raise Stage2LayoutInvariantError(
                f"boundingBox width/height must be > 0 for {block_id}"
            )

        reading_order = block.get("readingOrder")
        if reading_order is not None:
            reading_order = _require_int(reading_order, f"readingOrder for {block_id}")
        if reading_order is not None and reading_order < 0:
            raise Stage2LayoutInvariantError(
                f"readingOrder must be a non-negative int when provided for {block_id}"
            )

        normalized.append(
            TextBlock(
                block_id=block_id,
                page=page,
                left=left,
                top=top,
                width=width,
                height=height,
                angle=_require_float(block.get("angle", 0.0), f"angle for {block_id}"),
                reading_order=reading_order,
            )
        )

    return tuple(
        sorted(
            normalized,
            key=lambda block: (block.page, block.top, block.left, block.block_id),
        )
    )


def _height_median(blocks: tuple[TextBlock, ...]) -> float:
    if not blocks:
        raise Stage2LayoutInvariantError("at least one TEXT block is required")
    return float(median(block.height for block in blocks))


def _vertical_overlap_ratio(first: TextBlock, second: TextBlock) -> float:
    overlap = min(first.bottom, second.bottom) - max(first.top, second.top)
    if overlap <= 0:
        return 0.0
    return overlap / min(first.height, second.height)


def _center_y_threshold_factor(domain: str, first: TextBlock, second: TextBlock) -> float:
    high_angle = max(abs(first.angle), abs(second.angle)) > 20.0
    if domain == UI_DOMAIN:
        return 0.50 if high_angle else 0.35
    return 0.55 if high_angle else 0.40


def _same_line(domain: str, height_median: float, first: TextBlock, second: TextBlock) -> bool:
    center_y_delta = abs(first.center_y - second.center_y)
    threshold = _center_y_threshold_factor(domain, first, second) * height_median
    return center_y_delta <= threshold and _vertical_overlap_ratio(first, second) >= 0.45


def _line_block_sort_key(
    block: TextBlock,
    *,
    domain: str,
    use_extraction_order: bool,
) -> tuple[float, ... | str]:
    if use_extraction_order and block.reading_order is not None:
        horizontal = -block.left if domain == MANGA_DOMAIN else block.left
        return (block.reading_order, block.top, horizontal, block.block_id)
    if domain == UI_DOMAIN:
        return (block.left, block.top, block.block_id)
    return (-block.left, block.top, block.block_id)


def _build_line_drafts(
    blocks: tuple[TextBlock, ...],
    *,
    domain: str,
    height_median: float,
) -> tuple[_LineDraft, ...]:
    drafts: list[_LineDraft] = []
    for page in sorted({block.page for block in blocks}):
        page_blocks = [block for block in blocks if block.page == page]
        adjacency: dict[str, set[str]] = {block.block_id: set() for block in page_blocks}
        blocks_by_id = {block.block_id: block for block in page_blocks}

        for index, first in enumerate(page_blocks):
            for second in page_blocks[index + 1 :]:
                if _same_line(domain, height_median, first, second):
                    adjacency[first.block_id].add(second.block_id)
                    adjacency[second.block_id].add(first.block_id)

        remaining = {block.block_id for block in page_blocks}
        while remaining:
            start = min(remaining)
            queue = [start]
            component: list[str] = []
            remaining.remove(start)
            while queue:
                block_id = queue.pop()
                component.append(block_id)
                for neighbor in sorted(adjacency[block_id]):
                    if neighbor in remaining:
                        remaining.remove(neighbor)
                        queue.append(neighbor)

            component_blocks = [blocks_by_id[block_id] for block_id in sorted(component)]
            ordered_block_ids = tuple(
                block.block_id
                for block in sorted(
                    component_blocks,
                    key=lambda block: _line_block_sort_key(
                        block,
                        domain=domain,
                        use_extraction_order=False,
                    ),
                )
            )
            engine_orders = [block.reading_order for block in component_blocks]
            drafts.append(
                _LineDraft(
                    page=page,
                    block_ids=ordered_block_ids,
                    top=min(block.top for block in component_blocks),
                    bottom=max(block.bottom for block in component_blocks),
                    left=min(block.left for block in component_blocks),
                    right=max(block.right for block in component_blocks),
                    engine_reading_order=(
                        min(order for order in engine_orders if order is not None)
                        if all(order is not None for order in engine_orders)
                        else None
                    ),
                )
            )

    return tuple(drafts)


def _can_use_manga_extraction_order(
    lines: tuple[_LineDraft, ...],
    *,
    reading_order_confidence: float | None,
) -> bool:
    if reading_order_confidence is None:
        return False
    if reading_order_confidence < MANGA_READING_ORDER_CONFIDENCE_THRESHOLD:
        return False
    engine_orders = [line.engine_reading_order for line in lines]
    if any(order is None for order in engine_orders):
        return False
    return len(set(engine_orders)) == len(engine_orders)


def _line_sort_key(
    line: _LineDraft,
    *,
    domain: str,
    reading_order_source: str,
) -> tuple[float | int | str, ...]:
    first_block_id = min(line.block_ids)
    if domain == MANGA_DOMAIN and reading_order_source == "extraction":
        return (
            line.page,
            line.engine_reading_order if line.engine_reading_order is not None else 0,
            line.top,
            -line.left,
            first_block_id,
        )
    if domain == UI_DOMAIN:
        return (line.page, line.top, line.left, first_block_id)
    return (line.page, line.top, -line.left, first_block_id)


def _ordered_line_block_ids(
    line: _LineDraft,
    *,
    domain: str,
    reading_order_source: str,
    blocks_by_id: dict[str, TextBlock],
) -> tuple[str, ...]:
    use_extraction_order = domain == MANGA_DOMAIN and reading_order_source == "extraction"
    line_blocks = [blocks_by_id[block_id] for block_id in line.block_ids]
    return tuple(
        block.block_id
        for block in sorted(
            line_blocks,
            key=lambda block: _line_block_sort_key(
                block,
                domain=domain,
                use_extraction_order=use_extraction_order,
            ),
        )
    )


def _paragraph_alignment_delta(first: ResolvedLine, second: ResolvedLine, *, domain: str) -> float:
    if domain == UI_DOMAIN:
        return abs(first.left - second.left)
    return abs(first.right - second.right)


def _build_paragraphs(
    lines: tuple[ResolvedLine, ...],
    *,
    domain: str,
    height_median: float,
) -> tuple[ResolvedParagraph, ...]:
    if not lines:
        return ()

    paragraphs: list[ResolvedParagraph] = []
    current_lines: list[ResolvedLine] = [lines[0]]
    paragraph_index = 1
    for line in lines[1:]:
        previous = current_lines[-1]
        line_gap = max(0.0, line.top - previous.bottom)
        aligned = _paragraph_alignment_delta(previous, line, domain=domain) <= (0.60 * height_median)
        same_page = line.page == previous.page
        should_merge = same_page and line_gap <= (0.80 * height_median) and aligned
        if should_merge:
            current_lines.append(line)
            continue

        paragraphs.append(
            ResolvedParagraph(
                paragraph_id=f"paragraph-{paragraph_index:03d}",
                page=current_lines[0].page,
                line_ids=tuple(item.line_id for item in current_lines),
                block_ids=tuple(block_id for item in current_lines for block_id in item.block_ids),
            )
        )
        paragraph_index += 1
        current_lines = [line]

    paragraphs.append(
        ResolvedParagraph(
            paragraph_id=f"paragraph-{paragraph_index:03d}",
            page=current_lines[0].page,
            line_ids=tuple(item.line_id for item in current_lines),
            block_ids=tuple(block_id for item in current_lines for block_id in item.block_ids),
        )
    )
    return tuple(paragraphs)


def resolve_stage2_layout(
    blocks: object,
    *,
    domain: str,
    reading_order_confidence: float | None = None,
) -> Stage2LayoutResolution:
    normalized_domain = _require_domain(domain)
    normalized_confidence: float | None = None
    if reading_order_confidence is not None:
        normalized_confidence = _require_float(
            reading_order_confidence,
            "reading_order_confidence",
        )
        if not 0.0 <= normalized_confidence <= 1.0:
            raise Stage2LayoutInvariantError(
                "reading_order_confidence must be between 0.0 and 1.0"
            )

    text_blocks = _normalize_text_blocks(blocks)
    height_median = _height_median(text_blocks)
    line_drafts = _build_line_drafts(
        text_blocks,
        domain=normalized_domain,
        height_median=height_median,
    )

    reading_order_source = "heuristic"
    if normalized_domain == MANGA_DOMAIN and _can_use_manga_extraction_order(
        line_drafts,
        reading_order_confidence=normalized_confidence,
    ):
        reading_order_source = "extraction"

    blocks_by_id = {block.block_id: block for block in text_blocks}
    ordered_line_drafts = tuple(
        sorted(
            line_drafts,
            key=lambda line: _line_sort_key(
                line,
                domain=normalized_domain,
                reading_order_source=reading_order_source,
            ),
        )
    )
    resolved_lines = tuple(
        ResolvedLine(
            line_id=f"line-{index:03d}",
            page=line.page,
            block_ids=_ordered_line_block_ids(
                line,
                domain=normalized_domain,
                reading_order_source=reading_order_source,
                blocks_by_id=blocks_by_id,
            ),
            top=line.top,
            bottom=line.bottom,
            left=line.left,
            right=line.right,
            engine_reading_order=line.engine_reading_order,
        )
        for index, line in enumerate(ordered_line_drafts, start=1)
    )
    paragraphs = _build_paragraphs(
        resolved_lines,
        domain=normalized_domain,
        height_median=height_median,
    )
    ordered_block_ids = tuple(
        block_id
        for line in resolved_lines
        for block_id in line.block_ids
    )
    return Stage2LayoutResolution(
        domain=normalized_domain,
        layout_policy_version=LAYOUT_POLICY_VERSION,
        reading_order_source=reading_order_source,
        reading_order_confidence=normalized_confidence,
        height_median=height_median,
        ordered_block_ids=ordered_block_ids,
        lines=resolved_lines,
        paragraphs=paragraphs,
    )


def main() -> int:
    bootstrap_parse_worker()
    return 0
