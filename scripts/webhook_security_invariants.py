#!/usr/bin/env python3
"""Webhook signature and anti-replay invariant helpers for E3-S9.

This module models API-layer contract semantics for callback verification:
- enforce signed-request requirements,
- enforce timestamp freshness window (5 minutes) with +-90s skew tolerance,
- reject nonce replays within the effective replay window.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone


REPLAY_WINDOW_SECONDS = 5 * 60
SKEW_TOLERANCE_SECONDS = 90


class WebhookSecurityInvariantError(ValueError):
    """Raised when webhook security input is malformed."""


@dataclass(frozen=True)
class VerificationDecision:
    action: str
    error_code: str | None = None
    reason: str | None = None


def _parse_iso8601(timestamp: str) -> datetime:
    if not isinstance(timestamp, str):
        raise WebhookSecurityInvariantError("timestamp must be a string")
    normalized = timestamp.strip()
    if not normalized:
        raise WebhookSecurityInvariantError("timestamp must be non-empty")

    # Accept canonical `Z` suffix while preserving offset-aware behavior.
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"

    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise WebhookSecurityInvariantError("timestamp must be valid ISO-8601") from exc

    if parsed.tzinfo is None:
        raise WebhookSecurityInvariantError("timestamp must include timezone offset")
    return parsed.astimezone(timezone.utc)


def _assert_non_empty(value: str, field_name: str) -> str:
    if not isinstance(value, str):
        raise WebhookSecurityInvariantError(f"{field_name} must be a string")
    normalized = value.strip()
    if not normalized:
        raise WebhookSecurityInvariantError(f"{field_name} must be non-empty")
    return normalized


def evaluate_webhook_request(
    *,
    now_utc: datetime,
    signature: str | None,
    timestamp: str | None,
    nonce: str | None,
    seen_nonces: set[str],
) -> VerificationDecision:
    """Evaluate callback security semantics at API boundary.

    Rules:
    1) Missing signature/timestamp/nonce -> reject auth error.
    2) Timestamp older than 5 minutes from server now -> replay reject.
    3) Timestamp newer than +90 seconds from server now -> replay reject.
    4) Reused nonce inside accepted window -> replay reject.
    5) Otherwise accept and persist nonce in replay cache.
    """

    if now_utc.tzinfo is None:
        raise WebhookSecurityInvariantError("now_utc must be timezone-aware")

    if signature is None:
        return VerificationDecision("reject", "ERROR_CALLBACK_UNAUTHORIZED", "missing_signature")
    if timestamp is None:
        return VerificationDecision("reject", "ERROR_CALLBACK_UNAUTHORIZED", "missing_timestamp")
    if nonce is None:
        return VerificationDecision("reject", "ERROR_CALLBACK_UNAUTHORIZED", "missing_nonce")

    _assert_non_empty(signature, "signature")
    parsed_timestamp = _parse_iso8601(timestamp)
    normalized_nonce = _assert_non_empty(nonce, "nonce")

    window_start = now_utc - timedelta(seconds=REPLAY_WINDOW_SECONDS)
    future_limit = now_utc + timedelta(seconds=SKEW_TOLERANCE_SECONDS)

    if parsed_timestamp < window_start:
        return VerificationDecision("reject", "ERROR_CALLBACK_REPLAY_REJECTED", "timestamp_too_old")
    if parsed_timestamp > future_limit:
        return VerificationDecision("reject", "ERROR_CALLBACK_REPLAY_REJECTED", "timestamp_too_new")

    if normalized_nonce in seen_nonces:
        return VerificationDecision("reject", "ERROR_CALLBACK_REPLAY_REJECTED", "nonce_replayed")

    seen_nonces.add(normalized_nonce)
    return VerificationDecision("accept")
