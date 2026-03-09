#!/usr/bin/env python3
"""Provider adapter normalization helpers for E4-S1.

This module encodes the contract-level rules for provider adapter ingestion:
- invalid provider payloads and grounding map to canonical error codes,
- provider input is normalized through orientation correction, format
  whitelist checks, and deterministic resize/downsample for the CPU 8GB
  baseline,
- inputs that cannot be safely normalized under the release profile fail fast.
"""

from __future__ import annotations

from dataclasses import dataclass
import math


ALLOWED_PROVIDER_FORMATS = ("JPEG", "JPG", "PNG", "WEBP", "TIFF", "TIF", "PDF")

ERROR_PROVIDER_PAYLOAD_INVALID = "ERROR_PROVIDER_PAYLOAD_INVALID"
ERROR_PROVIDER_GROUNDING_INVALID = "ERROR_PROVIDER_GROUNDING_INVALID"
ERROR_PROVIDER_PAGE_DIMENSIONS_MISSING = "ERROR_PROVIDER_PAGE_DIMENSIONS_MISSING"
ERROR_ADAPTER_NORMALIZATION_FAILED = "ERROR_ADAPTER_NORMALIZATION_FAILED"


class ProviderAdapterInvariantError(ValueError):
    """Raised when provider adapter inputs violate canonical invariants."""

    def __init__(
        self,
        message: str,
        *,
        error_code: str,
        status_code: int,
        retryable: bool,
    ) -> None:
        super().__init__(message)
        self.error_code = error_code
        self.status_code = status_code
        self.retryable = retryable


@dataclass(frozen=True)
class AdapterRuntimeProfile:
    profile_name: str
    max_long_edge_px: int
    max_total_pixels: int
    max_downsample_ratio: float
    memory_budget_mb: int
    allowed_formats: tuple[str, ...] = ALLOWED_PROVIDER_FORMATS


@dataclass(frozen=True)
class NormalizedPage:
    page: int
    image_format: str
    source_width: int
    source_height: int
    source_rotation_degrees: int
    corrected_width: int
    corrected_height: int
    normalized_width: int
    normalized_height: int
    downsample_scale: float

    def to_payload(self) -> dict[str, object]:
        return {
            "page": self.page,
            "imageFormat": self.image_format,
            "sourceWidth": self.source_width,
            "sourceHeight": self.source_height,
            "sourceRotationDegrees": self.source_rotation_degrees,
            "correctedWidth": self.corrected_width,
            "correctedHeight": self.corrected_height,
            "normalizedWidth": self.normalized_width,
            "normalizedHeight": self.normalized_height,
            "downsampleScale": self.downsample_scale,
        }


@dataclass(frozen=True)
class NormalizedChunk:
    provider_chunk_id: str
    page: int
    normalized_box: dict[str, float]
    pixel_box: dict[str, int]
    text: str | None = None

    def to_payload(self) -> dict[str, object]:
        payload: dict[str, object] = {
            "providerChunkId": self.provider_chunk_id,
            "page": self.page,
            "normalizedBox": self.normalized_box,
            "pixelBox": self.pixel_box,
        }
        if self.text is not None:
            payload["text"] = self.text
        return payload


@dataclass(frozen=True)
class NormalizedProviderPayload:
    provider: str
    provider_payload_version: str
    runtime_profile: str
    pages: tuple[NormalizedPage, ...]
    chunks: tuple[NormalizedChunk, ...]

    def to_payload(self) -> dict[str, object]:
        return {
            "provider": self.provider,
            "providerPayloadVersion": self.provider_payload_version,
            "runtimeProfile": self.runtime_profile,
            "pages": [page.to_payload() for page in self.pages],
            "chunks": [chunk.to_payload() for chunk in self.chunks],
        }


BASELINE_CPU_8GB_PROFILE = AdapterRuntimeProfile(
    profile_name="cpu-8gb",
    max_long_edge_px=4096,
    max_total_pixels=16_777_216,
    max_downsample_ratio=8.0,
    memory_budget_mb=6800,
)


