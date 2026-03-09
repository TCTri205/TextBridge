#!/usr/bin/env python3
"""Callback retry and dead-letter invariant helpers for E3-S8.

This module models the internal callback-delivery policy:
- terminal render outcomes emit their own webhook delivery records,
- retryable callback failures use exponential backoff with bounded jitter,
- deliveries move to DEAD_LETTER once the retry budget is exhausted or a
  non-retryable failure occurs,
- callback delivery retries never rewrite the terminal render outcome.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone


CALLBACK_EVENT_TYPES = ("RENDER.COMPLETED", "RENDER.FAILED")
TERMINAL_RENDER_STATUSES = ("COMPLETED", "FAILED")
DELIVERY_STATUSES = ("PENDING", "DELIVERING", "DELIVERED", "DEAD_LETTER")
RETRYABLE_STATUS_CODES = frozenset({408, 429})
DEFAULT_MAX_ATTEMPTS = 3
BACKOFF_BASE_MS = 500
BACKOFF_JITTER_RATIO = 0.20


class WebhookRetryInvariantError(ValueError):
    """Raised when callback retry inputs violate the policy contract."""


@dataclass(frozen=True)
class CallbackDeliveryRecord:
    delivery_id: str
    event_type: str
    job_id: str
    render_status: str
    status: str = "PENDING"
    attempt_count: int = 0
    max_attempts: int = DEFAULT_MAX_ATTEMPTS
    next_retry_at: str | None = None
    dead_lettered_at: str | None = None


@dataclass(frozen=True)
class CallbackAttemptDecision:
    attempt_no: int
    response_status: int | None
    decision: str
    error_code: str | None
    backoff_ms: int | None
    backoff_window_ms: dict[str, int] | None
    next_retry_at: str | None
    delivery: CallbackDeliveryRecord


def _require_non_empty(value: str, field_name: str) -> str:
    if not isinstance(value, str):
        raise WebhookRetryInvariantError(f"{field_name} must be a string")
    normalized = value.strip()
    if not normalized:
        raise WebhookRetryInvariantError(f"{field_name} must be non-empty")
    return normalized


def _require_timezone_aware(value: datetime, field_name: str) -> datetime:
    if not isinstance(value, datetime):
        raise WebhookRetryInvariantError(f"{field_name} must be a datetime")
    if value.tzinfo is None:
        raise WebhookRetryInvariantError(f"{field_name} must be timezone-aware")
    return value.astimezone(timezone.utc)


def _require_positive_int(value: int, field_name: str) -> int:
    if not isinstance(value, int):
        raise WebhookRetryInvariantError(f"{field_name} must be an integer")
    if value <= 0:
        raise WebhookRetryInvariantError(f"{field_name} must be > 0")
    return value


def _require_delivery_status(status: str) -> str:
    status = _require_non_empty(status, "status").upper()
    if status not in DELIVERY_STATUSES:
        raise WebhookRetryInvariantError(
            f"Unknown delivery status '{status}'. Allowed: {list(DELIVERY_STATUSES)}"
        )
    return status


def _require_event_type(event_type: str) -> str:
    event_type = _require_non_empty(event_type, "event_type").upper()
    if event_type not in CALLBACK_EVENT_TYPES:
        raise WebhookRetryInvariantError(
            f"Unknown callback event type '{event_type}'. Allowed: {list(CALLBACK_EVENT_TYPES)}"
        )
    return event_type


def _require_terminal_render_status(render_status: str) -> str:
    render_status = _require_non_empty(render_status, "render_status").upper()
    if render_status not in TERMINAL_RENDER_STATUSES:
        raise WebhookRetryInvariantError(
            "render_status must be terminal: COMPLETED or FAILED"
        )
    return render_status


def _validate_event_matches_render_status(event_type: str, render_status: str) -> None:
    expected_status = "COMPLETED" if event_type == "RENDER.COMPLETED" else "FAILED"
    if render_status != expected_status:
        raise WebhookRetryInvariantError(
            f"{event_type} requires render_status={expected_status}, got {render_status}"
        )


def _normalize_response_status(response_status: int | None) -> int | None:
    if response_status is None:
        return None
    if not isinstance(response_status, int):
        raise WebhookRetryInvariantError("response_status must be an integer")
    if response_status < 100 or response_status > 599:
        raise WebhookRetryInvariantError("response_status must be a valid HTTP status code")
    return response_status


def build_callback_delivery(
    *,
    delivery_id: str,
    event_type: str,
    job_id: str,
    render_status: str,
    max_attempts: int = DEFAULT_MAX_ATTEMPTS,
) -> CallbackDeliveryRecord:
    event_type = _require_event_type(event_type)
    render_status = _require_terminal_render_status(render_status)
    _validate_event_matches_render_status(event_type, render_status)

    return CallbackDeliveryRecord(
        delivery_id=_require_non_empty(delivery_id, "delivery_id"),
        event_type=event_type,
        job_id=_require_non_empty(job_id, "job_id"),
        render_status=render_status,
        status="PENDING",
        attempt_count=0,
        max_attempts=_require_positive_int(max_attempts, "max_attempts"),
        next_retry_at=None,
        dead_lettered_at=None,
    )


def _classify_attempt(
    *,
    response_status: int | None,
    transport_error: str | None,
) -> tuple[str, str | None]:
    if transport_error is not None:
        _require_non_empty(transport_error, "transport_error")
        return ("retryable", "WEBHOOK_TRANSPORT_ERROR")

    response_status = _normalize_response_status(response_status)
    if response_status is None:
        raise WebhookRetryInvariantError(
            "response_status is required when transport_error is not provided"
        )
    if 200 <= response_status <= 299:
        return ("success", None)
    if response_status in RETRYABLE_STATUS_CODES or 500 <= response_status <= 599:
        if response_status == 408:
            return ("retryable", "WEBHOOK_TIMEOUT")
        if response_status == 429:
            return ("retryable", "WEBHOOK_RATE_LIMITED")
        return ("retryable", "WEBHOOK_UPSTREAM_5XX")
    return ("terminal", "WEBHOOK_NON_RETRYABLE_RESPONSE")


def compute_backoff_window_ms(attempt_no: int) -> dict[str, int]:
    attempt_no = _require_positive_int(attempt_no, "attempt_no")
    nominal_ms = BACKOFF_BASE_MS * (2 ** (attempt_no - 1))
    jitter_delta = int(nominal_ms * BACKOFF_JITTER_RATIO)
    return {
        "min": nominal_ms - jitter_delta,
        "nominal": nominal_ms,
        "max": nominal_ms + jitter_delta,
    }


def apply_delivery_attempt(
    delivery: CallbackDeliveryRecord,
    *,
    attempted_at: datetime,
    response_status: int | None = None,
    transport_error: str | None = None,
) -> CallbackAttemptDecision:
    if not isinstance(delivery, CallbackDeliveryRecord):
        raise WebhookRetryInvariantError("delivery must be a CallbackDeliveryRecord")

    attempted_at = _require_timezone_aware(attempted_at, "attempted_at")
    current_status = _require_delivery_status(delivery.status)
    if current_status in {"DELIVERED", "DEAD_LETTER"}:
        raise WebhookRetryInvariantError(
            f"Cannot apply more attempts to terminal delivery status {current_status}"
        )

    _validate_event_matches_render_status(delivery.event_type, delivery.render_status)
    attempt_no = delivery.attempt_count + 1
    outcome, error_code = _classify_attempt(
        response_status=response_status,
        transport_error=transport_error,
    )

    if outcome == "success":
        updated = replace(
            delivery,
            status="DELIVERED",
            attempt_count=attempt_no,
            next_retry_at=None,
            dead_lettered_at=None,
        )
        return CallbackAttemptDecision(
            attempt_no=attempt_no,
            response_status=response_status,
            decision="DELIVERED",
            error_code=None,
            backoff_ms=None,
            backoff_window_ms=None,
            next_retry_at=None,
            delivery=updated,
        )

    exhausted = attempt_no >= delivery.max_attempts
    if outcome == "terminal" or exhausted:
        updated = replace(
            delivery,
            status="DEAD_LETTER",
            attempt_count=attempt_no,
            next_retry_at=None,
            dead_lettered_at=attempted_at.isoformat(),
        )
        return CallbackAttemptDecision(
            attempt_no=attempt_no,
            response_status=response_status,
            decision="DEAD_LETTER",
            error_code=error_code,
            backoff_ms=None,
            backoff_window_ms=None,
            next_retry_at=None,
            delivery=updated,
        )

    backoff_window_ms = compute_backoff_window_ms(attempt_no)
    next_retry_at = attempted_at + timedelta(milliseconds=backoff_window_ms["nominal"])
    updated = replace(
        delivery,
        status="PENDING",
        attempt_count=attempt_no,
        next_retry_at=next_retry_at.isoformat(),
        dead_lettered_at=None,
    )
    return CallbackAttemptDecision(
        attempt_no=attempt_no,
        response_status=response_status,
        decision="RETRY",
        error_code=error_code,
        backoff_ms=backoff_window_ms["nominal"],
        backoff_window_ms=backoff_window_ms,
        next_retry_at=updated.next_retry_at,
        delivery=updated,
    )
