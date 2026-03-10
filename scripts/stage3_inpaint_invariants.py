#!/usr/bin/env python3
"""Deterministic Stage 3 inpaint helpers for E5-S1.

This module encodes the repo-local implementation slice for:
- adaptive mask dilation with Stage 3 policy metadata,
- shared measurement-ring construction using an ellipse kernel,
- normalized background complexity scoring and conservative threshold routing,
- deterministic inpaint radius buckets.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import sqrt


UI_DOMAIN = "UI"
MANGA_DOMAIN = "MANGA"
ALLOWED_DOMAINS = (UI_DOMAIN, MANGA_DOMAIN)
MORPH_ELLIPSE = "MORPH_ELLIPSE"
INPAINT_TELEA = "INPAINT_TELEA"
INPAINT_NS = "INPAINT_NS"
SOLID_PATCH = "SOLID_PATCH"
INPAINT_POLICY_VERSION = "inpaint-stage3-v1"
LOW_COMPLEXITY_THRESHOLD = 0.35
HIGH_COMPLEXITY_THRESHOLD = 0.65
THRESHOLD_BOUNDARY_DELTA = 0.02


class Stage3InpaintInvariantError(ValueError):
    """Raised when Stage 3 invariant inputs are malformed."""


@dataclass(frozen=True)
class AdaptiveDilationDecision:
    dilation_px: int
    roi_outer_margin_px: int
    kernel: str
    domain: str
    policy_version: str
    reasons: tuple[str, ...]

    def to_payload(self) -> dict[str, object]:
        return {
            "dilationPx": self.dilation_px,
            "roiOuterMarginPx": self.roi_outer_margin_px,
            "kernel": self.kernel,
            "domain": self.domain,
            "inpaintPolicyVersion": self.policy_version,
            "reasons": list(self.reasons),
        }


@dataclass(frozen=True)
class MeasurementRing:
    dilation_px: int
    roi_outer_margin_px: int
    kernel: str
    inner_mask: frozenset[tuple[int, int]]
    outer_mask: frozenset[tuple[int, int]]
    ring_pixels: frozenset[tuple[int, int]]

    def to_payload(self) -> dict[str, object]:
        return {
            "dilationPx": self.dilation_px,
            "roiOuterMarginPx": self.roi_outer_margin_px,
            "kernel": self.kernel,
            "innerMaskPixelCount": len(self.inner_mask),
            "outerMaskPixelCount": len(self.outer_mask),
            "measurementRingPixelCount": len(self.ring_pixels),
        }


@dataclass(frozen=True)
class ComplexityDecision:
    complexity: float
    edge_density: float
    local_variance: float
    color_entropy: float
    measurement_ring_pixel_count: int
    threshold_boundary: bool
    policy_version: str

    def to_payload(self) -> dict[str, object]:
        return {
            "complexity": self.complexity,
            "edgeDensity": self.edge_density,
            "localVariance": self.local_variance,
            "colorEntropy": self.color_entropy,
            "measurementRingPixelCount": self.measurement_ring_pixel_count,
            "thresholdBoundary": self.threshold_boundary,
            "inpaintPolicyVersion": self.policy_version,
        }


@dataclass(frozen=True)
class FallbackDecision:
    branch: str
    methods: tuple[str, ...]
    threshold_boundary: bool
    policy_version: str

    def to_payload(self) -> dict[str, object]:
        return {
            "branch": self.branch,
            "methods": list(self.methods),
            "thresholdBoundary": self.threshold_boundary,
            "inpaintPolicyVersion": self.policy_version,
        }


def _require_probability(value: object, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise Stage3InpaintInvariantError(f"{field_name} must be numeric")
    normalized = float(value)
    if not 0.0 <= normalized <= 1.0:
        raise Stage3InpaintInvariantError(f"{field_name} must be between 0.0 and 1.0")
    return normalized


def _require_non_negative_number(value: object, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise Stage3InpaintInvariantError(f"{field_name} must be numeric")
    normalized = float(value)
    if normalized < 0.0:
        raise Stage3InpaintInvariantError(f"{field_name} must be >= 0")
    return normalized


def _require_number(value: object, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise Stage3InpaintInvariantError(f"{field_name} must be numeric")
    return float(value)


def _require_non_negative_int(value: object, field_name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise Stage3InpaintInvariantError(f"{field_name} must be an int")
    if value < 0:
        raise Stage3InpaintInvariantError(f"{field_name} must be >= 0")
    return value


def _require_domain(domain: object) -> str:
    if not isinstance(domain, str):
        raise Stage3InpaintInvariantError("domain must be a string")
    normalized = domain.strip().upper()
    if normalized not in ALLOWED_DOMAINS:
        raise Stage3InpaintInvariantError(
            f"domain must be one of {ALLOWED_DOMAINS}, got {domain!r}"
        )
    return normalized


def _normalize_metric(value: object, field_name: str) -> float:
    return max(0.0, min(1.0, _require_number(value, field_name)))


def _clamp_int(value: int, minimum: int, maximum: int) -> int:
    return max(minimum, min(maximum, value))


def compute_adaptive_dilation(
    *,
    polygon_area_px: object,
    confidence: object,
    stroke_hint_defined: object,
    domain: object = UI_DOMAIN,
    text_block_count_on_page: object | None = None,
) -> AdaptiveDilationDecision:
    area = _require_non_negative_number(polygon_area_px, "polygon_area_px")
    normalized_confidence = _require_probability(confidence, "confidence")
    if not isinstance(stroke_hint_defined, bool):
        raise Stage3InpaintInvariantError("stroke_hint_defined must be a bool")
    normalized_domain = _require_domain(domain)
    reasons: list[str] = []

    scale = sqrt(area)
    dilation_px = _clamp_int(round(0.06 * scale), 3, 8)
    reasons.append("base_area_policy")

    if normalized_confidence < 0.65 or not stroke_hint_defined:
        dilation_px = min(8, dilation_px + 1)
        reasons.append("low_confidence_or_missing_stroke_hint")

    if text_block_count_on_page is not None:
        normalized_block_count = _require_non_negative_int(
            text_block_count_on_page,
            "text_block_count_on_page",
        )
        if normalized_domain == MANGA_DOMAIN and normalized_block_count >= 12:
            dilation_px = min(8, dilation_px + 1)
            reasons.append("manga_high_density_bonus")

    return AdaptiveDilationDecision(
        dilation_px=dilation_px,
        roi_outer_margin_px=max(dilation_px, 6),
        kernel=MORPH_ELLIPSE,
        domain=normalized_domain,
        policy_version=INPAINT_POLICY_VERSION,
        reasons=tuple(reasons),
    )


def _ellipse_offsets(radius_px: int) -> tuple[tuple[int, int], ...]:
    radius = _require_non_negative_int(radius_px, "radius_px")
    if radius == 0:
        return ((0, 0),)

    points: list[tuple[int, int]] = []
    radius_sq = float(radius * radius)
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            if ((dx * dx) + (dy * dy)) / radius_sq <= 1.0:
                points.append((dx, dy))
    return tuple(sorted(points))


def dilate_mask(
    mask_pixels: object,
    *,
    width: object,
    height: object,
    radius_px: object,
) -> frozenset[tuple[int, int]]:
    normalized_width = _require_non_negative_int(width, "width")
    normalized_height = _require_non_negative_int(height, "height")
    normalized_radius = _require_non_negative_int(radius_px, "radius_px")
    if normalized_width == 0 or normalized_height == 0:
        raise Stage3InpaintInvariantError("width and height must be > 0")
    if not isinstance(mask_pixels, (set, frozenset)):
        raise Stage3InpaintInvariantError("mask_pixels must be a set of (x, y) tuples")

    offsets = _ellipse_offsets(normalized_radius)
    dilated: set[tuple[int, int]] = set()
    for point in mask_pixels:
        if (
            not isinstance(point, tuple)
            or len(point) != 2
            or isinstance(point[0], bool)
            or isinstance(point[1], bool)
            or not isinstance(point[0], int)
            or not isinstance(point[1], int)
        ):
            raise Stage3InpaintInvariantError(
                "mask_pixels entries must be integer (x, y) tuples"
            )
        x, y = point
        if not (0 <= x < normalized_width and 0 <= y < normalized_height):
            raise Stage3InpaintInvariantError("mask pixel lies outside the image bounds")
        for dx, dy in offsets:
            nx = x + dx
            ny = y + dy
            if 0 <= nx < normalized_width and 0 <= ny < normalized_height:
                dilated.add((nx, ny))
    return frozenset(dilated)


def build_measurement_ring(
    mask_pixels: object,
    *,
    width: object,
    height: object,
    dilation_px: object,
) -> MeasurementRing:
    normalized_dilation = _require_non_negative_int(dilation_px, "dilation_px")
    if normalized_dilation < 1:
        raise Stage3InpaintInvariantError("dilation_px must be >= 1")

    inner_mask = dilate_mask(
        mask_pixels,
        width=width,
        height=height,
        radius_px=normalized_dilation,
    )
    roi_outer_margin_px = max(normalized_dilation, 6)
    outer_mask = dilate_mask(
        mask_pixels,
        width=width,
        height=height,
        radius_px=roi_outer_margin_px,
    )
    ring_pixels = frozenset(sorted(outer_mask - inner_mask))
    return MeasurementRing(
        dilation_px=normalized_dilation,
        roi_outer_margin_px=roi_outer_margin_px,
        kernel=MORPH_ELLIPSE,
        inner_mask=inner_mask,
        outer_mask=outer_mask,
        ring_pixels=ring_pixels,
    )


def score_background_complexity(
    *,
    edge_density: object,
    local_variance: object,
    color_entropy: object,
    measurement_ring_pixel_count: object,
) -> ComplexityDecision:
    normalized_edge_density = _normalize_metric(edge_density, "edge_density")
    normalized_local_variance = _normalize_metric(local_variance, "local_variance")
    normalized_color_entropy = _normalize_metric(color_entropy, "color_entropy")
    ring_pixel_count = _require_non_negative_int(
        measurement_ring_pixel_count,
        "measurement_ring_pixel_count",
    )
    if ring_pixel_count <= 0:
        raise Stage3InpaintInvariantError(
            "measurement_ring_pixel_count must be > 0"
        )

    complexity = (
        0.5 * normalized_edge_density
        + 0.3 * normalized_local_variance
        + 0.2 * normalized_color_entropy
    )
    complexity = max(0.0, min(1.0, complexity))
    threshold_boundary = (
        abs(complexity - LOW_COMPLEXITY_THRESHOLD) <= THRESHOLD_BOUNDARY_DELTA
        or abs(complexity - HIGH_COMPLEXITY_THRESHOLD) <= THRESHOLD_BOUNDARY_DELTA
    )
    return ComplexityDecision(
        complexity=complexity,
        edge_density=normalized_edge_density,
        local_variance=normalized_local_variance,
        color_entropy=normalized_color_entropy,
        measurement_ring_pixel_count=ring_pixel_count,
        threshold_boundary=threshold_boundary,
        policy_version=INPAINT_POLICY_VERSION,
    )


def select_inpaint_fallback(complexity: object) -> FallbackDecision:
    normalized_complexity = _normalize_metric(complexity, "complexity")
    near_low = abs(normalized_complexity - LOW_COMPLEXITY_THRESHOLD) <= THRESHOLD_BOUNDARY_DELTA
    near_high = abs(normalized_complexity - HIGH_COMPLEXITY_THRESHOLD) <= THRESHOLD_BOUNDARY_DELTA

    if near_high:
        return FallbackDecision(
            branch="high",
            methods=(INPAINT_NS, SOLID_PATCH),
            threshold_boundary=True,
            policy_version=INPAINT_POLICY_VERSION,
        )
    if near_low:
        return FallbackDecision(
            branch="mid",
            methods=(INPAINT_TELEA, INPAINT_NS, SOLID_PATCH),
            threshold_boundary=True,
            policy_version=INPAINT_POLICY_VERSION,
        )
    if normalized_complexity < LOW_COMPLEXITY_THRESHOLD:
        return FallbackDecision(
            branch="low",
            methods=(INPAINT_TELEA,),
            threshold_boundary=False,
            policy_version=INPAINT_POLICY_VERSION,
        )
    if normalized_complexity < HIGH_COMPLEXITY_THRESHOLD:
        return FallbackDecision(
            branch="mid",
            methods=(INPAINT_TELEA, INPAINT_NS, SOLID_PATCH),
            threshold_boundary=False,
            policy_version=INPAINT_POLICY_VERSION,
        )
    return FallbackDecision(
        branch="high",
        methods=(INPAINT_NS, SOLID_PATCH),
        threshold_boundary=False,
        policy_version=INPAINT_POLICY_VERSION,
    )


def resolve_inpaint_radius(method: object, *, dilation_px: object) -> int:
    if not isinstance(method, str):
        raise Stage3InpaintInvariantError("method must be a string")
    normalized_method = method.strip().upper()
    normalized_dilation = _require_non_negative_int(dilation_px, "dilation_px")
    if normalized_dilation < 3 or normalized_dilation > 8:
        raise Stage3InpaintInvariantError("dilation_px must be between 3 and 8")

    if normalized_method == INPAINT_TELEA:
        if normalized_dilation <= 4:
            return 2
        if normalized_dilation <= 6:
            return 3
        return 4
    if normalized_method == INPAINT_NS:
        if normalized_dilation <= 5:
            return 2
        return 3
    raise Stage3InpaintInvariantError(
        f"method must be one of {(INPAINT_TELEA, INPAINT_NS)}"
    )