def _raise_error(
    message: str,
    *,
    error_code: str,
    status_code: int,
    retryable: bool,
) -> None:
    raise ProviderAdapterInvariantError(
        message,
        error_code=error_code,
        status_code=status_code,
        retryable=retryable,
    )


def _require_non_empty(value: object, field_name: str) -> str:
    if not isinstance(value, str):
        _raise_error(
            f"{field_name} must be a string",
            error_code=ERROR_PROVIDER_PAYLOAD_INVALID,
            status_code=400,
            retryable=False,
        )
    normalized = value.strip()
    if not normalized:
        _raise_error(
            f"{field_name} must be non-empty",
            error_code=ERROR_PROVIDER_PAYLOAD_INVALID,
            status_code=400,
            retryable=False,
        )
    return normalized


def _require_dict(value: object, field_name: str) -> dict[str, object]:
    if not isinstance(value, dict):
        _raise_error(
            f"{field_name} must be a dict",
            error_code=ERROR_PROVIDER_PAYLOAD_INVALID,
            status_code=400,
            retryable=False,
        )
    return value


def _require_list(value: object, field_name: str) -> list[object]:
    if not isinstance(value, list):
        _raise_error(
            f"{field_name} must be a list",
            error_code=ERROR_PROVIDER_PAYLOAD_INVALID,
            status_code=400,
            retryable=False,
        )
    return value


def _require_page_dimension(value: object, field_name: str) -> int:
    if not isinstance(value, int):
        _raise_error(
            f"{field_name} must be an integer",
            error_code=ERROR_PROVIDER_PAGE_DIMENSIONS_MISSING,
            status_code=422,
            retryable=False,
        )
    if value <= 0:
        _raise_error(
            f"{field_name} must be > 0",
            error_code=ERROR_PROVIDER_PAGE_DIMENSIONS_MISSING,
            status_code=422,
            retryable=False,
        )
    return value


def _require_page_index(value: object, field_name: str) -> int:
    if not isinstance(value, int):
        _raise_error(
            f"{field_name} must be an integer",
            error_code=ERROR_PROVIDER_PAYLOAD_INVALID,
            status_code=400,
            retryable=False,
        )
    if value < 0:
        _raise_error(
            f"{field_name} must be >= 0",
            error_code=ERROR_PROVIDER_PAYLOAD_INVALID,
            status_code=400,
            retryable=False,
        )
    return value


def _normalize_rotation(value: object) -> int:
    if value is None:
        return 0
    if not isinstance(value, int):
        _raise_error(
            "rotationDegrees must be an integer when provided",
            error_code=ERROR_PROVIDER_PAYLOAD_INVALID,
            status_code=400,
            retryable=False,
        )
    if value % 90 != 0:
        _raise_error(
            "rotationDegrees must be a multiple of 90",
            error_code=ERROR_PROVIDER_PAYLOAD_INVALID,
            status_code=400,
            retryable=False,
        )
    return value % 360


def _normalize_image_format(value: object, profile: AdapterRuntimeProfile) -> str:
    image_format = _require_non_empty(value, "imageFormat").upper()
    if image_format not in profile.allowed_formats:
        _raise_error(
            f"imageFormat '{image_format}' is not allowed for provider normalization",
            error_code=ERROR_PROVIDER_PAYLOAD_INVALID,
            status_code=400,
            retryable=False,
        )
    return image_format


def _require_box_coordinate(value: object, field_name: str) -> float:
    if not isinstance(value, (int, float)):
        _raise_error(
            f"{field_name} must be numeric",
            error_code=ERROR_PROVIDER_GROUNDING_INVALID,
            status_code=400,
            retryable=False,
        )
    coordinate = float(value)
    if coordinate < 0.0 or coordinate > 1.0:
        _raise_error(
            f"{field_name} must be within [0, 1]",
            error_code=ERROR_PROVIDER_GROUNDING_INVALID,
            status_code=400,
            retryable=False,
        )
    return coordinate


