#!/usr/bin/env python3
"""Deterministic Stage 4 fit-policy helpers for E5-S3.

This module keeps the repo-local Stage 4 slice small and auditable:
- preserve original font size first,
- wrap before shrink,
- shrink only inside the allowed policy envelope,
- distinguish warning-only completion from terminal overflow failure,
- require deterministic-manifest completeness for G-07 prep evidence.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import floor


WARN_OVERFLOW_UNRESOLVED = "WARN_OVERFLOW_UNRESOLVED"
ERROR_RENDER_OVERFLOW = "ERROR_RENDER_OVERFLOW"
RENDER_POLICY_VERSION = "render-stage4-v1"
ALGO_VERSION = "algo-stage4-fit-v1"
REQUIRED_MANIFEST_FIELDS = (
    "provider",
    "providerModelVersion",
    "providerPayloadVersion",
    "adapterVersion",
    "layoutPolicyVersion",
    "inpaintPolicyVersion",
    "renderPolicyVersion",
    "algoVersion",
    "domainProfile",
    "runtimeFingerprint",
)


class Stage4FitPolicyInvariantError(ValueError):
    """Raised when Stage 4 invariant inputs are malformed."""


@dataclass(frozen=True)
class FitAttempt:
    step: str
    font_scale: float
    capacity_chars: int
    fits: bool

    def to_payload(self) -> dict[str, object]:
        return {
            "step": self.step,
            "fontScale": self.font_scale,
            "capacityChars": self.capacity_chars,
            "fits": self.fits,
        }


@dataclass(frozen=True)
class FitPolicyDecision:
    status: str
    terminal_state: str
    selected_step: str | None
    selected_font_scale: float | None
    warning_code: str | None
    error_code: str | None
    render_policy_version: str
    algo_version: str
    attempts: tuple[FitAttempt, ...]

    def to_payload(self) -> dict[str, object]:
        return {
            "status": self.status,
            "terminalState": self.terminal_state,
            "selectedStep": self.selected_step,
            "selectedFontScale": self.selected_font_scale,
            "warningCode": self.warning_code,
            "errorCode": self.error_code,
            "renderPolicyVersion": self.render_policy_version,
            "algoVersion": self.algo_version,
            "attempts": [attempt.to_payload() for attempt in self.attempts],
        }


def _require_positive_int(value: object, field_name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise Stage4FitPolicyInvariantError(f"{field_name} must be an int")
    if value <= 0:
        raise Stage4FitPolicyInvariantError(f"{field_name} must be > 0")
    return value


def _require_ratio(value: object, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise Stage4FitPolicyInvariantError(f"{field_name} must be numeric")
    normalized = float(value)
    if not 0.0 < normalized <= 1.0:
        raise Stage4FitPolicyInvariantError(f"{field_name} must be in (0, 1]")
    return normalized


def _require_bool(value: object, field_name: str) -> bool:
    if not isinstance(value, bool):
        raise Stage4FitPolicyInvariantError(f"{field_name} must be a bool")
    return value


def _capacity_for_scale(*, chars_per_line: int, max_lines: int, font_scale: float) -> int:
    effective_chars_per_line = floor(chars_per_line / font_scale)
    return effective_chars_per_line * max_lines


def evaluate_fit_policy(
    *,
    text_length_chars: object,
    original_chars_per_line: object,
    wrapped_chars_per_line: object,
    max_lines: object,
    min_font_scale: object = 0.8,
    shrink_step: object = 0.1,
    allow_completion_with_overflow: object = False,
) -> FitPolicyDecision:
    text_length = _require_positive_int(text_length_chars, "text_length_chars")
    original_capacity_per_line = _require_positive_int(
        original_chars_per_line,
        "original_chars_per_line",
    )
    wrapped_capacity_per_line = _require_positive_int(
        wrapped_chars_per_line,
        "wrapped_chars_per_line",
    )
    line_count = _require_positive_int(max_lines, "max_lines")
    min_scale = _require_ratio(min_font_scale, "min_font_scale")
    shrink_delta = _require_ratio(shrink_step, "shrink_step")
    allow_warning = _require_bool(
        allow_completion_with_overflow,
        "allow_completion_with_overflow",
    )
    if shrink_delta >= 1.0:
        raise Stage4FitPolicyInvariantError("shrink_step must be < 1.0")
    if wrapped_capacity_per_line < original_capacity_per_line:
        raise Stage4FitPolicyInvariantError(
            "wrapped_chars_per_line must be >= original_chars_per_line"
        )

    attempts: list[FitAttempt] = []

    preserve_capacity = original_capacity_per_line * line_count
    preserve_attempt = FitAttempt(
        step="preserve",
        font_scale=1.0,
        capacity_chars=preserve_capacity,
        fits=text_length <= preserve_capacity,
    )
    attempts.append(preserve_attempt)
    if preserve_attempt.fits:
        return FitPolicyDecision(
            status="completed",
            terminal_state="COMPLETED",
            selected_step="preserve",
            selected_font_scale=1.0,
            warning_code=None,
            error_code=None,
            render_policy_version=RENDER_POLICY_VERSION,
            algo_version=ALGO_VERSION,
            attempts=tuple(attempts),
        )

    wrap_capacity = wrapped_capacity_per_line * line_count
    wrap_attempt = FitAttempt(
        step="wrap",
        font_scale=1.0,
        capacity_chars=wrap_capacity,
        fits=text_length <= wrap_capacity,
    )
    attempts.append(wrap_attempt)
    if wrap_attempt.fits:
        return FitPolicyDecision(
            status="completed",
            terminal_state="COMPLETED",
            selected_step="wrap",
            selected_font_scale=1.0,
            warning_code=None,
            error_code=None,
            render_policy_version=RENDER_POLICY_VERSION,
            algo_version=ALGO_VERSION,
            attempts=tuple(attempts),
        )

    scale = 1.0 - shrink_delta
    while scale >= min_scale - 1e-9:
        normalized_scale = round(scale, 2)
        shrink_capacity = _capacity_for_scale(
            chars_per_line=wrapped_capacity_per_line,
            max_lines=line_count,
            font_scale=normalized_scale,
        )
        shrink_attempt = FitAttempt(
            step="shrink",
            font_scale=normalized_scale,
            capacity_chars=shrink_capacity,
            fits=text_length <= shrink_capacity,
        )
        attempts.append(shrink_attempt)
        if shrink_attempt.fits:
            return FitPolicyDecision(
                status="completed",
                terminal_state="COMPLETED",
                selected_step="shrink",
                selected_font_scale=normalized_scale,
                warning_code=None,
                error_code=None,
                render_policy_version=RENDER_POLICY_VERSION,
                algo_version=ALGO_VERSION,
                attempts=tuple(attempts),
            )
        scale -= shrink_delta

    if allow_warning:
        return FitPolicyDecision(
            status="completed_with_warning",
            terminal_state="COMPLETED",
            selected_step=None,
            selected_font_scale=None,
            warning_code=WARN_OVERFLOW_UNRESOLVED,
            error_code=None,
            render_policy_version=RENDER_POLICY_VERSION,
            algo_version=ALGO_VERSION,
            attempts=tuple(attempts),
        )

    return FitPolicyDecision(
        status="failed",
        terminal_state="FAILED",
        selected_step=None,
        selected_font_scale=None,
        warning_code=None,
        error_code=ERROR_RENDER_OVERFLOW,
        render_policy_version=RENDER_POLICY_VERSION,
        algo_version=ALGO_VERSION,
        attempts=tuple(attempts),
    )


def validate_deterministic_manifest(payload: object) -> dict[str, str]:
    if not isinstance(payload, dict):
        raise Stage4FitPolicyInvariantError("deterministicManifest must be a mapping")
    normalized: dict[str, str] = {}
    for field_name in REQUIRED_MANIFEST_FIELDS:
        value = payload.get(field_name)
        if not isinstance(value, str):
            raise Stage4FitPolicyInvariantError(f"{field_name} must be a string")
        trimmed = value.strip()
        if not trimmed:
            raise Stage4FitPolicyInvariantError(f"{field_name} must be non-empty")
        normalized[field_name] = trimmed
    return normalized