def _round_scale(value: float) -> float:
    return round(value, 6)


def _normalize_page(
    page_payload: object,
    *,
    profile: AdapterRuntimeProfile,
) -> NormalizedPage:
    page_payload = _require_dict(page_payload, "page payload")
    page = _require_page_index(page_payload.get("page"), "page")
    image_format = _normalize_image_format(page_payload.get("imageFormat"), profile)
    width = _require_page_dimension(page_payload.get("width"), "width")
    height = _require_page_dimension(page_payload.get("height"), "height")
    rotation = _normalize_rotation(page_payload.get("rotationDegrees"))

    corrected_width = width
    corrected_height = height
    if rotation in (90, 270):
        corrected_width, corrected_height = height, width

    long_edge = max(corrected_width, corrected_height)
    total_pixels = corrected_width * corrected_height
    long_edge_scale = (
        profile.max_long_edge_px / long_edge if long_edge > profile.max_long_edge_px else 1.0
    )
    pixel_scale = (
        math.sqrt(profile.max_total_pixels / total_pixels)
        if total_pixels > profile.max_total_pixels
        else 1.0
    )
    exact_scale = min(1.0, long_edge_scale, pixel_scale)
    if exact_scale < (1.0 / profile.max_downsample_ratio):
        _raise_error(
            "provider input exceeds deterministic normalization envelope for the runtime profile",
            error_code=ERROR_ADAPTER_NORMALIZATION_FAILED,
            status_code=500,
            retryable=True,
        )

    normalized_width = max(1, int(math.floor(corrected_width * exact_scale)))
    normalized_height = max(1, int(math.floor(corrected_height * exact_scale)))
    if (
        normalized_width > profile.max_long_edge_px
        or normalized_height > profile.max_long_edge_px
        or (normalized_width * normalized_height) > profile.max_total_pixels
    ):
        _raise_error(
            "deterministic resize/downsample could not reach the runtime safety envelope",
            error_code=ERROR_ADAPTER_NORMALIZATION_FAILED,
            status_code=500,
            retryable=True,
        )

    return NormalizedPage(
        page=page,
        image_format=image_format,
        source_width=width,
        source_height=height,
        source_rotation_degrees=rotation,
        corrected_width=corrected_width,
        corrected_height=corrected_height,
        normalized_width=normalized_width,
        normalized_height=normalized_height,
        downsample_scale=_round_scale(exact_scale),
    )


def _normalize_box(box_payload: object) -> dict[str, float]:
    box_payload = _require_dict(box_payload, "grounding.box")
    left = _require_box_coordinate(box_payload.get("left"), "grounding.box.left")
    top = _require_box_coordinate(box_payload.get("top"), "grounding.box.top")
    right = _require_box_coordinate(box_payload.get("right"), "grounding.box.right")
    bottom = _require_box_coordinate(box_payload.get("bottom"), "grounding.box.bottom")
    if left >= right:
        _raise_error(
            "grounding.box.left must be < grounding.box.right",
            error_code=ERROR_PROVIDER_GROUNDING_INVALID,
            status_code=400,
            retryable=False,
        )
    if top >= bottom:
        _raise_error(
            "grounding.box.top must be < grounding.box.bottom",
            error_code=ERROR_PROVIDER_GROUNDING_INVALID,
            status_code=400,
            retryable=False,
        )
    return {
        "left": left,
        "top": top,
        "right": right,
        "bottom": bottom,
    }


def _to_pixel_box(
    normalized_box: dict[str, float],
    *,
    page: NormalizedPage,
) -> dict[str, int]:
    left_px = int(math.floor(normalized_box["left"] * page.normalized_width))
    top_px = int(math.floor(normalized_box["top"] * page.normalized_height))
    right_px = int(math.ceil(normalized_box["right"] * page.normalized_width))
    bottom_px = int(math.ceil(normalized_box["bottom"] * page.normalized_height))
    return {
        "x": left_px,
        "y": top_px,
        "w": max(1, right_px - left_px),
        "h": max(1, bottom_px - top_px),
    }


def normalize_provider_adapter_payload(
    payload: object,
    *,
    profile: AdapterRuntimeProfile = BASELINE_CPU_8GB_PROFILE,
) -> NormalizedProviderPayload:
    payload = _require_dict(payload, "payload")
    provider = _require_non_empty(payload.get("provider"), "provider")
    provider_payload_version = _require_non_empty(
        payload.get("providerPayloadVersion"), "providerPayloadVersion"
    )
    page_items = _require_list(payload.get("pages"), "pages")
    if not page_items:
        _raise_error(
            "pages must contain at least one page",
            error_code=ERROR_PROVIDER_PAYLOAD_INVALID,
            status_code=400,
            retryable=False,
        )

    pages_by_index: dict[int, NormalizedPage] = {}
    for page_item in page_items:
        page = _normalize_page(page_item, profile=profile)
        if page.page in pages_by_index:
            _raise_error(
                f"duplicate page index '{page.page}'",
                error_code=ERROR_PROVIDER_PAYLOAD_INVALID,
                status_code=400,
                retryable=False,
            )
        pages_by_index[page.page] = page

    chunk_items = payload.get("chunks", [])
    if chunk_items is None:
        chunk_items = []
    chunk_items = _require_list(chunk_items, "chunks")

    chunk_ids: set[str] = set()
    normalized_chunks: list[NormalizedChunk] = []
    for chunk_item in chunk_items:
        chunk_item = _require_dict(chunk_item, "chunk payload")
        provider_chunk_id = _require_non_empty(
            chunk_item.get("providerChunkId"), "providerChunkId"
        )
        if provider_chunk_id in chunk_ids:
            _raise_error(
                f"duplicate providerChunkId '{provider_chunk_id}'",
                error_code=ERROR_PROVIDER_PAYLOAD_INVALID,
                status_code=400,
                retryable=False,
            )
        chunk_ids.add(provider_chunk_id)

        grounding = _require_dict(chunk_item.get("grounding"), "grounding")
        grounding_page = grounding.get("page")
        if not isinstance(grounding_page, int) or grounding_page < 0:
            _raise_error(
                "grounding.page must be a non-negative integer",
                error_code=ERROR_PROVIDER_GROUNDING_INVALID,
                status_code=400,
                retryable=False,
            )
        page = pages_by_index.get(grounding_page)
        if page is None:
            _raise_error(
                f"grounding.page '{grounding_page}' does not match a known page",
                error_code=ERROR_PROVIDER_GROUNDING_INVALID,
                status_code=400,
                retryable=False,
            )
        normalized_box = _normalize_box(grounding.get("box"))

        text = chunk_item.get("text")
        if text is not None and not isinstance(text, str):
            _raise_error(
                "text must be a string when provided",
                error_code=ERROR_PROVIDER_PAYLOAD_INVALID,
                status_code=400,
                retryable=False,
            )

        normalized_chunks.append(
            NormalizedChunk(
                provider_chunk_id=provider_chunk_id,
                page=grounding_page,
                normalized_box=normalized_box,
                pixel_box=_to_pixel_box(normalized_box, page=page),
                text=text,
            )
        )

    ordered_pages = tuple(sorted(pages_by_index.values(), key=lambda item: item.page))
    ordered_chunks = tuple(
        sorted(normalized_chunks, key=lambda item: (item.page, item.provider_chunk_id))
    )
    return NormalizedProviderPayload(
        provider=provider,
        provider_payload_version=provider_payload_version,
        runtime_profile=profile.profile_name,
        pages=ordered_pages,
        chunks=ordered_chunks,
    )
